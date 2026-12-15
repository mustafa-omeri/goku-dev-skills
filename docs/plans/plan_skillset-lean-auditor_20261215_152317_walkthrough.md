# Walkthrough — Skillset Yalınlaştırma (Token Diyeti) & Hibrit Bağımsız Denetçi (`GSW-FEAT-032` / `S2-33`)

> **Arşivli Plan:** [plan_skillset-lean-auditor_20261215_152317.md](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/docs/plans/plan_skillset-lean-auditor_20261215_152317.md)
> **Kardeş Görev:** `SB-FEAT-040` → `SecondBrainVaultMCP/HANDOFF.md` (Hermes Literatür İzci Botu kurulumu, farklı dizin sahipliği korundu)

## 1. Before / After Token & Context Ölçümü (`check_token_budget.py`)

| Metrik | Baseline (`token-baseline.json`) | Güncel | Değişim |
|---|---:|---:|---:|
| **Her-tur sabit bağlam (`AGENTS.md` + descriptions)** | 40.562 B (~11.267 tok) | **29.998 B (~8.333 tok)** | **−10.564 B (−26.0%)** |
| `.agent/AGENTS.md` | 17.063 B | **10.486 B** | **−6.577 B (−38.5%)** |
| Skill açıklamaları toplamı | 23.499 B | **19.523 B** | **−3.976 B (−16.9%)** |
| `.agent/rules/*.md` toplamı | 245.592 B | **140.656 B** | **−104.936 B (−42.7%)** |
| En büyük tekil kural dosyası | 46.363 B (`skill-trigger-routing.md`) | **11.819 B** | **−34.544 B (−74.5%)** |
| Skill sayısı | 53 | **45** (−9 wrapper + `denetci`) | **−8 (−15.1%)** |
| Büyük vurgu ifadesi (C8 beyaz liste korumalı) | 265 | **81** | **−184 (−69.4%)** |

## 2. Yapılan Değişiklikler

### Token Diyeti & Wrapper Konsolidasyonu (K1)
- 9 ince wrapper skill (`fix-bug`, `check-security`, `commitx`, `council`, `prelaunch`, `prelaunch-update`, `seo-apply`, `gs-update`, `test-spec-run`) özgün içerikleri hedef skill `references/` altına taşınarak konsolide edildi; `/verify-prd` ve `/ui-polish` slash çakışmaları giderildi.
- `trigger-rule-action.md` kapsam-duyarlı tek-kural yönlendiriciye dönüştürüldü; en büyük 5 kuralda progressive disclosure (`references/rules/*-details.md`) ve tüm 22 kuralda `son_gozden_gecirme: 2026-12-15` metadata'sı eklendi.
- `bin/cli.js` (`SKILLS_MANIFEST` & profiller), `scripts/generate_skills_catalog.py` ve `.agent/skills-catalog.html` (`45 skill, 25 slash komutu`) güncellendi.

### 3-Kademeli Hibrit Bağımsız Denetçi & Mekanik Kilitler (K2, K3)
- **[independent-verifier.md](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/references/independent-verifier.md):** `T0` (0-LLM deterministik + SecondBrain MCP) → `T1` (opt-in `DENETCI_AI_API_KEY`) → `T2` (temiz alt ajan fallback), kanıt paketi şeması ve `[KANITSIZ]` reddi. 6 doğrulama/inceleme skill'i (`verify-last`, `verify-sprint`, `verify-prd`, `smoke-test`, `review-prd`, `code-review`) bu protokole bağlandı.
- **[check_excuse_comments.py](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/skills/musgoku/scripts/check_excuse_comments.py):** Unstaged + staged git diff yeni satırlarında bahane yorumu ve gerekçesiz susturmaları (`@ts-ignore`, `eslint-disable`, `@SuppressWarnings`, `# type: ignore`, `# noqa`) reddeder; `// shortcut: <tavan>, <tetikleyici>` istisnasına izin verir; `run_all_gates.py` içine bağlandı.
- **[external_audit.py](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/skills/denetci/scripts/external_audit.py) & [.env.example](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.env.example):** Pure Python 3.11+ stdlib (`$0` Charter uyumlu), secret/JWT/Bearer/email redaction, ≤12 KB limit, anahtar yoksa/hata olursa deterministik `FALLBACK_T2`.
- **[denetci/SKILL.md](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/skills/denetci/SKILL.md) & [kaynaklar.md](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/skills/denetci/references/kaynaklar.md):** Danış / Denetle / Tara modları; Lauren Tan orijinal konuşma URL'i (`dogrulandi`) + ikincil notlar (`dogrulama: bekliyor`).

### Tip-Uyarlamalı `FEATURE_MAP` & Hermes Literatür Hattı (K4, K5)
- **[FEATURE_MAP.template.md](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/templates/FEATURE_MAP.template.md) & [check_feature_map.py](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/skills/musgoku/scripts/check_feature_map.py):** UI, Backend API ve CLI yüzey şablonu + ayrıştırıcı/drift kapısı; `test_spec_scanner.py` (`parse_feature_map_file`) entegrasyonu.
- **[HERMES_LITERATURE_SOUL.template.md](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/templates/HERMES_LITERATURE_SOUL.template.md):** `url_sha256` idempotency + katı `raw/literatur/` yazma sınırı (`decisions/` yazma yasağı). Kardeş takip kartı `SB-FEAT-040` olarak `SecondBrainVaultMCP/HANDOFF.md`'ye işlendi.

## 3. Doğrulama & Bağımsız Denetim Kanıtları
- `run_all_gates.py --self-check` → **12 PASS · 12 SKIP · 0 FAIL** (24 kapı).
- `check_token_budget.py --compare docs/reports/token-baseline.json --enforce` → **`[OK]`** (tüm eşikler ve C8 beyaz liste koruması yeşil).
- `rules_gates.py --strict` → **`[OK]`** (22 kural, 12 ölçülebilir).
- `ui-ux-pro-max` sözleşme ve birim testleri → **231 run, 0 fail** (26 skipped).
- 5 yeni test paketi (`test_routing_regression`, `test_token_budget`, `test_excuse_comments`, `test_independent_verifier`, `test_feature_map`) → **19/19 PASS**.
- **Bağımsız T2 Alt Ajan Denetimi (`Independent Auditor`, `flash`):** Üretici özeti olmadan 10 ham dosya denetlendi → **PASS (0 kritik bulgu)**; yakalanan 2 sertleştirme (`check_excuse_comments.py` staged diff + `external_audit.py` özel anahtar maskelemesi) aynı oturumda kapatıldı ve [denetci-kayit.md](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/denetci-kayit.md) oluşturuldu.
- `delivery.py --dry-run` → 5 aktif hedef projede proje kuralları korunarak `53 → 45` skill dağıtımına hazır (gerçek dağıtım kullanıcı onayı bekler).
