# FEATURE_MAP — Proje Yüzey & Kullanım Haritası (`skillSetWorks`)

> **Amaç:** `skillSetWorks` meta-tooling deposunun tüm CLI, dağıtım ve doğrulama kapısı yüzeylerini tek haritada tutar.
> **Tüketiciler:** `check_feature_map.py`, `verify-sprint`, `verify-prd`, `test-spec-generator`.
> **Son Güncelleme:** 2026-12-22

## Proje Tipi & Çalışma Ortamı
- **Tip:** `CLI` (meta-tooling, kural, skill ve dağıtım deposu)
- **Çalışma Zamanı:** Python 3.11+ (pure stdlib) · Node.js 18+
- **Hedef Testler:** `python tests/run_all.py`

## 1. UI Yüzeyleri (Frontend / Full-Stack)
- Kapsam dışı (meta-tooling deposu; web arayüzü barındırmaz).

## 2. API Uç Noktaları (Backend / Full-Stack)
- Kapsam dışı (REST/GraphQL sunucusu barındırmaz).

## 3. CLI / Otomasyon Komutları (CLI / Tooling / Library)
| ID | Komut | Girdi / Ön Koşul | Beklenen Çıktı & Exit Kodu |
|---|---|---|---|
| FM-CLI-01 | `python tests/run_all.py` | Python 3.11+ | Tüm regresyon test paketleri geçer (`exit 0`) |
| FM-CLI-02 | `python .agent/skills/musgoku/scripts/run_all_gates.py --self-check` | Repo kökü | Kapsam içi tüm kapılar `[PASS]` (`exit 0`) |
| FM-CLI-03 | `python .agent/skills/musgoku/scripts/check_token_budget.py --enforce` | `.agent/` | Bütçe limitleri ve C8 beyaz liste `[OK]` (`exit 0`) |
| FM-CLI-04 | `python .agent/skills/musgoku/scripts/check_excuse_comments.py` | Git diff | Bahane yorumu yok `[OK]` (`exit 0`) |
| FM-CLI-05 | `python .agent/skills/musgoku/scripts/check_feature_map.py` | `FEATURE_MAP.md` | Harita geçerli `[OK]` (`exit 0`) |
| FM-CLI-06 | `python .agent/skills/musgoku/scripts/rules_gates.py --strict` | `.agent/rules/` | Kural sınıf ve kapı tablosu senkron `[OK]` (`exit 0`) |
| FM-CLI-07 | `python delivery.py --list` | `delivery.md` | Hedef projeler ve enable/disable durumu listelenir (`exit 0`) |
| FM-CLI-08 | `python delivery.py --verify` | `delivery.md` + hedef repolar | Her hedef için ilerleme/süre + SHA-256 doğrulama (`exit 0/1`) |
| FM-CLI-09 | `python delivery.py --dry-run` | `delivery.md` | Değişiklik yapmadan dağıtım önizlemesi (`exit 0`) |
| FM-CLI-10 | `python scripts/generate_skills_catalog.py` | `.agent/skills/` | `.agent/skills-catalog.html` güncellenir (`exit 0`) |
| FM-CLI-11 | `python scripts/sync_agy_global.py` | `.agent/` | Global Antigravity plugin senkronu (`exit 0`) |
| FM-CLI-12 | `node bin/cli.js --help` | Node.js 18+ | `init`, `update`, `add`, `sync-agy` yardımı (`exit 0`) |
| FM-CLI-13 | `python .agent/skills/verify-prd/scripts/assurance_ledger.py gate --root .` | `docs/assurance/ledger.json` | 6 koşullu yakınsama kapısı (`exit 0/1`) |
