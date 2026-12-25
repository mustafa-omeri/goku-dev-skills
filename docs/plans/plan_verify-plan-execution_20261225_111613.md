# Plan-to-Code Doğrulayıcı (`verify_plan_execution.py` / `/verify-plan`) Uygulama Planı

> **Hedef Dal / Sürüm:** `main / v1.71.0` · **Tarih:** `2026-12-25`  
> **Standart:** `FAA AC 121-24C Dokümantasyon Standardı + /caveman`  
> **Görevlendirilen Skill'ler:** `musgoku`, `tdd`, `verify-sprint` (`/verify-plan` alias), `verify-prd`  
> **Kullanılan MCP'ler:** `second-brain-vault` (`consult_plan`) — `context7` ve `sequential-thinking` kullanılmadı  
> **İlgili KANBAN Kartı:** `S2-38` (yeni kart — onay sonrası açılır)  
> **Desteklenen Ortamlar:** `Antigravity IDE`, `Antigravity CLI (agy)`, `Claude Code (claude)`, `OpenCode (opencode)`, `Genel Terminal / CLI`

---

## 1. [Goal Description] (Amaç & Kapsam)
Mevcut yapıda `check_handoff.py` (`W3`) yalnız ID varlığını, `plan_conflict_guard.py` mühürleme öncesi çakışmayı, `verify-sprint`/`verify-prd` ise sprint/PRD bütünlüğünü tarar. **Tek bir `docs/plans/<dosya>.md` dosyasını argüman alıp (`--plan <yol>`)**:
1. Plandaki her görev ID'si ve madde `HANDOFF.md` ve `KANBAN.md`'ye doğru aktarılmış mı? (`TASK_MISSING_IN_HANDOFF`, `TASK_MISSING_IN_KANBAN`, `STATUS_DRIFT`)
2. Planda vaat edilen dosya (`[NEW]`/`[MODIFY]`/`[DELETE]`), endpoint, migration ve testler gerçekten kodda mevcut mu? (`FILE_MISSING`, `ENDPOINT_MISSING`, `MIGRATION_MISSING`, `TEST_MISSING`)
3. Her madde **`BİTTİ` / `YARIM` / `EKSİK`** (kanıt dosya:satır ile) olarak tek tabloda raporlanıyor mu? (+ `--strict`, `--json`, `--write-report`)

Yeni ince wrapper skill açılmaz (token bütçesi ve `skill_count == 45` korunur); **`/verify-plan` alias'ı** mevcut `verify-sprint` skill'ine eklenir ve bağımsız saf Python stdlib motoru `.agent/skills/musgoku/scripts/verify_plan_execution.py` altında yaşar.

### Kullanıcı Değer Önerisi & Kabul Kriterleri (Gherkin Senaryosu)
```gherkin
Feature: Tekil plan dokümanı için görev aktarımı ve geliştirme doğrulaması (--plan)
  Scenario: Eksiksiz tamamlanmış bir plan doğrulandığında tüm maddeler BİTTİ döner
    Given docs/plans/plan_sample.md içinde GSW-TASK-001, [NEW] src/a.py, POST /api/v1/items ve tests/test_a.py tanımlıdır
    And HANDOFF.md §1/§3 ve KANBAN.md içinde GSW-TASK-001 mevcuttur ve tüm dosyalar/endpoint/testler repoda bulunur
    When kullanıcı "python .agent/skills/musgoku/scripts/verify_plan_execution.py --plan docs/plans/plan_sample.md --strict" çalıştırır
    Then araç exit 0 döner ve raporda her madde için kanıtlı "BİTTİ" satırı basılır

  Scenario: Plandan HANDOFF/KANBAN'a aktarılmamış görev veya eksik dosya varsa yakalanır
    Given docs/plans/plan_gap.md içinde PRJ-FEAT-002 ve [NEW] src/missing.py ile tests/test_missing.py tanımlıdır
    And PRJ-FEAT-002 HANDOFF.md içinde yoktur ve src/missing.py diskte yoktur
    When kullanıcı "python .agent/skills/musgoku/scripts/verify_plan_execution.py --plan docs/plans/plan_gap.md --strict --json" çalıştırır
    Then araç exit 1 döner, JSON çıktısında TASK_MISSING_IN_HANDOFF, FILE_MISSING ve TEST_MISSING bulguları ve "EKSİK"/"YARIM" özeti yer alır

  Scenario: [DELETE] hedefli dosya diskten silinmişse BİTTİ, hâlâ duruyorsa EKSİK sayılır
    Given docs/plans/plan_del.md içinde "[DELETE] old/legacy.py" tanımlıdır
    When old/legacy.py diskte hâlâ mevcutken doğrulayıcı çalışır
    Then araç ilgili maddeyi "EKSİK" (DELETE_STILL_EXISTS) olarak raporlar
```

### 🚨 1.1 Açık Onay Gerektiren Tek Yönlü Kapılar & Düşük Güvenli Varsayımlar
- **Tek yönlü kapı yok (`reversible-only`):** `skillSetWorks` salt Python stdlib meta-tooling deposudur; DB/storage/media katmanı bu işte kapsam dışıdır (`consult_plan` çıktısındaki `data-persistence` / `file-media` playbook'ları prompt içindeki "migration/dosya" kelimesinden otomatik eşleşti, uygulanmaz).
- **Skill / Kural sayısı korunumu (`[Varsayım]`):** Yeni skill eklenmez (`45` sabit); `/verify-plan` alias'ı `verify-sprint` içine eklenir (`test_token_budget.py` ve `test_rule_gates.py` yeşil kalır).

### 🧭 1.2 Mimari Karar Özeti (`[SB-Karar]` · `[SB-Çatışma]` · `[Varsayım]`)
| Alan / Soru | Alınan Karar | Kaynak Etiketi & Kanıt | Geri Dönüş Maliyeti |
|---|---|---|---|
| Bağımlılık & Maliyet | Saf Python 3.11+ stdlib (`$0` Tier 0), mevcut `check_handoff` / `plan_conflict_guard` regex yardımcıları yeniden kullanılır | `[SB-Karar]` (Charter: `$0`, pure stdlib) | `easy` |
| Dağıtım & Skill Bütçesi | Yeni wrapper skill yok; mevcut `verify-sprint` altına `/verify-plan` alias'ı + `musgoku/scripts/verify_plan_execution.py` | `[SB-Karar]` (`PLN-221c0fe0`, `PLN-2440e7b5`) | `easy` |
| Varsayılan Mod | Salt-okuma (yan etkisiz); isteğe bağlı `--write-report <yol>` ve `--json` | `[Varsayım]` (güvenli denetim ilkesi) | `easy` |
| DB / Storage / API | Kapsam dışı — salt CLI aracı | Charter (`meta-tooling repo`) | `easy` |

### ⏸️ 1.3 Kapsam Dışı Bırakılanlar, Bilinçli Teknik Borç & Ölçek Tetikleyicileri (`Seam` + `Trigger`)
| Ertelenen Özellik / Bilinçli Borç | Koruyucu Mimari Dikiş (`Seam`) | Yükseltme Eşiği (`Upgrade Trigger`) |
|---|---|---|
| Doğal dil / serbest paragraf plan maddelerini LLM ile anlamsal eşleme | `extract_plan_items()` arayüzü | Yapısız planlarda kaçırma > %20 bildirilirse |
| Eksik görevleri otomatik `HANDOFF.md`/`KANBAN.md`'ye işleme (`--seal-missing`) | `check_plan_handoff_parity()` raporu (mevcut `archive_plan.py --seal-handoff` kullanılır) | Kullanıcı tek komutta auto-heal isterse |

### 🎯 1.4 E2E Stratejik Değerlendirme
#### 1.4.1 Bundan Sonra Kullanım Kararı (Target Operating Model / Next-State)
- **As-Is -> To-Be:** Kullanıcı plan doğrulamak için `check_handoff`, `plan_conflict_guard` ve `verify-sprint`'i ayrı ayrı koşuyordu. Artık tek komutla: `python .agent/skills/musgoku/scripts/verify_plan_execution.py --plan docs/plans/<plan>.md` (veya `/verify-plan <plan>`) çağıracak ve `BİTTİ / YARIM / EKSİK` kanıt tablosunu alacak.
- **Eski Akış / Kaldırma:** Mevcut `check_handoff.py` (`W3`) ve `plan_conflict_guard.py` kaldırılmaz; `verify_plan_execution.py` bunların yardımcı fonksiyonlarını yeniden kullanır.

#### 1.4.2 Proaktif Best-Practice Eksik Tespiti (Gap Discovery)
| Tespit Edilen Eksik / Kör Nokta | Karar | Gerekçe / Bağlantı |
|---|---|---|
| `[DELETE]` hedeflerinin ters mantıkla (`not exists`) doğrulanması | `Plana Dahil (Must-Have)` | Silinmesi planlanan dosya hâlâ duruyorsa sahte bitti oluşur |
| `PLAN.md` içinde `<doldur>` / placeholder yolların yanlış pozitif üretmesi | `Plana Dahil (Must-Have)` | `<doldur`, `yol/yeni_dosya` gibi şablon satırları elenir |
| `test_skills_catalog.py` freshness ve `generate_skills_catalog.py` senkronu | `Plana Dahil (Must-Have)` | `/verify-plan` alias'ı kataloğa ve tetikleyici sözlüğüne yansımalı |
| Otomatik `HANDOFF.md` yazımı (`--seal-missing`) | `Ertelendi (Seam+Trigger)` | Salt-okuma varsayılan korunur; mühürleme `archive_plan.py`'nin işi |

#### 1.4.3 Proje Vizyonu & Tema Uyumu (`PRODUCT.md` + `DESIGN.md`)
- **Vizyon Uyumu:** `skillSetWorks`'ün sahte bitti avcılığı ve ölçülebilir doğrulama kapısı vizyonunu doğrudan tamamlar.
- **Tema & Tasarım Dili Bütünlüğü:** UI Kapsam Dışı (saf CLI + Markdown/JSON çıktı).

#### 1.4.4 Maliyet & Bütçe Değerlendirmesi (FinOps / Cost Impact)
| Maliyet Boyutu | Mevcut / Planlanan Etki | Bütçe / Charter Uyumu | Maliyet Eşiği (`Cost Trigger`) |
|---|---|---|---|
| **Altyapı / Cloud / Harici API** | `$0` (saf Python stdlib, sıfır LLM/API çağrısı) | Charter `$0` tam uyumlu | N/A |
| **Operasyon & Bakım Yükü** | Düşük (1 script + 1 test + alias kaydı) | `skill_count == 45`, token bütçesi korunur | 10+ projede özel framework parser ihtiyacı |

---

## 2. 🏛️ Council Deliberation & Alternatif Yaklaşımlar
| Seçenek | Yaklaşım | Avantajlar (+) | Riskler / Dezavantajlar (-) | Borda Puanı |
|---|---|---|---|:---:|
| **Option A (Yalın / Karpathy — Seçilen)** | `musgoku/scripts/verify_plan_execution.py` + `verify-sprint` altında `/verify-plan` alias'ı (mevcut yardımcıları yeniden kullanır) | Token bütçesi 0 artış; `skill_count == 45` sabit; `delivery.py` ile tüm projelere taşınır; salt-okuma deterministik | Yapısız düz metin planlarda yalnız `[NEW]/[MODIFY]/[DELETE]`, ID, endpoint, migration ve test desenlerini okur | **2.8** |
| **Option B (Yeni Müstakil Skill)** | `.agent/skills/verify-plan/` açıp ayrı `SKILL.md` ve manifest kaydı eklemek | Bağımsız katalog kartı | `check_token_budget.py` `max_skill_count: 46` sınırını zorlar, ince wrapper şişmesi (`PLN-2440e7b5` emsaline aykırı) | **1.6** |

- **Seçilen Yol & Gerekçe:** **Option A** — emsal kararlarla (`PLN-221c0fe0`, `PLN-2440e7b5`) %100 uyumlu, sıfır token şişmesi.

---

## 3. User Review Required (Kullanıcı İncelemesi & Kritik Kararlar)
> [!IMPORTANT]
> **2-Modlu Onay Seçenekleri:**
> - **Seçenek A — Mühürle & Sıraya Al (`/seal-plan`):** Planı `docs/plans/` altına arşivler ve `HANDOFF.md` §3 panosuna `⬜ Bekliyor` olarak ekler; kod yazmaz.
> - **Seçenek B — Onayla & Hemen Başla (`Proceed`):** Faz 0 mühürlemesini yapıp Faz 1 (TDD Kırmızı Test) → Faz 4 doğrulama adımlarını kesintisiz icra eder.

## 4. Open Questions (Açık Sorular)
Açık soru bulunmamaktadır. (Varsayılan: salt-okuma `--plan <yol>`, isteğe bağlı `--strict`, `--json`, `--write-report <yol>`.)

---

## 5. 📋 Sprint, HANDOFF & KANBAN Durumu (Deterministik Görev Kimlikleri)
| Görev ID (`[DOM]-[TIP]-[NO]`) | Mevcut Durum | Hedef Durum (Proceed Sonrası) | Kapsam / KANBAN Kartı |
|---|---|---|---|
| `GSW-PLAN-008` | `Bekliyor` | `Yapılıyor` (`HANDOFF.md` §3 + `KANBAN.md`) | `S2-38` — `verify_plan_execution.py` çekirdek motor + birim test |
| `GSW-PLAN-009` | `Bekliyor` | `Yapılıyor` (`HANDOFF.md` §3 + `KANBAN.md`) | `S2-38` — `/verify-plan` alias entegrasyonu (`verify-sprint`, `skill-trigger-routing.md`, katalog) |

### 5.1 🔗 Kardeş Uygulama (Cross-Repo) Etkisi & Yürütme Sahipliği
Tek Repo / Kardeş Uygulama Etkisi Yok (`delivery.py` ile standart `.agent/` dağıtımı ayrı onaylanır).

### 5.2 🛡️ Ön-Mühürleme Çakışma, Tekrar ve Sıralı Plan Ezme Matrisi
| Hedef / Yüzey | Sınıflandırma | İlgili Canlı Dosya / Bekleyen Plan | Alınacak Önlem |
|---|---|---|---|
| `.agent/skills/musgoku/scripts/verify_plan_execution.py` | `NEW_CLEAN` | Yok | `[NEW]` — mevcut `check_handoff.PLAN_TASK_ID_RE` ve `plan_conflict_guard` yeniden kullanılır |
| `.agent/skills/verify-sprint/SKILL.md` | `MODIFY_CLEAN` | `SKILL.md` | Yalnız `/verify-plan` alias ve 1 CLI örnek satırı eklenir |

### 5.3 🔒 PRD Faz / Kapı Kilidi & Özellik Bayrağı Sözleşmesi
Tek Faz / Bayrak Kısıtı Yok.

---

## 6. 🏗️ 5 Katmanlı Dikey Dilim Mimarisi
| Katman | Yapılacak İşlem / Değişiklik | İlgili Dosya / Şema |
|---|---|---|
| **1. DB / Şema / Migration** | Kapsam dışı (meta-tooling CLI) | — |
| **2. Backend / View / RPC** | Plan ayrıştırıcı (`extract_plan_items`) + görev/dosya/endpoint/migration/test doğrulayıcı | `.agent/skills/musgoku/scripts/verify_plan_execution.py` |
| **3. İstemci API Entegrasyonu** | CLI bayrakları (`--plan`, `--root`, `--strict`, `--json`, `--write-report`) | `.agent/skills/musgoku/scripts/verify_plan_execution.py` |
| **4. Arayüz / UX & Eylemler** | Markdown kanıt tablosu (`BİTTİ / YARIM / EKSİK`) + `/verify-plan` alias | `.agent/skills/verify-sprint/SKILL.md`, `skill-trigger-routing.md`, `skills-catalog.html` |
| **5. Döngü Kapanışı** | `tests/test_verify_plan_execution.py` + `tests/run_all.py` entegrasyonu | `tests/test_verify_plan_execution.py`, `tests/run_all.py` |

---

## 7. 🎨 Tema ve Bileşen İskeleti Sözleşmesi
Salt Backend / CLI — UI Kapsam Dışı.

### 7.1 🖼️ UI/UX Ön-Tasarım Önizlemesi
Tier 0: Salt CLI / UI Kapsam Dışı.

---

## 8. 🧪 TDD Kırmızı-Yeşil Dikiş Noktaları (Seams) ve Sıralı İcra Fazları (FAA AC 121-24C)

### 📌 Faz 0: Onay Sonrası Mühürleme
1. **[Adım 1 - Planı Arşivle]:** `python .agent/skills/musgoku/scripts/archive_plan.py --plan "<ARTIFACT_DIR>/plan_verify_plan_execution.md" --slug verify-plan-execution --seal-handoff` -> **Beklenen Çıktı:** `[ARCHIVED] docs/plans/plan_verify-plan-execution_<TIMESTAMP>.md` ve `HANDOFF.md` §3 güncellenir.
2. **[Adım 2 - `HANDOFF.md` Doğrula]:** `python .agent/skills/musgoku/scripts/check_handoff.py` -> **Beklenen Çıktı:** `0 hata, 0 uyarı`.

### 🔴 Faz 1: Dikiş Noktası & Kırmızı Test (Red Loop)
1. **[Adım 1 - Kırmızı Test Paketi Yaz & Koştur]:** `tests/test_verify_plan_execution.py` içinde (a) tam tamamlanmış plan (`BİTTİ`, exit `0`), (b) `HANDOFF.md`/`KANBAN.md` eksik görev ID'si (`TASK_MISSING_IN_HANDOFF`, `TASK_MISSING_IN_KANBAN`), (c) eksik `[NEW]`/`[MODIFY]` dosya & test (`FILE_MISSING`, `TEST_MISSING`), (d) hâlâ duran `[DELETE]` dosya (`DELETE_STILL_EXISTS`), (e) endpoint/migration eşleşmesi ve (f) `<doldur>` placeholder filtresi testlerini yaz ve `python -m unittest tests/test_verify_plan_execution.py -v` çalıştır -> **Beklenen Çıktı:** `ModuleNotFoundError: verify_plan_execution` ile **KIRMIZI (FAIL)**.

### 🟢 Faz 2: Minimal Geçiş Kodu (Green Loop)
1. **[Adım 1 - `verify_plan_execution.py` Oluştur]:** Saf Python stdlib ile `extract_plan_items()`, `check_task_transfer()`, `check_code_evidence()`, `build_report()` ve CLI (`--plan`, `--root`, `--strict`, `--json`, `--write-report`) yaz ve `python -m unittest tests/test_verify_plan_execution.py -v` çalıştır -> **Beklenen Çıktı:** Tüm testler **YEŞİL (PASS)**.

### 🧩 Faz 3: `/verify-plan` Alias & Katalog Entegrasyonu
1. **[Adım 1 - Sözlük & Skill Alias]:** `verify-sprint/SKILL.md`, `.agent/rules/skill-trigger-routing.md` ve `scripts/generate_skills_catalog.py` içine `/verify-plan` alias'ı ekle, `python scripts/generate_skills_catalog.py` çalıştır -> **Beklenen Çıktı:** `skills-catalog.html` güncel, `skill_count == 45` korunur.
2. **[Adım 2 - Test Paketine Bağla]:** `tests/run_all.py` listesine `test_verify_plan_execution.py` ekle -> **Beklenen Çıktı:** `test_verify_plan_execution.py` ana test koşumunda otomatik çalışır.

### 🧹 Faz 4: Öz-Doğrulama & Kapanış
1. **[Adım 1 - Tüm Kapılar & Gerçek Plan Denemesi]:** `python .agent/skills/musgoku/scripts/run_all_gates.py --self-check`, `python tests/test_skills_catalog.py`, `python .agent/skills/musgoku/scripts/check_token_budget.py --enforce` ve yeni aracı kendi arşivlenmiş planına (`--plan docs/plans/plan_verify-plan-execution_*.md --strict`) koş -> **Beklenen Çıktı:** Tüm kapılar `[OK]`, `0 başarısız` ve kendi planında kanıtlı `BİTTİ` tablosu.

---

## 9. Proposed Changes (Önerilen Dosya Değişiklikleri)

#### [NEW] `.agent/skills/musgoku/scripts/verify_plan_execution.py`
- `extract_plan_items(plan_text)`: Görev ID (`PLAN_TASK_ID_RE`), `[NEW]`/`[MODIFY]`/`[DELETE]` dosya yolları, HTTP endpoint'ler (`GET/POST/PUT/DELETE/PATCH /...`), migration dosya adları ve test dosyalarını çıkarır (`<doldur>` / şablon yollarını eler).
- `check_task_transfer(root, items)`: `HANDOFF.md` ve `KANBAN.md` içinde görev ID varlığını ve durumunu (`BİTTİ`/`YARIM`/`EKSİK`) doğrular.
- `check_code_evidence(root, items)`: Dosya varlığı (`[DELETE]` için yokluğu), endpoint/route eşleşmesi (kaynak kod grep), migration ve test dosyası varlığını kanıt satırıyla denetler.
- CLI: `--plan <yol>`, `--root <dizin>`, `--strict`, `--json`, `--write-report <yol>`.

#### [NEW] `tests/test_verify_plan_execution.py`
- Geçici fixture repolarda 6+ senaryoyu doğrulayan birim test paketi.

#### [MODIFY] `.agent/skills/verify-sprint/SKILL.md`
- `description` alanına `/verify-plan` alias'ı ve tek satırlık CLI kullanım bloğu.

#### [MODIFY] `.agent/rules/skill-trigger-routing.md` & `scripts/generate_skills_catalog.py` & `.agent/skills-catalog.html`
- `/verify-plan` tetikleyici alias senkronu.

#### [MODIFY] `tests/run_all.py`
- `test_verify_plan_execution.py` kaydı.

---

## 10. Verification Plan (Doğrulama Planı)
```bash
python -m unittest tests/test_verify_plan_execution.py -v
python .agent/skills/musgoku/scripts/run_all_gates.py --self-check
python .agent/skills/musgoku/scripts/check_token_budget.py --enforce
python .agent/skills/musgoku/scripts/verify_plan_execution.py --plan docs/plans/plan_verify-plan-execution_*.md --strict
```

### Manual Verification (FAA AC 121-24C)
1. **[Adım 1 - Gerçek Plan Taraması]:** `python .agent/skills/musgoku/scripts/verify_plan_execution.py --plan docs/plans/<mevcut-plan>.md` -> **Beklenen Çıktı:** `BİTTİ / YARIM / EKSİK` özet tablosu ve her satırda kanıt yolu basılır.
2. **[Adım 2 - JSON Çıktı]:** Aynı komuta `--json` ekle -> **Beklenen Çıktı:** Makinece okunabilir JSON (`summary`, `tasks`, `files`, `endpoints`, `migrations`, `tests`, `findings`).

---

<!-- PRE-FLIGHT-CONTRACT:BEGIN -->
### 📌 Ön-Uçuş Kapanış Sözleşmesi (Pre-Flight Contract — Otomatik Türetildi)
- **Dokunulan Katmanlar:** `DOCS_RULES`
- **Zorunlu Senkron Hedefleri:** `HANDOFF.md`, `PRODUCT.md (veya docs/*-prd.md)`, `docs/KULLANICI_TEST_REHBERI.md`
- **Kapsam İçi Otomatik Kontroller:** `diff_triage`
- **Kapanış Öz-Doğrulama Komutu:** `python .agent/skills/musgoku/scripts/run_all_gates.py --self-check` *(Bitti demeden önce sessiz koş; bulgu varsa içeride maks 2 tur onar)*
<!-- PRE-FLIGHT-CONTRACT:END -->

## 11. 🚨 Ditching & Emergency Exit
| Belirti / Hata | Olası Neden | Anında Düzeltici Eylem |
|---|---|---|
| Yanlış pozitif `FILE_MISSING` | Plandaki örnek/placeholder yol (`yol/yeni_dosya.ext`) filtreden kaçmıştır | `_PLACEHOLDER_PATTERNS` listesini genişlet ve birim test ekle |
| `check_token_budget.py` `FAIL` | `verify-sprint` `description` sınırı aşılmıştır | Alias metnini kısaltıp `check_token_budget.py --enforce` tekrar koş |
| `test_skills_catalog.py` `FRESHNESS` hatası | `generate_skills_catalog.py` yeniden koşturulmamıştır | `python scripts/generate_skills_catalog.py` çalıştır |
