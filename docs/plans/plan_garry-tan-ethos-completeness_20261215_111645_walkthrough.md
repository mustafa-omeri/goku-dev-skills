# Walkthrough — Garry Tan ETHOS ("Boil the Ocean") Cerrahi Entegrasyonu (`GSW-FEAT-031` / `S2-32`)

> **Tarih:** `2026-12-15` · **Plan:** `docs/plans/plan_garry-tan-ethos-completeness_20261215_111645.md`  
> **Konsey Kararı:** **Option C — Anayasa Hot-Zone + İcra Akışı Çift Kilit** (`council_ranker.py`: `#1`, ortalama `1.00`, `3/3` kör hakem oybirliği)

---

## 1. Yapılan Cerrahi Değişiklikler

| Katman | Dosya | Değişiklik Özeti |
|---|---|---|
| **L1 Hot-Zone** | [AGENTS.md](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/AGENTS.md#L69) | §2.5 içine onaylı kapsam/faz içi **Tembel Erteleme & Workaround Yasağı** eklendi (`16.789 B < 24.000 B`; `Plan-Before-Code`, fazlı PRD kilidi, `Surgical Changes` ve `// shortcut:` korundu). |
| **L2 İcra Akışı** | [development-workflow.md](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/rules/development-workflow.md#L192) | `Adım 3 — Geliştir` altına (yapısal olarak `Adım 2.1 Plan-Before-Code` sonrası) **Madde 11 (`Post-Approval Completeness`)** eklendi. |
| **L3 Skill & Kaynak** | [SKILL.md](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/skills/karpathy-guidelines/SKILL.md#L90-L92) & [transferred_gstack.md](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/skills/code-review/references/transferred_gstack.md#L32-L38) | `karpathy-guidelines` §4 ile §2 `// shortcut:` kontratı köprülendi; `transferred_gstack.md` §5 ile Scout #46 kaynak izlenebilirliği eklendi. |
| **L4 İlk Kurulum, Güncelleme & Global Dağıtım** | [bin/cli.js](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/bin/cli.js#L1257) & [sync_agy_global.py](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/scripts/sync_agy_global.py#L84) | `init`, `update` (`.agent/AGENTS.md` + kök `AGENTS.md`, `## Proje Bazlı Ek Kurallar` korumalı), `sync-opencode` (`buildOpenCodeAgentsMd`) ve Antigravity global eklentisi (`build_compact_global_agents_md` `6.205 B`) senkronize edildi. Ayrıca `sync_agy_global.py` içinde Windows Defender `WinError 5` yarış durumu 5 adımlı retry + fallback ile kalıcı çözüldü. |
| **L5 Katalog, Test & Süreç Kapanışı** | [test_ethos_completeness.py](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/tests/test_ethos_completeness.py), [run_all.py](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/tests/run_all.py), [S2-32.feature](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/docs/specs/S2-32.feature), [skills-catalog.html](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/skills-catalog.html) | TDD Kırmızı (`5/5 FAIL`) → Yeşil (`5/5 PASS`) sözleşme & canlı `node bin/cli.js init` + `update` testi eklendi; katalog yeniden derlendi; `HANDOFF.md`, `KANBAN.md`, `SPRINT_PLAN.md`, `knowledge-base.md` ve `docs/KULLANICI_TEST_REHBERI.md` güncellendi. |

---

## 2. Doğrulama & Dağıtım Kanıtları

- **TDD Sözleşme & CLI İlk Kurulum/Güncelleme Testi:** `python tests/test_ethos_completeness.py -v` → **5/5 OK** (`init` + `update` + özel proje kuralı koruması + bütçe + yerleşim).
- **Tam Regresyon Paketi:** `python tests/run_all.py` → **46/46 PASS** (`0` başarısız).
- **Alt-Skill Sözleşme & Birim Testleri:** `python -m unittest discover -s .agent/skills/ui-ux-pro-max/scripts/tests -p "test_*.py"` → **231 test OK**.
- **Birleşik Öz-Doğrulama Kapısı:** `python .agent/skills/musgoku/scripts/run_all_gates.py --self-check` → **11 geçti · 11 kapsam dışı · 0 başarısız (`[OK]`)** (`38/38` Kanban kartı `0` hata, `0` uyarı).
- **Hedef Proje Dağıtımı & Parite:** `python delivery.py` + `python delivery.py --verify` → **5/5 tam · 0 sorunlu** (`ocia`, `ocai`, `FEProjectv1`, `remempin`, `kalansure` — `1276` dosya byte-byte eşit; proje-özel bloklar korundu).
- **Global Antigravity Eklentisi:** `python scripts/sync_agy_global.py` → **`[SYNCED] v1.60.0` (`rules/AGENTS.md=6205B < 24000B`)**.
