#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""T1 Opt-in Harici Farklı-Aile AI Denetim Adaptörü (external_audit.py).

Charter Tier 0 ($0 / pure Python 3.11+ stdlib):
  - Harici paket (openai/anthropic SDK) KULLANMAZ; yalnız stdlib urllib.request kullanır.
  - Sır Güvenliği (gizli-bilgi-sifreli-saklanir): API anahtarını doğrudan ortamdan
    veya proje kökündeki .env dosyasından kendi sürecinde okur; stdout/log/rapora ASLA basmaz.
  - Gönderim öncesi secret/JWT/API-key/email PII redaction uygular ve diff'i <= 12 KB kırpar.
  - DENETCI_AI_API_KEY tanımlı değilse veya ağ/401/429/timeout hatası olursa exit 0 +
    {"status": "FALLBACK_T2", ...} döner; denetim akışı kırılmaz, T2 temiz alt ajana geçer.

Env Değişkenleri (POSIX uyumlu):
  DENETCI_AI_API_KEY      (opsiyonel; yoksa T1 atlanır -> FALLBACK_T2)
  DENETCI_AI_PROVIDER     openai | anthropic | gemini | openai-compatible (varsayılan: auto)
  DENETCI_AI_MODEL        model adı (sağlayıcıya göre varsayılan seçilir)
  DENETCI_AI_BASE_URL     özel endpoint (OpenRouter, Ollama, vLLM, kurumsal proxy)
  DENETCI_AI_TIMEOUT_SEC  istek zaman aşımı (varsayılan 45, maks 120)

Kullanım:
  python .agent/skills/denetci/scripts/external_audit.py --root . --criteria "Kabul kriteri"
  python .agent/skills/denetci/scripts/external_audit.py --root . --dry-run
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

MAX_DIFF_BYTES = 12288  # 12 KB üst sınır (FinOps + gizlilik koruması)
DEFAULT_MODELS = {
    "openai": "gpt-4.1-mini",
    "anthropic": "claude-sonnet-4-5",
    "gemini": "gemini-2.5-flash",
    "openai-compatible": "gpt-4.1-mini",
}

SECRET_PATTERNS = [
    (re.compile(r"\bsk-[A-Za-z0-9_\-]{16,}\b"), "[REDACTED_API_KEY]"),
    (re.compile(r"\bAIza[0-9A-Za-z_\-]{20,}\b"), "[REDACTED_GOOGLE_KEY]"),
    (re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{20,}\b"), "[REDACTED_GH_TOKEN]"),
    (re.compile(r"\beyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{2,}\.[A-Za-z0-9_\-]*\b"), "[REDACTED_JWT]"),
    (re.compile(r"(?i)\bBearer\s+[A-Za-z0-9_\-\.]{10,}\b"), "Bearer [REDACTED_TOKEN]"),
    (re.compile(r"(?i)(api[_-]?key|secret|token|password|passwd)\s*([=:])\s*['\"]?[^\s'\"`]{8,}['\"]?"), r"\1\2[REDACTED]"),
    (re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "[REDACTED_EMAIL]"),
]

SYSTEM_PROMPT = (
    "You are an independent, zero-context code & architecture auditor. "
    "Evaluate ONLY the provided diff and acceptance criteria. "
    "Mark any claim without command/test evidence as [KANITSIZ]. "
    "Return at most 7 findings ordered by severity as concise Turkish bullets: "
    "[KOD/KANITSIZ] file:line -> recommendation · impact."
)


def redact_secrets(text: str) -> str:
    """Dış LLM çağrısı öncesi gizli anahtar, JWT ve e-posta PII desenlerini maskeler."""
    cleaned = text
    for pat, repl in SECRET_PATTERNS:
        cleaned = pat.sub(repl, cleaned)
    return cleaned


def _load_dotenv_file(env_path: Path) -> Dict[str, str]:
    values: Dict[str, str] = {}
    if not env_path.is_file():
        return values
    for raw in env_path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        if k.startswith("DENETCI_AI_"):
            values[k] = v
    return values


def _resolve_env(root: Path, env_override: Optional[Dict[str, str]] = None) -> Dict[str, str]:
    if env_override is not None:
        return dict(env_override)
    merged = _load_dotenv_file(root / ".env")
    for k, v in os.environ.items():
        if k.startswith("DENETCI_AI_") and v:
            merged[k] = v
    return merged


def _detect_provider(api_key: str, explicit: str) -> str:
    if explicit:
        return explicit.lower().strip()
    if api_key.startswith("sk-ant-"):
        return "anthropic"
    if api_key.startswith("AIza"):
        return "gemini"
    return "openai"


def _truncate_utf8(text: str, max_bytes: int) -> str:
    raw = text.encode("utf-8", errors="replace")
    if len(raw) <= max_bytes:
        return text
    return raw[:max_bytes].decode("utf-8", errors="ignore") + "\n... [TRUNCATED_12KB_LIMIT]"


def _call_provider(provider: str, api_key: str, model: str, base_url: str, prompt: str, timeout_sec: int) -> str:
    if provider == "anthropic":
        url = base_url or "https://api.anthropic.com/v1/messages"
        headers = {
            "Content-Type": "application/json",
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
        }
        body = {
            "model": model,
            "max_tokens": 900,
            "system": SYSTEM_PROMPT,
            "messages": [{"role": "user", "content": prompt}],
        }
        req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), headers=headers, method="POST")
        with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
        return "".join(b.get("text", "") for b in data.get("content", []) if isinstance(b, dict)).strip()

    if provider == "gemini":
        url = base_url or f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        headers = {"Content-Type": "application/json", "x-goog-api-key": api_key}
        body = {
            "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        }
        req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), headers=headers, method="POST")
        with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
        cands = data.get("candidates", [])
        parts = cands[0].get("content", {}).get("parts", []) if cands else []
        return "".join(p.get("text", "") for p in parts if isinstance(p, dict)).strip()

    # openai / openai-compatible
    url = base_url or "https://api.openai.com/v1/chat/completions"
    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"}
    body = {
        "model": model,
        "temperature": 0.1,
        "max_tokens": 900,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
    }
    req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
        data = json.loads(resp.read().decode("utf-8", errors="replace"))
    choices = data.get("choices", [])
    return choices[0].get("message", {}).get("content", "").strip() if choices else ""


def run_audit(
    root: Path,
    diff_text: str,
    criteria: str = "",
    env_override: Optional[Dict[str, str]] = None,
    dry_run: bool = False,
) -> Dict[str, Any]:
    env = _resolve_env(root, env_override)
    api_key = env.get("DENETCI_AI_API_KEY", "").strip()
    if not api_key:
        return {
            "status": "FALLBACK_T2",
            "reason": "NO_API_KEY",
            "message": "DENETCI_AI_API_KEY tanımlı değil; T2 temiz bağlamlı alt ajan ile devam edin.",
        }

    provider = _detect_provider(api_key, env.get("DENETCI_AI_PROVIDER", ""))
    model = env.get("DENETCI_AI_MODEL", "").strip() or DEFAULT_MODELS.get(provider, "gpt-4.1-mini")
    base_url = env.get("DENETCI_AI_BASE_URL", "").strip()
    try:
        timeout_sec = max(5, min(120, int(env.get("DENETCI_AI_TIMEOUT_SEC", "45"))))
    except ValueError:
        timeout_sec = 45

    safe_diff = _truncate_utf8(redact_secrets(diff_text), MAX_DIFF_BYTES)
    safe_criteria = redact_secrets(criteria)
    prompt = f"## Kabul Kriterleri\n{safe_criteria or '(Belirtilmedi)'}\n\n## Diff Özeti (Redacted)\n{safe_diff}"

    if dry_run:
        return {
            "status": "DRY_RUN_READY",
            "provider": provider,
            "model": model,
            "payload_bytes": len(prompt.encode("utf-8")),
            "key_present": True,
        }

    try:
        reply = _call_provider(provider, api_key, model, base_url, prompt, timeout_sec)
        safe_reply = redact_secrets(reply).replace(api_key, "[REDACTED]")
        return {
            "status": "OK",
            "tier": "T1",
            "provider": provider,
            "model": model,
            "report": safe_reply,
        }
    except urllib.error.HTTPError as exc:
        return {
            "status": "FALLBACK_T2",
            "reason": f"HTTP_{exc.code}",
            "provider": provider,
            "message": f"Harici denetçi HTTP {exc.code} döndü; T2 temiz alt ajana düşülüyor.",
        }
    except Exception as exc:
        err_msg = redact_secrets(str(exc)).replace(api_key, "[REDACTED]")
        return {
            "status": "FALLBACK_T2",
            "reason": "NETWORK_OR_TIMEOUT",
            "provider": provider,
            "message": f"Harici denetçi erişilemedi ({err_msg[:120]}); T2 temiz alt ajana düşülüyor.",
        }


def _collect_git_diff(root: Path) -> str:
    try:
        res = subprocess.run(
            ["git", "diff", "--unified=1"],
            cwd=str(root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=15,
        )
        return res.stdout if res.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="T1 Opt-in Harici AI Denetim Adaptörü")
    parser.add_argument("--root", default=".", help="Proje kök dizini")
    parser.add_argument("--criteria", default="", help="Kabul kriterleri metni")
    parser.add_argument("--diff-file", help="Özel diff dosyası (yoksa git diff)")
    parser.add_argument("--dry-run", action="store_true", help="Ağ isteği atmadan hazırlık ve redaction testi")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    diff_text = (
        Path(args.diff_file).read_text(encoding="utf-8", errors="replace")
        if args.diff_file and Path(args.diff_file).is_file()
        else _collect_git_diff(root)
    )
    result = run_audit(root=root, diff_text=diff_text, criteria=args.criteria, dry_run=args.dry_run)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
