---
name: verify-last
description: Son yapılan geliştirmeleri, çalışma ağacındaki değişiklikleri veya son commit'i cerrahi olarak denetleyen oturum doğrulama orkestratörü; derleme, tip, etkilenen katmanlar ve regresyon riskini doğrular. Tetikleyiciler: "/verify-last", "verify last", "[VERIFY-LAST]", "son geliştirmeleri denetle", "son işi doğrula", "verify recent changes", "audit last commit". Tetiklenmez: sprint hedefleri `verify-sprint`'e, tüm proje şartnamesi `verify-prd`'ye aittir. Tam sözlük: .agent/rules/skill-trigger-routing.md
---

# Verify Last (Mikro / Son Geliştirmeler & Çalışma Ağacı Denetim Orkestratörü)

Bu yetenek, anlık geliştirme oturumunda **en son yapılan değişiklikleri**, `git status` / uncommitted çalışma ağacını veya en son commit'i (`HEAD~1..HEAD`) cerrahi olarak denetler. Amaç; yapılan son rötüşün veya dilimin derleme, tip, katman bütünlüğü, canlı mimari (`PROJECT_BRIEF.md`) ve oturum devri (`HANDOFF.md`) kapılarından eksiksiz geçtiğini kanıtlamaktır.

---

## Ne Zaman Kullanılır?

- **Otomatik İçsel Refleks (`Proceed` Faz 5):** Bu skill'in çekirdek motoru (`run_all_gates.py --self-check`), her `Proceed` / özellik / bugfix kapanışında ajan *"bitti"* demeden önce zaten sessizce çalışır; bulgu varsa içeride (maks 2 tur) onarılır.
- **Manuel İkinci-Göz Denetimi:** Kullanıcı *"az önce yaptığımız işe bak"*, *"son geliştirmeleri denetle"*, *"/verify-last"* veya *"değişiklikleri doğrula"* dediğinde ya da commit'lenmiş `HEAD~1..HEAD` aralığı ayrıca denetlenmek istendiğinde.

---

## 4 Aşamalı Cerrahi Denetim ve Bulgu İşleme Protokolü

### 1. Birleşik Kapsam-Duyarlı Öz-Doğrulama Motoru (`run_all_gates.py --self-check`) & Demir Yasa
- `git status --short` ile değişen dosyaları kontrol et; gerekirse son commit aralığı için `git diff HEAD~1..HEAD | python .agent/skills/code-review/scripts/diff_triage.py --stats` koştur.
- **Tamamlanma Öncesi Demir Yasa (`Verification Iron Law`):** Son düzenleme sonrasında güncel komut çıktısı (`exit 0`) okunmadan *"çalışıyor / geçti / tamamlandı"* denemez; *"linter temiz"* beyanı derleme (`tsc`/`mvn`) kanıtı yerine geçmez, alt ajan beyanı `git status` ve test çıktısıyla bağımsız doğrulanır (Bkz: `.agent/skills/code-review/references/transferred_superpowers.md`).
- Projedeki tüm ölçülebilir kural, diff zemin (`diff_triage`), tip/derleme (`tsc`/`mvn`), belge senkronu ve etki-odaklı `smoke` kapılarını tek komutla çalıştır (`Proceed` Faz 5 ile aynı çekirdek — sıfır drift):
  ```bash
  python .agent/skills/musgoku/scripts/run_all_gates.py --self-check
  ```
- Kapsam ilkesine göre (`AGENTS.md` §3.3):
  * Yalnızca `.agent/` veya `*.md` değiştiyse: Ağır derleme (`tsc`/`mvn`) ve `smoke` adımları otomatik atlanır (`SKIPPED`).
  * `src/**`, `api/**`, `components/**`, `supabase/**` değiştiyse: `diff_triage`, `tsc`/`mvn` (Java projelerinde `mvn clean test-compile` + `check-unused.ps1`), belge senkronu ve etki-odaklı `smoke` zorunlu çalıştırılır.
  * `FAIL` dönen her kapı için üretilen `root_cause_category`, `target_skill` ve `remediation_hint` yönlendirmesiyle kök neden onarılır (maks 2 tur; 8+ kod dosyası değiştiyse bağımsız `code-review` / Doubt Isolation devreye alınır).

### 2. Cerrahi Katman ve İkili Eşleme (Dual Mapping) Analizi
- Yapılan son değişiklik hangi katmanlara dokundu?
  * **Veritabanı / Migration değiştiyse:** Hem `DB_MIGRATIONS.md` hem de `PROJECT_BRIEF.md` güncellendi mi? (`check_db_migrations.py` E4/E5 ve `check_project_brief.py` E4).
  * **Bağımlılık veya Edge Function / Altyapı değiştiyse:** `PROJECT_BRIEF.md` güncellendi mi? (`check_project_brief.py` E3/E6).
  * **API rotası / Controller değiştiyse:** `docs/APIs/` güncellendi mi? (`check_api_docs.py` E1/E3).
  * **Arayüz (UI/CSS) değiştiyse:** `DESIGN.md` sözleşmesi, WCAG kontrastı ve anti-slop kuralları korundu mu? (`check_design_contract.py`, `check_design_slop.py`, `check_theme_contrast.py`).
  * **Uygulama kodu değiştiyse:** `HANDOFF.md` ve gerekiyorsa `docs/KULLANICI_TEST_REHBERI.md` güncellendi mi? (`check_handoff.py` E3/W2).
  * **1-Hop Etki & Tazelik (`Freshness`):** Değişen dosya/sembolleri doğrudan tüketen 1-hop komşular (`git grep` / importlar) kırılma riskine karşı tarandı mı; `PROJECT_BRIEF.md` / `CAPABILITY_MAP.md` güncel `HEAD` ile uyumlu mu? (Bkz: [transferred_understand_anything.md](../project-summary/references/transferred_understand_anything.md)).

### 2.5. Etki-Odaklı API & Ekran Smoke Testi (`smoke-test`)
- Kod veya API rotası değiştiyse (`doc_only` değilse) etkilenen endpoint'ler ve tüketici UI ekranları üzerinde `smoke_runner.py` çalıştırılır:
  ```powershell
  python .agent/skills/smoke-test/scripts/smoke_runner.py --root . --scope last --mode auto --json
  ```
- Canlı sunucu açıksa HTTP probe + headless browser (`Playwright` veya `pending_mcp_browser_checks` için `chrome-devtools-mcp`) ile runtime hataları (`5xx`, `console.error`, `BROKEN_DATA_PIPELINE`) taranır.
- TestSprite kredisi tükenmiş/limitli ise `--testsprite-status exhausted` ile otomatik olarak Seçenek B yerel canlı E2E motoru zorunlu koşulur.

### 2.6. İki Eksenli Kod İnceleme (`code-review` — Standartlar + Şartname)
- Yalnız `.agent/` veya `*.md` değiştiyse (`doc_only`) atlanır (`SKIPPED`).
- Kod değiştiyse `run_all_gates.py --self-check` zaten deterministik ön-triajı (`diff_triage.py`) koşar; buna ek olarak [`code-review/SKILL.md`](../code-review/SKILL.md) iki eksenli incelemesi uygulanır:
  * **Standartlar:** Fowler kod kokusu (smell), sessiz zemin düşürme (`@ts-ignore`, `# noqa`, `eslint-disable`, skip/stub), 1-hop dokunulmamış çağrıcı kırılma riski.
  * **Şartname:** İstenen gereksinimle sapma, eksik kalan kenar durum veya scope creep.
  * `8+` kod dosyası değiştiyse veya yüksek riskli diff varsa iki paralel temiz-bağlamlı alt ajan (**Standartlar** + **Şartname**) zorunlu açılır; `< 8` kod dosyasında satır içi hızlı iki eksenli tarama yapılır.
  * `🔴 [blocking]` bulgu varsa Aşama 4 Auto-Heal / `diagnosing-bugs` döngüsüne aktarılır.

### 3. Hızlı Kullanıcı Test Adımı
- Kullanıcının tarayıcıda veya konsolda bu son değişikliği 1-2 adımda gözüyle nasıl doğrulayacağını net olarak sun.

### 4. Bulgu Yönetimi ve Auto-Heal Protokolü (Zorunlu İcra Adımı)
⛔ **Kırık Kapıyla Commit İsteme Yasağı:**
1. **Auto-heal (Otomatik Eşleme Senkronizasyonu):** Saf dokümantasyon senkron eksikliği tespit edildiğinde (DB değişti ama `DB_MIGRATIONS.md` / `PROJECT_BRIEF.md` güncellenmedi, API rotası değişti ama `docs/APIs/` yazılmadı, kod değişti ama `HANDOFF.md` güncellenmedi); ajan ara onay sormadan bu dosyaları otomatik senkronize eder (**Auto-heal**).
2. **Kod/Test/Smoke Kırıklığı (Otonom Fix Döngüsü):** `run_all_gates.py` derleme/tip/test hatası veya `smoke_runner.py` runtime/kontrat bulgusu (`API_SMOKE_500`, `UI_CONSOLE_ERROR`, `BROKEN_DATA_PIPELINE`) verirse commit onayına KESİNLİKLE gidilemez. Hata ara onay sormadan derhal `fix-bug` (`diagnosing-bugs`) / `tdd` cerrahi onarım akışına sokulur ve tekrar `smoke_runner.py` ile `0 bulgu (PASSED)` doğrulanır.
3. **KB Çıkış Kapısı:** Onarılan kalıcı bulgular `knowledge-base.md` dosyasına `Meta: type=finding-fix · source=audit · scope=project · lock=<test|gate>` ve `Kaynak: /verify-last` ile append edilir (yalnız belge eşlemesi ise `[KB-NO-CHANGE: gerekçe]`).

---

## Standart Çıktı Raporu

```markdown
### ⚡ VERIFY-LAST: SON GELİŞTİRMELER DOĞRULAMA RAPORU

- **Değişen Dosyalar:** [X dosya modified, Y untracked]
- **Birleşik Kalite Kapıları (`run_all_gates.py`):**
  * Kural & Mimari Kapıları: ✅ [X geçti · Y kapsam dışı · 0 başarısız]
  * Derleme (`build`): ✅ [Süre / Sonuç veya Kapsam Dışı]
  * Tip Kontrolü (`typecheck`): ✅ [0 hata veya Kapsam Dışı]
  * İlgili Testler: ✅ [X passed / 0 failed]
- **Dokunulan Katmanlar & Senkron:** [DB ↔ DB_MIGRATIONS.md + PROJECT_BRIEF.md, API ↔ docs/APIs, UI ↔ DESIGN.md, Handoff ↔ HANDOFF.md]
- **Kod İnceleme (`code-review`):** [Standartlar: ✅/❌ · Şartname: ✅/❌ · diff_triage + paralel alt ajan / kapsam dışı]
- **Otomatik Senkronizasyon (Auto-heal):** [Güncellenen belge eşleşmeleri veya "Tamamı güncel"]
- **Gözle Doğrulama:**
  👉 `[URL veya Komut]` ➔ `[Beklenen Sonuç]`

#### Sonraki Adım:
- [Kapılar Yeşilse] ➔ Commit onayı iste (`git-release-workflow`).
- [Kapılar Kırmızıysa] ➔ Kırmızı kapıyı düzeltmek için `diagnosing-bugs`'a devret.
```

## Bağımsız Hibrit Denetim Protokolü
- T0 (0-LLM deterministik + SecondBrain) → T1 (opt-in `DENETCI_AI_API_KEY`) → T2 (temiz alt ajan fallback), kanıt paketi şeması ve `[KANITSIZ]` reddi: [../../references/independent-verifier.md](../../references/independent-verifier.md).
