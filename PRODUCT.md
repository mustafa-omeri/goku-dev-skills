# PRODUCT.md — skillSetWorks (`goku-dev-skills`) Kanonik Ürün Şartnamesi

> **Tür:** Meta-tooling, AI ajan kural, skill ve dağıtım deposu (`$0` harici bağımlılık, pure Python 3.11+ stdlib + Node.js CLI).
> **Canlı Versiyon:** `v1.68.4` · **Son Güncelleme:** `2026-12-23` · **Canlı Envanter:** `45` skill · `22` kural · `28` şablon · `56` bileşen teması · `26` slash komutu.
> **İlişkili Belgeler:** [`PROJECT_BRIEF.md`](PROJECT_BRIEF.md) · [`docs/USER_INTENT.md`](docs/USER_INTENT.md) · [`FEATURE_MAP.md`](FEATURE_MAP.md) · [`docs/FEATURES.md`](docs/FEATURES.md) · [`docs/KULLANICI_TEST_REHBERI.md`](docs/KULLANICI_TEST_REHBERI.md)

## 1. Ürün Amacı ve Kapsamı
`skillSetWorks`, tüm AI kodlama asistanları (Antigravity IDE/CLI, Claude Code, OpenCode, Cursor, Windsurf) için tek gerçek kaynak (`.agent/`) üzerinden kural, skill, tasarım sistemi ve deterministik kalite kapılarını yönetir ve hedef projelere SHA-256 paritesiyle dağıtır.

## 2. Çekirdek Gereksinimler (RTM)

| ID | Gereksinim | Doğrulama / Test Kanıtı | Durum |
|---|---|---|---|
| `GSW-FR-01` | Tek gerçek kaynak `.agent/` ağacı (`45` skill, `22` kural, `27` şablon) token bütçesi içinde kalır (`<= 30.500 B` sabit/tur). | `tests/test_token_budget.py`, `check_token_budget.py --enforce` | ✅ |
| `GSW-FR-02` | `run_all_gates.py --self-check` tüm kapsam içi ölçülebilir kapıları sıfır hatayla doğrular. | `tests/test_self_check_gates.py`, `tests/test_rule_gates.py` | ✅ |
| `GSW-FR-03` | `delivery.py` hedef projelere `## Proje Bazlı Ek Kurallar` ve korunan dosyaları ezmeden dağıtım yapar. | `tests/check_agents_parity.py`, `delivery.py --verify` | ✅ |
| `GSW-FR-04` | `scripts/generate_skills_catalog.py` tüm `45` skill ve `26` slash komutunu `.agent/skills-catalog.html` içinde güncel üretir. | `tests/test_skills_catalog.py` | ✅ |
| `GSW-FR-05` | `feature-architect` 6 Şapkalı Konsey, Knowledge Graph, `council_merger.py` ve `/grill-me` onay kapısı köprüsüyle çalışır. | `tests/test_feature_architect.py`, `tests/test_feature_architect_council.py` | ✅ |
| `GSW-FR-06` | `karpathy-guidelines` `/grill-me` stres testi protokolü (`transferred_grill_me.md`), `/council` ve `/caveman` ile 0 yeni skill maliyetinde çalışır. | `tests/test_routing_regression.py`, `test_skill_contracts` | ✅ |
| `GSW-FR-07` | `verify-sprint` ve `verify-prd` deterministik T0 denetimlerini (`sprint_auditor.py`, `verify_prd_auditor.py`) koşar. | `tests/test_verify_prd_auditor.py`, `tests/test_sprint_board.py` | ✅ |
| `GSW-FR-08` | `/verify-prd deep` (`/assure`) yakınsayan güvence döngüsü: madde ID'li L1–L7 mercek kaydı (`lens-registry.md`), içerik-hash önbellekli kapsama matrisi ve parmak izli defter (`assurance_ledger.py`), `USER_INTENT.template.md` dağıtımı (ezmeden), `knowledge-base.md` sınıf-bazlı ders tekilleştirmesi ve 6 koşullu nesnel yakınsama kapısı (`gate`). | `tests/test_assurance_ledger.py`, `verify_prd_auditor.py`, `sprint_auditor.py` | ✅ |

## 3. Bilinçli Kapsam Dışı (Non-Goals)
- Veritabanı şeması, REST/GraphQL sunucusu ve web uygulama arayüzü barındırmaz (meta-tooling deposu).
- `scout/**`, `temp/`, `scratch/` yerel araçları `.gitignore` altındadır ve hedef projelere dağıtılmaz.
- `.agent/plans/sb-consult-plan.json` hedef projelere dağıtılmaması için `.agent/` içinde tutulmaz; Second Brain MCP oturum anında canlı sorgulanır.
- Yerel `.agent/plans/acceptance-contract.json` `delivery.py` tarafından hedef projelere kopyalanmaz (`LOCAL_ONLY_REL_PATHS`).

## 4. Bilinen Teknik Borç / İzlenen Sıcak Noktalar
- `GSW-ARCH-008`: `bin/cli.js` (`2.115` satır), `diagram-design/scripts/verify-docs-sync.py` (`1.876` satır), `feature-architect/scripts/council_merger.py` (`1.699` satır), `ui-ux-pro-max/scripts/design_system.py` (`1.668` satır), `diagram-design/scripts/lint-render.py` (`1.662` satır), `feature-architect/scripts/fa_engine/analyzers/frontend.py` (`1.618` satır), `diagram-design/scripts/verify-mermaid-import.py` (`1.614` satır), `check_design_slop.py` (`976` satır), `archive_plan.py` (`930` satır), `run_all_gates.py` (`852` satır) ve `reconcile_scanner.py` (`828` satır) evrimsel sıcak noktalardır; sonraki refactoring diliminde modüler bölme değerlendirilecektir.
