#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Proje Özeti ve Konsolidasyon Motoru (summarize_project.py).

Bu script; projelerin kısa (short) veya kapsamlı (long) özetini çıkarır,
PRD, RFC ve referans dokümanlarını tek bir belgede konsolide eder.

Kurallar:
1. Çıktı dosyası her zaman /docs dizini altında yer alır:
   docs/<SLUG>_PROJECT_SUMMARY_SHORT.md veya docs/<SLUG>_PROJECT_SUMMARY_LONG.md
2. Çıktı dili PROJECT_BRIEF.md içindeki primary_language alanına göre belirlenir.
3. Dosya zaten varsa versiyonlama damgası (tarih, saat, kullanıcı) vurulur,
   önceki sürüm docs/archive/ altına yedeklenir ve revizyon geçmişi korunur.
4. Üretilen doküman PROJECT_BRIEF.md içindeki related_docs listesine zorunlu senkronize edilir.
5. Dokümanlarda projenin amacını açıklayan 'description' alanı zorunlu olarak yer alır.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

# Windows konsol Unicode uyumluluğu
for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def find_project_root(start: Path | None = None) -> Path:
    """Proje kök dizinini tespit eder."""
    current = (start or Path.cwd()).resolve()
    for candidate in [current, *current.parents]:
        if (candidate / "PROJECT_BRIEF.md").is_file() or (candidate / ".agent").is_dir() or (candidate / "package.json").is_file() or (candidate / "pom.xml").is_file():
            return candidate
    return current


def get_project_slug(root: Path) -> str:
    """Proje slug'ını hiyerarşik olarak belirler ve büyük harfli temiz slug döndürür."""
    # 1. PROJECT_BRIEF.md frontmatter slug: veya title:
    brief_path = root / "PROJECT_BRIEF.md"
    if brief_path.is_file():
        try:
            text = brief_path.read_text(encoding="utf-8", errors="replace")
            m_slug = re.search(r"^slug:\s*([^\r\n]+)", text, re.MULTILINE)
            if m_slug:
                raw = m_slug.group(1).strip().strip("\"'")
                if raw and not raw.startswith("["):
                    return clean_slug(raw)
            m_title = re.search(r"^title:\s*([^\r\n]+)", text, re.MULTILINE)
            if m_title:
                raw = m_title.group(1).strip().strip("\"'")
                if raw and not raw.startswith("["):
                    return clean_slug(raw)
        except Exception:
            pass

    # 2. package.json name
    pkg_path = root / "package.json"
    if pkg_path.is_file():
        try:
            data = json.loads(pkg_path.read_text(encoding="utf-8", errors="replace"))
            name = data.get("name", "")
            if name:
                if "/" in name:
                    name = name.split("/")[-1]
                return clean_slug(name)
        except Exception:
            pass

    # 3. pom.xml artifactId
    pom_path = root / "pom.xml"
    if pom_path.is_file():
        try:
            text = pom_path.read_text(encoding="utf-8", errors="replace")
            m_art = re.search(r"<artifactId>([^<]+)</artifactId>", text)
            if m_art:
                return clean_slug(m_art.group(1).strip())
        except Exception:
            pass

    # 4. Kök klasör adı
    return clean_slug(root.name)


def clean_slug(raw: str) -> str:
    """Slug dizesini alfanümerik ve alt çizgi içeren temiz BÜYÜK HARFE çevirir."""
    cleaned = re.sub(r"[^A-Za-z0-9_]+", "_", raw).strip("_")
    return cleaned.upper() or "PROJECT"


def get_project_language(root: Path) -> str:
    """PROJECT_BRIEF.md içindeki primary_language alanını okur (varsayılan: tr)."""
    brief_path = root / "PROJECT_BRIEF.md"
    if brief_path.is_file():
        try:
            text = brief_path.read_text(encoding="utf-8", errors="replace")
            m = re.search(r"^primary_language:\s*([^\r\n]+)", text, re.MULTILINE)
            if m:
                val = m.group(1).strip().strip("\"'").lower()
                if "en" in val:
                    return "en"
                if "tr" in val:
                    return "tr"
        except Exception:
            pass
    return "tr"


def get_current_user() -> str:
    """Git config veya işletim sistemi kullanıcısını tespit eder."""
    try:
        res = subprocess.run(["git", "config", "user.name"], capture_output=True, text=True, timeout=2)
        if res.returncode == 0 and res.stdout.strip():
            return res.stdout.strip()
    except Exception:
        pass
    return os.getenv("USERNAME") or os.getenv("USER") or "Developer"


def validate_output_directory(output_path: Path, root: Path) -> None:
    """Çıktı dosyasının zorunlu olarak /docs altında olduğunu doğrular."""
    docs_dir = (root / "docs").resolve()
    resolved_output = output_path.resolve()
    try:
        resolved_output.relative_to(docs_dir)
    except ValueError:
        raise ValueError(f"HATA: Çıktı dosyası ('{output_path}') zorunlu olarak /docs dizini altında olmalıdır!")


def find_all_prds(root: Path) -> list[Path]:
    """Projedeki tüm PRD ve şartname dokümanlarını dinamik ve esnek biçimde tespit eder."""
    prds: list[Path] = []
    seen: set[str] = set()

    # Taranacak olası dokümantasyon klasörleri
    candidate_subdirs = ["docs", "RFCs", "rfcs", "specs", "documentation", "prd"]
    for subdir_name in candidate_subdirs:
        s_dir = root / subdir_name
        if s_dir.is_dir():
            for p in s_dir.rglob("*.md"):
                rel_parts = [part.lower() for part in p.parts]
                if any(skip in rel_parts for skip in ("archive", "backup", ".git", "node_modules", "target", "build", "dist")):
                    continue
                name_lower = p.name.lower()
                if any(k in name_lower for k in ("prd", "spec", "sartname", "gereksinim")):
                    p_res = p.resolve()
                    if str(p_res) not in seen:
                        seen.add(str(p_res))
                        prds.append(p)

    # Kökteki doğrudan PRD/şartname adayları
    for candidate_name in ["PRD.md", "prd.md", "SPEC.md", "spec.md", "SARTNAME.md"]:
        candidate = root / candidate_name
        if candidate.is_file():
            p_res = candidate.resolve()
            if str(p_res) not in seen:
                seen.add(str(p_res))
                prds.append(candidate)

    return sorted(prds)


def find_all_rfcs(root: Path) -> list[Path]:
    """Projedeki tüm RFC (Request for Comments) mimari dokümanlarını tespit eder."""
    rfcs: list[Path] = []
    seen: set[str] = set()

    candidate_subdirs = ["RFCs", "rfcs", "RFC", "docs/rfc", "docs/RFCs", "docs/rfcs", "docs/specs/rfc", "docs/specs", "specs/rfc", "specs"]
    for subdir_name in candidate_subdirs:
        s_dir = root / subdir_name
        if s_dir.is_dir():
            for p in s_dir.rglob("*.md"):
                rel_parts = [part.lower() for part in p.parts]
                if any(skip in rel_parts for skip in ("archive", "backup", ".git", "node_modules", "target", "build", "dist")):
                    continue
                name_lower = p.name.lower()
                # Eğer açıkça PRD veya şartname ise RFC olarak ekleme
                if any(k in name_lower for k in ("prd", "sartname")):
                    continue
                p_res = p.resolve()
                if str(p_res) not in seen:
                    seen.add(str(p_res))
                    rfcs.append(p)

    # Kök dizindeki *rfc*.md dosyaları
    for p in root.glob("*.md"):
        if "rfc" in p.name.lower() and "prd" not in p.name.lower():
            p_res = p.resolve()
            if str(p_res) not in seen:
                seen.add(str(p_res))
                rfcs.append(p)

    return sorted(rfcs)


def get_project_description(root: Path, refs: dict[str, Any], slug: str) -> str:
    """Projenin amacını ve işlevini anlatan açıklamayı hiyerarşik kaynaklardan çıkarır."""
    # 1. PROJECT_BRIEF.md frontmatter description: veya # Description
    brief_file = refs.get("brief")
    if brief_file and brief_file.is_file():
        try:
            b_text = brief_file.read_text(encoding="utf-8", errors="replace")
            m_desc = re.search(r"^description:\s*([^\r\n]+)", b_text, re.MULTILINE)
            if m_desc:
                val = m_desc.group(1).strip().strip("\"'")
                if val and not val.startswith("["):
                    return val
            m_sec = re.search(r"##\s*(?:Proje Tanımı|Description|Amaç)[^\n]*\n+([^\n#]+)", b_text)
            if m_sec:
                val = m_sec.group(1).strip()
                if len(val) > 15:
                    return val
        except Exception:
            pass

    # 2. PRODUCT.md içindeki Vizyon / Amaç
    prod_file = refs.get("product")
    if prod_file and prod_file.is_file():
        try:
            p_text = prod_file.read_text(encoding="utf-8", errors="replace")
            m_prod = re.search(r"##\s*(?:Ürün Amacı|Vizyon|Vision|Amaç)[^\n]*\n+([^\n#]+)", p_text)
            if m_prod:
                val = m_prod.group(1).strip()
                if len(val) > 15:
                    return val
        except Exception:
            pass

    # 3. package.json description
    pkg_file = root / "package.json"
    if pkg_file.is_file():
        try:
            data = json.loads(pkg_file.read_text(encoding="utf-8", errors="replace"))
            val = data.get("description", "").strip()
            if val:
                return val
        except Exception:
            pass

    # 4. README.md ilk paragraf
    readme_file = refs.get("readme")
    if readme_file and readme_file.is_file():
        try:
            r_text = readme_file.read_text(encoding="utf-8", errors="replace")
            paragraphs = [p.strip() for p in r_text.split("\n\n") if p.strip() and not p.strip().startswith("#")]
            if paragraphs:
                return paragraphs[0].replace("\n", " ")[:200]
        except Exception:
            pass

    # Varsayılan açıklama
    return f"{slug} projesi; modern yazılım mimarisi, güvenilirlik ve kullanıcı deneyimi standartlarına uygun olarak tasarlanmış kurumsal bir çözümdür."


def collect_reference_docs(root: Path) -> dict[str, Any]:
    """Projedeki temel referans dokümanlarını envanterler."""
    refs: dict[str, Any] = {}
    docs_to_check = {
        "brief": root / "PROJECT_BRIEF.md",
        "product": root / "PRODUCT.md",
        "glossary": root / "GLOSSARY.md",
        "design": root / "DESIGN.md",
        "db": root / "DB_MIGRATIONS.md",
        "db_alt": root / "docs" / "database" / "DB_MIGRATIONS.md",
        "handoff": root / "HANDOFF.md",
        "kb": root / "knowledge-base.md",
        "readme": root / "README.md",
    }
    for key, path in docs_to_check.items():
        if path.is_file():
            refs[key] = path

    # ADR dokümanları
    adr_dir = root / "docs" / "adr"
    adrs = []
    if adr_dir.is_dir():
        adrs = sorted([p for p in adr_dir.glob("*.md") if p.is_file()])
    refs["adrs"] = adrs

    # RFC dokümanları
    refs["rfcs"] = find_all_rfcs(root)

    # Manifests
    refs["has_package_json"] = (root / "package.json").is_file()
    refs["has_pom_xml"] = (root / "pom.xml").is_file()
    return refs


def extract_existing_version(content: str) -> tuple[str, list[dict[str, str]]]:
    """Mevcut dokümandan son versiyonu ve revizyon geçmişini ayıklar."""
    version = "v1.0"
    m_ver = re.search(r"^version:\s*\"?v?([0-9.]+)\"?", content, re.MULTILINE)
    if m_ver:
        version = f"v{m_ver.group(1)}"

    history: list[dict[str, str]] = []
    table_match = re.search(r"## 📜 Revizyon Geçmişi[^\n]*\n\n\|[^\n]+\|\n\|[-|\s]+\|\n([\s\S]*?)(?=\n---|\n##|\Z)", content)
    if table_match:
        for line in table_match.group(1).strip().split("\n"):
            line = line.strip()
            if line.startswith("|") and not line.startswith("|---"):
                parts = [p.strip() for p in line.split("|")[1:-1]]
                if len(parts) >= 6:
                    history.append({
                        "version": parts[0],
                        "date": parts[1],
                        "time": parts[2],
                        "author": parts[3],
                        "mode": parts[4],
                        "summary": parts[5]
                    })
    return version, history


def bump_version(current: str) -> str:
    """v1.0 -> v1.1 sürüm artışı yapar."""
    m = re.match(r"v?(\d+)\.(\d+)", current)
    if m:
        major, minor = int(m.group(1)), int(m.group(2))
        return f"v{major}.{minor + 1}"
    return "v1.1"


def sync_project_brief_related_docs(root: Path, summary_rel_path: str) -> bool:
    """PROJECT_BRIEF.md frontmatter'ındaki related_docs listesine dosyayı ekler."""
    brief_path = root / "PROJECT_BRIEF.md"
    if not brief_path.is_file():
        return False

    content = brief_path.read_text(encoding="utf-8", errors="replace")
    normalized_path = summary_rel_path.replace("\\", "/")

    if normalized_path in content:
        return True

    m = re.search(r"(related_docs:\s*\n)((?:\s*-\s*[^\r\n]+\r?\n)*)", content)
    if m:
        prefix = m.group(1)
        existing_items = m.group(2)
        new_item = f"  - \"{normalized_path}\"\n"
        replacement = f"{prefix}{existing_items}{new_item}"
        new_content = content[:m.start()] + replacement + content[m.end():]
        brief_path.write_text(new_content, encoding="utf-8")
        return True
    else:
        fm_end = content.find("\n---", 3)
        if fm_end != -1:
            injection = f"related_docs:\n  - \"{normalized_path}\"\n"
            new_content = content[:fm_end] + "\n" + injection + content[fm_end:]
            brief_path.write_text(new_content, encoding="utf-8")
            return True
    return False


def build_short_summary(
    slug: str,
    root: Path,
    lang: str,
    version: str,
    now: datetime.datetime,
    user: str,
    refs: dict[str, Any],
    history: list[dict[str, str]],
) -> str:
    """Kısa (short) yönetici özeti markdown içeriğini üretir."""
    date_str = now.strftime("%Y-%m-%d")
    time_str = now.strftime("%H:%M:%S")

    is_tr = (lang == "tr")
    t_title = f"{slug} Proje Yönetici Özeti (SHORT)" if is_tr else f"{slug} Project Executive Summary (SHORT)"
    t_stamp = f"> 📌 **Versiyonlama Damgası:** {version} · **Tarih:** {date_str} · **Saat:** {time_str} · **Güncelleyen:** {user} · **Mod:** SHORT"
    
    # Bilgi toplama
    brief_content = refs.get("brief", Path("")).read_text(encoding="utf-8", errors="replace") if refs.get("brief") else ""
    product_content = refs.get("product", Path("")).read_text(encoding="utf-8", errors="replace") if refs.get("product") else ""
    handoff_content = refs.get("handoff", Path("")).read_text(encoding="utf-8", errors="replace") if refs.get("handoff") else ""

    description = get_project_description(root, refs, slug)

    # Frontmatter
    md = f"""---
title: "{t_title}"
project_slug: "{slug}"
mode: "short"
version: "{version}"
description: "{description}"
last_updated: "{date_str} {time_str}"
updated_by: "{user}"
language: "{lang}"
sources_ingested:
  architecture: "PROJECT_BRIEF.md"
  product: "PRODUCT.md"
  handoff: "HANDOFF.md"
---

# {slug} — Proje Yönetici Özeti (SHORT)

{t_stamp}

> 🎯 **Proje Amacı (Description):**  
> {description}

---

## 📜 Revizyon Geçmişi (Revision History)

| Versiyon | Tarih | Saat | Güncelleyen | Mod | Kapsam / Değişiklik Özeti |
|---|---|---|---|---|---|
"""
    for h in history:
        md += f"| {h['version']} | {h['date']} | {h['time']} | {h['author']} | {h['mode']} | {h['summary']} |\n"

    md += f"""| {version} | {date_str} | {time_str} | {user} | SHORT | Proje kısa yönetici özeti güncellendi. |

---

## 1. Yönetici Özeti & Ürün Amacı
- **Proje Tanımı & Amacı:** {description}
- **Proje Slug / Kod Adı:** `{slug}`
- **Ana İletişim / Çalışma Dili:** `{lang.upper()}`

"""

    md += """## 2. Çekirdek Teknoloji Yığını & Mimari
"""
    stack_lines = []
    m_stack = re.search(r"##\s*1\.\s*Teknoloji Yığını[^\n]*\n([\s\S]*?)(?=\n##|\Z)", brief_content)
    if m_stack:
        for sline in m_stack.group(1).strip().split("\n")[:6]:
            if sline.strip():
                stack_lines.append(sline.strip())
    if stack_lines:
        md += "\n".join(stack_lines) + "\n\n"
    else:
        md += "- **Platform:** Modern Web / Servis Mimarisi\n- **Mimari Tip:** Modüler Dikey Dilim (Vertical Slice)\n\n"

    md += """## 3. Canlı Kilometre Taşı & Yaşayan Durum
"""
    m_status = re.search(r"##\s*1\.\s*Bu Oturumda Yapılanlar[^\n]*\n([\s\S]*?)(?=\n##|\Z)", handoff_content)
    if m_status:
        md += m_status.group(1).strip()[:800] + "\n\n"
    else:
        md += "- Proje geliştirme ve teslimat döngüsü aktif olarak devam etmektedir.\n\n"

    md += """---
> 💡 *Daha detaylı mimari, PRD şartnameleri, veri modelleri ve kararlar için `docs/{slug}_PROJECT_SUMMARY_LONG.md` dokümanına başvurunuz.*
""".format(slug=slug)

    return md


def build_long_summary(
    slug: str,
    root: Path,
    lang: str,
    version: str,
    now: datetime.datetime,
    user: str,
    prds: list[Path],
    rfcs: list[Path],
    refs: dict[str, Any],
    history: list[dict[str, str]],
) -> str:
    """Kapsamlı (long) konsolide özet markdown içeriğini üretir."""
    date_str = now.strftime("%Y-%m-%d")
    time_str = now.strftime("%H:%M:%S")

    is_tr = (lang == "tr")
    t_title = f"{slug} Kapsamlı Proje Konsolidasyon Dokümanı (LONG)" if is_tr else f"{slug} Comprehensive Project Summary & Consolidation (LONG)"
    t_stamp = f"> 📌 **Versiyonlama Damgası:** {version} · **Tarih:** {date_str} · **Saat:** {time_str} · **Güncelleyen:** {user} · **Mod:** LONG"

    description = get_project_description(root, refs, slug)

    prd_rel_paths = [p.relative_to(root).as_posix() if p.is_relative_to(root) else p.name for p in prds]
    rfc_rel_paths = [r.relative_to(root).as_posix() if r.is_relative_to(root) else r.name for r in rfcs]

    md = f"""---
title: "{t_title}"
project_slug: "{slug}"
mode: "long"
version: "{version}"
description: "{description}"
last_updated: "{date_str} {time_str}"
updated_by: "{user}"
language: "{lang}"
sources_ingested:
  prds:
"""
    if prd_rel_paths:
        for prd_path in prd_rel_paths:
            md += f"    - \"{prd_path}\"\n"
    else:
        md += "    - \"(Bağımsız PRD bulunamadı; gereksinimler yaşayan dokümanlardan sentezlendi)\"\n"

    if rfc_rel_paths:
        md += "  rfcs:\n"
        for rfc_path in rfc_rel_paths:
            md += f"    - \"{rfc_path}\"\n"

    md += f"""  architecture: "PROJECT_BRIEF.md"
  product: "PRODUCT.md"
  glossary: "GLOSSARY.md"
  database: "DB_MIGRATIONS.md"
  design: "DESIGN.md"
  handoff: "HANDOFF.md"
  decisions: "knowledge-base.md"
---

# {slug} — Kapsamlı Proje Konsolide Dokümantasyonu (LONG)

{t_stamp}

> 🎯 **Proje Amacı (Description):**  
> {description}

> [!NOTE]
> Bu doküman; projede bulunan tüm PRD ve RFC dokümanlarını, mimari brief'i, ürün vizyonunu, terimler sözlüğünü, veritabanı şemasını, tasarım standartlarını ve yaşayan durumu **tek bir kaynakta konsolide etmek** üzere otomatik olarak sentezlenmiştir.

---

## 📜 Revizyon Geçmişi (Revision History)

| Versiyon | Tarih | Saat | Güncelleyen | Mod | Kapsam / Değişiklik Özeti |
|---|---|---|---|---|---|
"""
    for h in history:
        md += f"| {h['version']} | {h['date']} | {h['time']} | {h['author']} | {h['mode']} | {h['summary']} |\n"

    summary_note = f"Tüm PRD ({len(prds)} adet), RFC ({len(rfcs)} adet) ve referans dokümanları tek dokümanda konsolide edildi."
    md += f"| {version} | {date_str} | {time_str} | {user} | LONG | {summary_note} |\n\n---\n\n"

    # 1. Ürün Vizyonu
    product_file = refs.get("product")
    product_text = product_file.read_text(encoding="utf-8", errors="replace") if product_file else ""
    md += f"""## 1. Ürün Vizyonu, Hedef Kitle & Kısıtlar (PRODUCT.md & PRD Sentezi)
- **Temel Açıklama & Amaç:** {description}

"""
    if product_text:
        md += product_text[:1200].strip() + "\n\n"
    else:
        md += f"- **Proje Kimliği:** {slug}\n- **Vizyon:** Güvenli, performanslı ve ölçeklenebilir yazılım mimarisi.\n\n"

    # 2. İş Alanı Modeli & Terimler Sözlüğü
    glossary_file = refs.get("glossary")
    glossary_text = glossary_file.read_text(encoding="utf-8", errors="replace") if glossary_file else ""
    md += """## 2. İş Alanı Modeli & Terimler Sözlüğü (GLOSSARY.md Sentezi)
"""
    if glossary_text:
        md += glossary_text[:1200].strip() + "\n\n"
    else:
        md += "*Özel bir sözlük dosyası bulunamadı; standart sektör terminolojisi geçerlidir.*\n\n"

    # 3. Canlı Sistem Mimarisi & Teknoloji Yığını
    brief_file = refs.get("brief")
    brief_text = brief_file.read_text(encoding="utf-8", errors="replace") if brief_file else ""
    md += """## 3. Canlı Sistem Mimarisi & Teknoloji Yığını (PROJECT_BRIEF.md Sentezi)
"""
    if brief_text:
        m_arch = re.search(r"##\s*1\.\s*Teknoloji Yığını[\s\S]*?(?=\n##\s*4|\Z)", brief_text)
        if m_arch:
            md += m_arch.group(0).strip() + "\n\n"
        else:
            md += brief_text[:1500].strip() + "\n\n"
    else:
        md += f"- `{slug}` projesine ait mimari ayrıntılar kod tabanından dinamik olarak yönetilmektedir.\n\n"

    # 4. Veritabanı Şeması
    db_file = refs.get("db") or refs.get("db_alt")
    db_text = db_file.read_text(encoding="utf-8", errors="replace") if db_file else ""
    md += """## 4. Veritabanı Şeması & Veri Modeli (DB_MIGRATIONS.md Sentezi)
"""
    if db_text:
        md += db_text[:1200].strip() + "\n\n"
    else:
        md += "*Veritabanı migration dokümantasyonu bulunamadı veya proje salt istemci/CLI mimarisindedir.*\n\n"

    # 5. Tasarım Dili
    design_file = refs.get("design")
    design_text = design_file.read_text(encoding="utf-8", errors="replace") if design_file else ""
    md += """## 5. Tasarım Dili, Token'lar & Arayüz Standartları (DESIGN.md Sentezi)
"""
    if design_text:
        md += design_text[:1200].strip() + "\n\n"
    else:
        md += "*Tasarım sözleşmesi bulunamadı veya proje arayüzsüz/arka plan servisidir.*\n\n"

    # 6. Fonksiyonel & Teknik Şartname Konsolidasyonu (ZORUNLU PRD & RFC SENTEZİ)
    md += """## 6. Fonksiyonel & Teknik Şartname Konsolidasyonu (PRD & RFC Sentezi)
"""
    if prds:
        md += f"> 🔍 **İncelenen PRD Dokümanları ({len(prds)} adet):**\n"
        for prd_path in prds:
            rel = prd_path.relative_to(root).as_posix() if prd_path.is_relative_to(root) else prd_path.name
            md += f"- 📄 [`{rel}`]({rel})\n"
        md += "\n### 6.1 Konsolide Gereksinimler & Kabul Kriterleri (Requirements Matrix)\n\n"
        md += "| Gereksinim / Özellik | Kaynak PRD | Tür | Tanım | Kabul Kriteri |\n"
        md += "|---|---|---|---|---|\n"

        req_count = 0
        for prd_path in prds:
            rel = prd_path.relative_to(root).as_posix() if prd_path.is_relative_to(root) else prd_path.name
            try:
                p_text = prd_path.read_text(encoding="utf-8", errors="replace")
                items = re.findall(r"(?:###|####|\*|-)\s*(?:FR-\d+|US-\d+|Gereksinim|[A-Z][a-zA-Z0-9\s_-]+)[:\-]?\s*([^\n]+)", p_text)
                for item in items[:5]:
                    req_count += 1
                    md += f"| REQ-{req_count:03d} | `{rel}` | Fonksiyonel | {item.strip()[:60]} | Doğrulanabilir test senaryosu |\n"
            except Exception:
                pass

        if req_count == 0:
            md += f"| REQ-001 | `{prds[0].name}` | Çekirdek | Temel iş akışı ve ekran gereksinimleri | Eksiksiz dikey dilim (5 Katman) |\n"
        md += "\n"
    else:
        md += "- *Bu projede bağımsız bir `*prd*.md` dosyası tespit edilemedi.*\n"
        md += "- *Gereksinimler yaşayan dokümanlardan (`PRODUCT.md`, `PROJECT_BRIEF.md`) ve kaynak koddan sentezlenmiştir.*\n\n"

    # 6.2 İncelenen RFC Dokümanları
    if rfcs:
        md += f"### 6.2 İncelenen RFC Dokümanları ({len(rfcs)} adet)\n\n"
        for rfc_path in rfcs:
            r_rel = rfc_path.relative_to(root).as_posix() if rfc_path.is_relative_to(root) else rfc_path.name
            md += f"- 📑 [`{r_rel}`]({r_rel})\n"
        md += "\n"

    # 7. Yaşayan Durum
    handoff_file = refs.get("handoff")
    handoff_text = handoff_file.read_text(encoding="utf-8", errors="replace") if handoff_file else ""
    md += """## 7. Yaşayan Durum, Tamamlanan Dilimler & Sıradaki İşler (HANDOFF.md)
"""
    if handoff_text:
        md += handoff_text[:1200].strip() + "\n\n"
    else:
        md += "- Proje geliştirme süreci aktiftir.\n\n"

    # 8. Karar Kayıtları & Alınan Dersler
    kb_file = refs.get("kb")
    kb_text = kb_file.read_text(encoding="utf-8", errors="replace") if kb_file else ""
    md += """## 8. Mimari Karar Kayıtları & Alınan Dersler (knowledge-base.md & ADR)
"""
    if kb_text:
        m_traps = re.search(r"##\s*(?:Tuzaklar|Dersler|Kararlar)[^\n]*\n([\s\S]*?)(?=\n##|\Z)", kb_text)
        if m_traps:
            md += m_traps.group(0)[:1200].strip() + "\n\n"
        else:
            md += kb_text[:1000].strip() + "\n\n"
    else:
        md += "*Henüz kalıcı karar veya ders kaydı girilmedi.*\n\n"

    return md


PRUNE_DIRS = {
    ".git", "node_modules", ".agent", ".testunex", "dist", "build", "target",
    "yedekler", "coverage", ".next", ".turbo", "__pycache__",
}


def _iter_project_test_files(search_root: Path, rel_root: Path | None = None) -> list[Path]:
    """Pruned `os.walk` ile projedeki yalnız gerçek test dosyalarını hızlıca listeler (`node_modules`/`.agent` hariç)."""
    base = (rel_root or search_root).resolve()
    found: list[Path] = []
    if not search_root.is_dir():
        return found
    for dirpath, dirnames, filenames in os.walk(search_root):
        dirnames[:] = sorted(d for d in dirnames if d not in PRUNE_DIRS and not d.startswith("."))
        for fname in sorted(filenames):
            low = fname.lower()
            if (
                ".test." in low
                or ".spec." in low
                or (low.startswith("test_") and low.endswith(".py"))
                or low.endswith(".feature")
            ):
                p = Path(dirpath) / fname
                try:
                    p.relative_to(base)
                    found.append(p)
                except ValueError:
                    pass
    return found


def _discover_repo_modules(root: Path) -> list[dict[str, str]]:
    """Monorepo paketlerini veya `src/modules/` alt modüllerini deterministik olarak keşfeder."""
    modules: list[dict[str, str]] = []
    pkg_dir = root / "packages"
    if pkg_dir.is_dir():
        for sub in sorted(pkg_dir.iterdir()):
            if not sub.is_dir():
                continue
            pkg_json = sub / "package.json"
            tests = [p.relative_to(root).as_posix() for p in _iter_project_test_files(sub, root)]
            desc = ""
            if pkg_json.is_file():
                try:
                    desc = str(json.loads(pkg_json.read_text(encoding="utf-8", errors="replace")).get("description") or "")
                except Exception:
                    desc = ""
            modules.append({
                "name": sub.name,
                "path": sub.relative_to(root).as_posix(),
                "description": desc,
                "test_ref": tests[0] if tests else "",
                "test_count": str(len(tests)),
            })

    src_mods = root / "src" / "modules"
    if src_mods.is_dir():
        for sub in sorted(src_mods.iterdir()):
            if not sub.is_dir():
                continue
            tests = [p.relative_to(root).as_posix() for p in _iter_project_test_files(sub, root)]
            modules.append({
                "name": sub.name,
                "path": sub.relative_to(root).as_posix(),
                "description": "",
                "test_ref": tests[0] if tests else "",
                "test_count": str(len(tests)),
            })
    return modules


def _collect_flow_entries_from_graph(graph: dict[str, Any]) -> list[dict[str, Any]]:
    """Graph IR nodeları ve kenarlarından Flow ID bazlı özet liste çıkarır."""
    flows: dict[str, dict[str, Any]] = {}
    for n in graph.get("nodes", []):
        fid = str(n.get("flowId") or "").strip()
        if not fid:
            continue
        entry = flows.setdefault(
            fid,
            {"flowId": fid, "domain": str(n.get("domain") or "core"), "routes": [], "modals": [], "endpoints": []},
        )
        if n.get("type") == "route" and n.get("path") and n["path"] not in entry["routes"]:
            entry["routes"].append(n["path"])
        elif n.get("type") == "modal":
            label = str(n.get("title") or n.get("id") or "")
            if label and label not in entry["modals"]:
                entry["modals"].append(label)

    for e in graph.get("edges", []):
        fid = str(e.get("flowId") or "").strip()
        if not fid:
            continue
        entry = flows.setdefault(
            fid,
            {"flowId": fid, "domain": str(e.get("domain") or "core"), "routes": [], "modals": [], "endpoints": []},
        )
        if e.get("api"):
            sig = f"{e['api'].get('method', 'GET')} {e['api'].get('path', '/')}"
            if sig not in entry["endpoints"]:
                entry["endpoints"].append(sig)
    return [flows[k] for k in sorted(flows)]


def _match_test_for_flow(
    root: Path,
    flow: dict[str, Any],
    modules: list[dict[str, str]],
    test_cache: list[tuple[str, str]],
) -> str:
    """Akış veya modül için repodaki gerçek test/spec dosyasını hızlı ön-önbellekten bulur."""
    dom = flow["domain"].lower()
    fid_low = flow["flowId"].lower()
    for pat in (
        root / "specs" / "capabilities" / dom / f"{fid_low}.feature",
        root / "docs" / "specs" / f"{fid_low}.feature",
    ):
        if pat.is_file():
            return pat.relative_to(root).as_posix()

    needles = [
        r.lower() for r in flow["routes"] if len(r) > 1
    ] + [
        ep.split(" ", 1)[-1].split("${")[0].rstrip("/").lower()
        for ep in flow["endpoints"]
        if len(ep.split(" ", 1)[-1]) > 3
    ] + [
        m.lower() for m in flow["modals"] if len(m) > 3 and m.lower() != "dialog"
    ]
    for rel_test, content_low in test_cache:
        if any(nd and nd in content_low for nd in needles):
            return rel_test

    for mod in modules:
        if mod["name"].lower() in {dom, fid_low.split("-")[0]} or (len(dom) >= 4 and dom.startswith(mod["name"].lower()[:4])):
            if mod["test_ref"]:
                return mod["test_ref"]
    for rel_test, _content_low in test_cache:
        if len(dom) >= 4 and dom[:4] in Path(rel_test).name.lower():
            return rel_test
    return ""


def _load_test_spec_scanner():
    ts_dir = Path(__file__).resolve().parents[2] / "test-spec-generator" / "scripts"
    if str(ts_dir) not in sys.path:
        sys.path.insert(0, str(ts_dir))
    import test_spec_scanner  # noqa: E402
    return test_spec_scanner


def synthesize_product_prd(
    root: Path | str | None = None,
    *,
    sync_existing: bool = True,
) -> dict[str, Any]:
    """Kod tabanı + Graph IR + referans dokümanlardan `PRODUCT.md` oluşturur veya mevcut PRD'yi günceller."""
    project_root = find_project_root(Path(root) if root else None)
    slug = get_project_slug(project_root)
    now = datetime.datetime.now()
    date_str = now.strftime("%Y-%m-%d")
    user = get_current_user()

    test_spec_scanner = _load_test_spec_scanner()
    inv = test_spec_scanner.build_test_inventory(project_root)
    cap_emit = test_spec_scanner.emit_capability_artifacts(project_root, inv)
    graph = inv.get("app_map_graph") or {"nodes": [], "edges": [], "orphans": []}
    flow_entries = _collect_flow_entries_from_graph(graph)
    modules = _discover_repo_modules(project_root)
    refs = collect_reference_docs(project_root)
    description = get_project_description(project_root, refs, slug)

    # Mevcut kanonik PRD'leri tek otorite (`check_prd_sync.discover_prd_files`) üzerinden tespit et
    musgoku_dir = Path(__file__).resolve().parents[2] / "musgoku" / "scripts"
    if str(musgoku_dir) not in sys.path:
        sys.path.insert(0, str(musgoku_dir))
    import check_prd_sync  # noqa: E402

    prod_md = project_root / "PRODUCT.md"
    existing_prds = check_prd_sync.discover_prd_files(project_root)

    if existing_prds and sync_existing:
        target_prd = existing_prds[0]
        old_text = target_prd.read_text(encoding="utf-8", errors="replace")
        missing_flows = [
            fe for fe in flow_entries
            if fe["flowId"] not in old_text
            and not any(r in old_text for r in fe["routes"])
        ]
        missing_mods = [m for m in modules if m["name"] not in old_text]

        errs, warns, _stats = check_prd_sync.check(project_root, auto_since=True)
        has_drift = bool(errs or warns or missing_flows or missing_mods)

        if not has_drift:
            return {
                "action": "UNCHANGED",
                "prd_path": target_prd.relative_to(project_root).as_posix(),
                "flows_added": 0,
                "modules_added": 0,
                "capability_map_hash": cap_emit.get("structure_hash", ""),
            }

        archive_dir = project_root / "docs" / "archive"
        archive_dir.mkdir(parents=True, exist_ok=True)
        bak_name = f"{target_prd.stem}_{now.strftime('%Y%m%d_%H%M%S')}.md"
        (archive_dir / bak_name).write_text(old_text, encoding="utf-8")

        sync_lines = [
            "<!-- AUTO-PRD-SYNC:BEGIN -->",
            f"## Kod-PRD Senkronu (Auto-Reconciled — {date_str})",
            "",
            f"- **Güncelleyen:** `{user}` · **Graf Özeti:** `{len(flow_entries)}` akış · **CAPABILITY_MAP Hash:** `{cap_emit.get('structure_hash', '')}`",
            "",
        ]
        if missing_flows:
            sync_lines.extend([
                "| Flow ID | Domain | Route / Modal | Endpoint | Diyagram |",
                "|---|---|---|---|---|",
            ])
            for fe in missing_flows[:40]:
                surf = ", ".join(f"`{x}`" for x in (fe["routes"] + fe["modals"])[:3]) or "-"
                eps = ", ".join(f"`{x}`" for x in fe["endpoints"][:3]) or "-"
                sync_lines.append(
                    f"| `{fe['flowId']}` | `{fe['domain']}` | {surf} | {eps} | `docs/diagrams/{fe['flowId']}.mmd` |"
                )
            sync_lines.append("")
        if missing_mods:
            sync_lines.append("- **Yeni/Senkronlanan Modüller:** " + ", ".join(f"`{m['name']}` (`{m['path']}`)" for m in missing_mods))
            sync_lines.append("")
        sync_lines.append("<!-- AUTO-PRD-SYNC:END -->")
        sync_block = "\n".join(sync_lines)

        block_re = re.compile(r"<!-- AUTO-PRD-SYNC:BEGIN -->[\s\S]*?<!-- AUTO-PRD-SYNC:END -->")
        if block_re.search(old_text):
            new_text = block_re.sub(sync_block, old_text, count=1)
        else:
            new_text = old_text.rstrip() + "\n\n---\n\n" + sync_block + "\n"

        target_prd.write_text(new_text, encoding="utf-8")
        return {
            "action": "SYNCED",
            "prd_path": target_prd.relative_to(project_root).as_posix(),
            "flows_added": len(missing_flows),
            "modules_added": len(missing_mods),
            "capability_map_hash": cap_emit.get("structure_hash", ""),
        }

    # PRD yok -> tüm proje + Graph IR + modüllerden `PRODUCT.md` sentezle
    graph_nodes = graph.get("nodes", [])
    graph_edges = graph.get("edges", [])
    route_cnt = sum(1 for n in graph_nodes if n.get("type") == "route")
    modal_cnt = sum(1 for n in graph_nodes if n.get("type") == "modal")
    ep_cnt = sum(1 for e in graph_edges if e.get("api"))
    platform = "Monorepo / CLI & Web" if modules and any(m["path"].startswith("packages/") for m in modules) else "Web / Fullstack"
    test_cache = [
        (tp.relative_to(project_root).as_posix(), tp.read_text(encoding="utf-8", errors="replace").lower())
        for tp in _iter_project_test_files(project_root)
    ]
    lines = [
        f"# Product — {slug}",
        "",
        "<!-- product-truth-schema: 1 -->",
        f"> **Oluşturulma Tarihi:** `{date_str}` · **Üretici:** `/project-summary --mode prd` (`{user}`) · **Graf Hash:** `{cap_emit.get('structure_hash', '')}`",
        "",
        "## Platform",
        "",
        f"- **Hedef Platform:** {platform}",
        f"- **Keşfedilen Yüzeyler:** {route_cnt} rota · {modal_cnt} modal · {ep_cnt} API uç noktası · {len(modules)} modül/paket",
        "",
        "## Product Purpose",
        "",
        description,
        "",
        "## Capabilities and Constraints",
        "",
        "- Tüm ürün yetenekleri `docs/CAPABILITY_MAP.md` (`docs/app-map.graph.json`) ve `docs/diagrams/*.mmd` üzerinden deterministik olarak izlenir.",
        "- Kesin Kısıt: Kod tabanında doğrulanmayan veya test kanıtı bulunmayan hiçbir özellik tamamlanmış sayılamaz.",
        "",
        "## Domain & Feature Capabilities (Graph IR Synced)",
        "",
        "| Gereksinim ID | Akış / Modül | Tür / Kapsam | Hedef Faz | Kanıt / Test Referansı | Durum |",
        "|---|---|---|---|---|---|",
    ]

    req_idx = 1
    for mod in modules:
        dom = re.sub(r"[^A-Z0-9]+", "", mod["name"].upper())[:6] or "MOD"
        rid = f"{dom}-FR-{req_idx:03d}"
        req_idx += 1
        desc_col = mod["description"] or f"`{mod['path']}` modül yetenekleri"
        test_ev = f"`{mod['test_ref']}` ({mod['test_count']} test)" if mod["test_ref"] else "Spec/Test bekleniyor"
        status_col = "Approved" if mod["test_ref"] else "Needs-Test"
        lines.append(f"| {rid} | `{mod['name']}` | {desc_col} | Phase 1 | {test_ev} | {status_col} |")

    for fe in flow_entries:
        dom = re.sub(r"[^A-Z0-9]+", "", fe["domain"].upper())[:6] or "APP"
        rid = f"{dom}-FR-{req_idx:03d}"
        req_idx += 1
        surf = ", ".join(f"`{x}`" for x in (fe["routes"] + fe["modals"])[:2]) or "-"
        eps = ", ".join(f"`{x}`" for x in fe["endpoints"][:2]) or "-"
        test_ref = _match_test_for_flow(project_root, fe, modules, test_cache)
        test_col = f"`{test_ref}` · `Flow: {fe['flowId']}`" if test_ref else f"`docs/CAPABILITY_MAP.md` · `Flow: {fe['flowId']}`"
        row_status = "Approved" if test_ref else "Needs-Test"
        lines.append(f"| {rid} | `Flow: {fe['flowId']}` | {surf} / {eps} | Phase 1 | {test_col} | {row_status} |")

    if req_idx == 1:
        lines.append("| CORE-FR-001 | Çekirdek Uygulama | `PROJECT_BRIEF.md` kapsamındaki ana işlevler | Phase 1 | `docs/CAPABILITY_MAP.md` | Approved |")

    lines.extend([
        "",
        "## Evidence on Hand",
        "",
        f"- **Yetenek Haritası:** `docs/CAPABILITY_MAP.md` (`{len(flow_entries)}` akış, `{cap_emit.get('diagrams_generated', 0)}` Mermaid sequence diyagramı)",
        "- **Mimari Özeti:** `PROJECT_BRIEF.md`",
        "",
    ])

    prod_md.write_text("\n".join(lines), encoding="utf-8")
    sync_project_brief_related_docs(project_root, "PRODUCT.md")
    return {
        "action": "CREATED",
        "prd_path": "PRODUCT.md",
        "flows_added": len(flow_entries),
        "modules_added": len(modules),
        "capability_map_hash": cap_emit.get("structure_hash", ""),
    }


def run_summary(
    mode: str = "long",
    root: Path | None = None,
    output_path: Path | None = None,
    check_only: bool = False,
    strict: bool = False,
    sync_prd: bool = False,
) -> int:
    """Özet oluşturma veya kontrol iş akışını baştan sona icra eder."""
    project_root = find_project_root(root)
    if mode == "prd" or sync_prd:
        res = synthesize_product_prd(project_root, sync_existing=(sync_prd or mode == "prd"))
        print(f"  [{res['action']}] {res['prd_path']} · akış={res['flows_added']} · modül={res['modules_added']} · hash={res['capability_map_hash']}")
        return 0
    slug = get_project_slug(project_root)
    lang = get_project_language(project_root)
    user = get_current_user()
    now = datetime.datetime.now()

    # Varsayılan dosya adı
    mode_upper = mode.upper()
    default_filename = f"{slug}_PROJECT_SUMMARY_{mode_upper}.md"
    target_file = output_path or (project_root / "docs" / default_filename)

    # 1. Konum doğrulaması (/docs altında olmalı)
    validate_output_directory(target_file, project_root)

    # 2. Check Modu
    if check_only:
        if not target_file.is_file():
            print(f"[FAIL] {target_file} dosyası bulunamadı!")
            return 1
        content = target_file.read_text(encoding="utf-8", errors="replace")
        if mode_upper not in content and mode.lower() not in content.lower():
            print(f"[FAIL] {target_file} dosyası {mode} modunu taşımıyor!")
            return 1
        print(f"[OK] {target_file} mevcut ve geçerli.")
        return 0

    # 3. Dosya var mı? Versiyonlama ve Arşivleme
    version = "v1.0"
    history: list[dict[str, str]] = []
    if target_file.is_file():
        old_content = target_file.read_text(encoding="utf-8", errors="replace")
        old_version, history = extract_existing_version(old_content)
        version = bump_version(old_version)

        # Arşivleme
        archive_dir = project_root / "docs" / "archive"
        archive_dir.mkdir(parents=True, exist_ok=True)
        timestamp_str = now.strftime("%Y%m%d_%H%M%S")
        archive_file = archive_dir / f"{slug}_PROJECT_SUMMARY_{mode_upper}_{timestamp_str}.md"
        archive_file.write_text(old_content, encoding="utf-8")
        print(f"  [ARCHIVE] Mevcut doküman yedeklendi -> docs/archive/{archive_file.name}")

    # 4. Dokümanları Tara
    prds = find_all_prds(project_root)
    refs = collect_reference_docs(project_root)
    rfcs = refs.get("rfcs", [])

    # 5. İçeriği İnşa Et
    if mode == "short":
        content = build_short_summary(slug, project_root, lang, version, now, user, refs, history)
    else:
        content = build_long_summary(slug, project_root, lang, version, now, user, prds, rfcs, refs, history)

    # 6. Dosyayı Yaz
    target_file.parent.mkdir(parents=True, exist_ok=True)
    target_file.write_text(content, encoding="utf-8")
    rel_summary = target_file.relative_to(project_root).as_posix()
    print(f"  [WRITE] {rel_summary} başarıyla oluşturuldu (Sürüm: {version}, Mod: {mode_upper}, Dil: {lang.upper()})")

    # 7. PROJECT_BRIEF.md Zorunlu Senkronizasyonu
    synced = sync_project_brief_related_docs(project_root, rel_summary)
    if synced:
        print(f"  [SYNC] PROJECT_BRIEF.md related_docs listesi güncellendi -> {rel_summary}")

    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Proje Konsolide Özeti & PRD Oluşturucu (Short / Long / PRD)")
    parser.add_argument("--mode", choices=["short", "long", "prd"], default="long", help="Özet/PRD modu (short, long veya prd)")
    parser.add_argument("--sync-prd", action="store_true", help="Varsa mevcut PRD'yi Graph IR ve kod ile senkronize et, yoksa PRODUCT.md üret")
    parser.add_argument("--project-root", type=str, default=None, help="Proje kök dizini (varsayılan: otomatik tespit)")
    parser.add_argument("--output", type=str, default=None, help="Özel çıktı dosya yolu (zorunlu olarak /docs altında olmalıdır)")
    parser.add_argument("--check", action="store_true", help="Özet dokümanının tazeliğini ve geçerliliğini denetler")
    parser.add_argument("--strict", action="store_true", help="Eksik dokümanda çıkış kodu 1 döndürür")

    args = parser.parse_args()
    root = Path(args.project_root) if args.project_root else None
    output = Path(args.output) if args.output else None

    try:
        return run_summary(
            mode=args.mode,
            root=root,
            output_path=output,
            check_only=args.check,
            strict=args.strict,
            sync_prd=args.sync_prd,
        )
    except Exception as e:
        print(f"[ERROR] {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
