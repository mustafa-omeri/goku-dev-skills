# Feature Architect v2.5 — SARIF 2.1.0, Baseline Diff ve V12 Waiver Rehberi (`sarif-and-waivers.md`)

> `/council` Dalga 1 ile eklenen sıfır-bağımlılıklı (`stdlib`) birlikte çalışabilirlik, ardışık koşu delta ve istisna yönetişim sözleşmesi.

## 1. Yeni CLI Bayrakları

- **`fa_scan.py`:**
  - `--incremental`: Hedef repoda `.fa/cache/fingerprints.json` üzerinden `NONE | CONTENT | STRUCTURAL` sınıflandırması yapar (varsayılan kapalı — salt-okuma garantisi).
  - `--baseline <path>`: Önceki `context-snapshot.json`, `merged.json` veya `*.sarif` çıktısıyla karşılaştırır (`baseline_diff`).
  - `--sarif-out <path.sarif>`: Bulguları OASIS SARIF `2.1.0` formatında (`partialFingerprints`, `baselineState`, `suppressions`) dışa aktarır.
- **`council_merger.py`:**
  - `--baseline <path>`: `new | unchanged | updated | absent` delta hesabı ve `resolved_items[]` listesi üretir.
  - `--waivers <council-waivers.json>`: V12 istisna yönetişimini uygular (`waived_findings[]` + `governance.v12_waiver_warnings[]`).
  - `--allow-critical-breakglass`: `CRITICAL+SECURITY` için yalnız `<=30 gün` vadeli, insan onaylı ve `mitigation_plan`'lı break-glass opt-in bayrağı (`60.0 CRITICAL` olgunluk tavanı **kaldırılmaz**).
  - `--sarif-out <path.sarif>`: Aktif ve waived bulguları SARIF `2.1.0` olarak dışa aktarır.

## 2. `council-waivers.json` Sözleşmesi

```json
{
  "schema_version": "feature-architect/waivers@1",
  "waivers": [
    {
      "fingerprint": "sha256:...",
      "finding_id": "QA-01",
      "status": "accepted",
      "kind": "external",
      "justification": "En az 15 karakter (CRITICAL break-glass için >=30 karakter gerekçe).",
      "mitigation_plan": "CRITICAL break-glass için zorunlu düzeltme planı.",
      "approved_by": "insan-onayci",
      "expires_at": "2027-01-15"
    }
  ]
}
```

- **Anti-Self-Waiver:** `ai`, `agent`, `llm`, `bot`, `auto`, `council`, `assistant`, `copilot`, `claude`, `gemini` önekli onaycılar `WAIVER_INVALID_APPROVER` ile reddedilir.
- **V8 Zero-Drop:** Waived `CRITICAL`/`HIGH` bulgular `must_carry_ids` içinde kalır; `--check-report` bu ID'lerin rapordaki **Kabul Edilen İstisnalar / Waiver Kaydı (V12)** bölümünde yer almasını zorunlu tutar.

## 3. Harici Rapor Adaptörleri (`skill_adapters.py`)

Repoda `docs/plans/` altında mevcutsa otomatik içe aktarılır (yoksa `applicable=False`):
- `*audit*.json`: Kardeş skill bulguları (`security-audit`, `prelaunch`, `code-review`).
- `*.sarif` / `*.sarif.json`: OASIS SARIF `2.1.0` (Semgrep, CodeQL, ESLint, Trivy; path-traversal URI'leri engellenir).
- `*dependency-cruiser*.json`: Döngüsel ve yasaklı bağımlılık ihlalleri.
- `*spectral*.json`: OpenAPI / AsyncAPI sözleşme lint bulguları (`API_CONTRACT_LINT`).

## 4. Evrimsel Kod Zekâsı (`git_hotspots.py` — Dalga 2)

- **Adaptif Pencere (`Q3` Kilitli):** Varsayılan `6 months ago` / maks. `200` commit; `< 30` commit varsa otomatik `12 months ago` / maks. `400` commit genişler ve `evolutionary_summary.window_used` + `adaptive_widened` raporlanır.
- **Override Bayrakları:** `fa_scan.py --git-window "<N days|weeks|months|years ago | YYYY-MM-DD>" --git-max-commits <1..2000>` (`shell=False`, allowlist dışındaki değerler `exit 2`).
- **Gürültü & PII Kalkanı:** Merge commit'leri, `> 15` dosyalık bulk commit'ler, lockfile/`dist`/`build`/`*.min.*`/`*.md` dışlanır. Geliştirici e-postaları (`%aE`) yalnız bellek içi SHA-256 ile sayılarak `unique_authors_count` üretilir; ham e-posta **asla** yazılmaz.
- **Sıcaklık Önceliklendirmesi:** `council_merger.py`, `snapshot.evolutionary_summary.hotspot_files` kümesini `evolution.build_evolution_horizon()`'a ileterek aktif hotspot'taki `MEDIUM` bulguları `now` ufkuna yükseltir (`V3`: tüm `git_hotspots` bulguları `INFERRED` tavanındadır; shallow clone'da `confidence <= 40`).

## 5. Bağlam-Yalın Şapka Paketleri (`review_units.py --emit-packets` — Dalga 3)

- **Komut:** `python .agent/skills/feature-architect/scripts/review_units.py --kg knowledge-graph.json --snapshot context-snapshot.json [--waivers council-waivers.json] --emit-packets <out-dir>`
- **Çıktılar:** `01-snr-product-owner-packet.json` .. `06-snr-qa-security-auditor-packet.json` + `packets-manifest.json` (`raw_snapshot_bytes`, `packet_bytes`, `reduction_pct`).
- **Kalkanlar:** `V8 Zero-Drop` (`CRITICAL` bulgular tüm aktif şapkalara dahil edilir) ve `V11` (`BUNDLE_BUDGET_RISK` / `EAGER_SUBROUTER_BUNDLE` / `BROKEN_ROUTE` varken `SEO` paketi `not_applicable_hint: false` kalır).

## 6. OpenAPI Breaking-Change Diff (`fa_scan.py --openapi-base` — Dalga 3)

- **Komut:** `fa_scan.py --root <repo> --openapi-base <git-ref>` (ör. `HEAD`, `origin/main`). `--baseline` bulgu delta karşılaştırması içindir; `--openapi-base` şema evrimi içindir.
- **Kurallar (`OPENAPI_BREAKING_CHANGE`, `L2`, `CONFIRMED`):** Kaldırılan uç (`CRITICAL`), yeni `required` istek alanı (`HIGH`), kaldırılan yanıt alanı (`HIGH`), skaler tip değişimi (`HIGH`). Backend-only OpenAPI depolarında da çalışır; geçersiz ref `exit 2` ile reddedilir.
