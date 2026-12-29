# Proje Artefakt Manifesti (`artifact-manifest@1`) ve Kanonik Yapısal Harita Yol Sözleşmesi Uygulama Planı

> **Hedef Dal / Sürüm:** `main` (`S2-39` / `GSW-ART-001`) · **Tarih:** `2026-12-29`  
> **Standart:** `FAA AC 121-24C Dokümantasyon Standardı + /caveman`  
> **Görevlendirilen Skill'ler:** `karpathy-guidelines` (`/council`), `seal-plan`, `tdd`, `musgoku`, `feature-architect`, `test-spec-generator`  
> **Kullanılan MCP'ler:** `second-brain-vault` (`get_project_state`, `consult_plan`, `verify_plan_completeness`), `context7` (`/websites/json-schema_understanding-json-schema`, `/python/cpython`), `sequential-thinking` (6 adım)  
> **İlgili KANBAN Kartı:** `S2-39` (`GSW-ART-001`, P1, Sprint S2)  
> **Desteklenen Ortamlar:** `Antigravity IDE`, `Antigravity CLI (agy)`, `Claude Code (claude)`, `OpenCode (opencode)`, `Genel Terminal / CLI`  

---

## 1. [Goal Description] (Amaç & Kapsam)
`feature-architect` (`fa_scan.py` → `knowledge-graph.json`, `context-snapshot.json`) ve `test-spec-generator` (`test_spec_scanner.py` → `docs/app-map.graph.json`, `docs/CAPABILITY_MAP.md`, `docs/diagrams/*.mmd`) çıktıları farklı dizinlere (`docs/plans/council/<YYYY-MM-DD>/`, `docs/plans/prd-review-scan/`, `docs/`) dağılmaktadır.  
`GSW-ART-001` (`S2-39`), sabit kanonik **`docs/architecture/artifact-manifest.json`** (`schema: "skillsetworks/artifact-manifest@1"`) kayıt defterini ve pure Python 3.11+ stdlib doğrulama kapısını (`check_artifact_manifest.py`) kurarak `SecondBrainVault` tarafındaki hazır `artifact_roles.py` seam'inin 100+ projede sıfır tahmin ve sıfır konfigürasyonla tek otoriteye bağlanmasını sağlar.

### Kullanıcı Değer Önerisi & Kabul Kriterleri (Gherkin Senaryosu)
```gherkin
Feature: Proje Artefakt Manifesti (skillsetworks/artifact-manifest@1) ve Kanonik Yol Sözleşmesi

  Scenario: Çoklu üreticilerin manifest üzerinde birbirini ezmeden kayıt yapması (Upsert & Merge)
    Given Uygulama kökü içinde "fa_scan.py --out-dir docs/architecture" ve "test_spec_scanner.py --emit-graph" çalıştırıldığında
    When Her iki üretici çıktılarını diske yazar
    Then "docs/architecture/artifact-manifest.json" dosyası "schema_version": "skillsetworks/artifact-manifest@1" ve "project_root_name" ile oluşturulur
    And "artifacts" bir dizidir (list); her öğe "role", "schema", "path", çıplak 16-hex "structure_hash" ve "producer" alanlarını taşır ("canonical_capability_map" ek olarak "graph_path" içerir)
    And "canonical_graph" ve "canonical_capability_map" (ve üretildiyse "context_snapshot") kayıtları korunur; hiçbir üretici diğerinin kaydını silmez

  Scenario: Değişmeyen yapısal haritada idempotent yazım (Sıfır Git Gürültüsü)
    Given Aynı proje üzerinde manifest zaten güncelken
    When "fa_scan.py" veya "test_spec_scanner.py" tekrar çalıştırılır
    Then "(role, path)" eşleşmesi için "schema", "structure_hash", "producer" (ve varsa "graph_path") aynı olduğundan "artifact-manifest.json" yeniden yazılmaz ve "generated_at" değişmez

  Scenario: Mutlak yol, path traversal ve symlink kaçışı engeli
    Given Manifest içinde mutlak yol, ".." veya proje kökü dışına çıkan bir symlink kaydı bulunduğunda
    When "check_artifact_manifest.py --root <proje>" çalıştırılır
    Then Kapı "[ERR] [E_PATH_ESCAPE]" ile exit code 1 döner

  Scenario: Kök dışı --out-dir kullanımında güvenli atlama
    Given "fa_scan.py --root <proje> --out-dir <gecici_dis_dizin>" çalıştırıldığında
    When "--out-dir" proje kökünün dışında yer alır
    Then Tarama başarıyla tamamlanır (exit code 0), manifest içine dış mutlak yol yazılmaz ve stderr'e bilgi notu düşülür

  Scenario: Bayat hash veya kayıp artefakt tespiti
    Given Manifestte kayıtlı bir harita dosyası elle değiştirildiğinde veya silindiğinde
    When "check_artifact_manifest.py --root <proje>" çalıştırılır
    Then Sırasıyla "E_HASH_MISMATCH" veya "E_MISSING_ARTIFACT" üretilir ve exit code 1 döner

  Scenario: Meta-tooling veya manifestsiz projede güvenli atlama
    Given "docs/architecture/artifact-manifest.json" dosyası bulunmayan bir proje (ör. skillSetWorks)
    When "run_all_gates.py --self-check" veya "check_artifact_manifest.py --root ." çalıştırılır
    Then "--require-manifest" verilmediği sürece kapı "[SKIP]" ile exit code 0 döner
```

### 🚨 1.1 Açık Onay Gerektiren Tek Yönlü Kapılar & Düşük Güvenli Varsayımlar
> *`consult_plan` çıktısı: `skillSetWorks` Charter `complete` (`Tier 0`, `$0` pure stdlib, `reversible-only`).*
- **`[SB-Note]` `consult_plan` `auth` Yanlış Pozitifi:** `consult_plan` anahtar kelime eşleşmesiyle `auth` playbook'unu (`auth.method`, `auth.data_retention`, `auth.authorization`, `auth.social_login`) getirdi. `GSW-ART-001` salt dosya/manifest CLI sözleşmesidir; kimlik doğrulama, oturum, kullanıcı veya RBAC **kapsam dışıdır**.
- **`[SB-Karar]` Kullanıcı Doğrulaması — Kanonik `skillsetworks/artifact-manifest@1` Şeması (2026-12-29):** `SecondBrainVault` `tools/helpers/artifact_roles.py` ile birebir hizalandı:
  - Üst düzey alanlar: `schema_version` (`"skillsetworks/artifact-manifest@1"`), `project_root_name` (`"<repo>"`), `generated_at` (`"YYYY-MM-DDTHH:MM:SSZ"`), **`artifacts` (`list` / dizi)**.
  - **`structure_hash`:** çıplak **16-hex** (`^[a-f0-9]{16}$`, `sha256:` öneki **yok** — `artifact_roles.py:_compute_structure_hash()` ve `check_capability_map.py` ile aynı biçim).
  - **Öğe alanları:** `role`, `schema`, `path`, `structure_hash`, `producer` (`canonical_capability_map` için ek olarak `graph_path: "docs/app-map.graph.json"`).
  - **Kanonik roller:** `canonical_graph` (`feature-architect/knowledge-graph@2`, `producer: "feature-architect/fa_scan.py"`), `canonical_capability_map` (`app-map/graph@1`, `path: "docs/CAPABILITY_MAP.md"`, `graph_path: "docs/app-map.graph.json"`, `producer: "test-spec-generator/check_capability_map.py"`), opsiyonel `context_snapshot` (`feature-architect/snapshot@2`, `producer: "feature-architect/fa_scan.py"`).
  - **Şeffaflık notu:** `artifact_roles.py` bugün `artifact-manifest.json`'ı `canonical_manifest` (`rank=1`) olarak tanıyıp `project_structure.manifest_path` alanına kaydeder; gövdedeki `artifacts` dizisini `GSW-ART-001` tamamlandığında ayrıştırmaya bağlanacaktır.
- **`[Varsayım]` Hedef Projelere Dağıtım (`[SB-Karar]` `PLN-53016695`):** Önce `skillSetWorks/.agent/` kaynağı güncellenip test edilir; hedef projelere `python delivery.py` dağıtımı ayrı kullanıcı onayıyla yürütülür.

### 🧭 1.2 Mimari Karar Özeti (`[SB-Karar]` · `[SB-Çatışma]` · `[Varsayım]`)
| Alan / Soru | Alınan Karar | Kaynak Etiketi & Kanıt | Geri Dönüş Maliyeti |
|---|---|---|---|
| `artifacts` alanı & `structure_hash` | `artifacts: list` (dizi; `(role, path)`upsert), `structure_hash`: çıplak 16-hex (`^[a-f0-9]{16}$`) | `[SB-Karar]` (Kullanıcı Onayı, 2026-12-29) | `medium` |
| **Kütüphane konumu & bağımlılık** | `.agent/skills/feature-architect/scripts/fa_engine/artifact_manifest.py` (pure Python 3.11+ stdlib, `$0`) | `[SB-Karar]` (Proje Charter + `test_spec_scanner.py` mevcut `fa_engine` import'u) | `easy` |
| **Atomik dosya yazımı** | Aynı dizinde `tempfile.NamedTemporaryFile("w", dir=parent, delete=False)` + `os.replace()` | `[Varsayım]` (`context7` CPython `os.replace` / Windows güvenliği) | `easy` |
| **Mevcut harita yolları** | `docs/app-map.graph.json` ve `docs/CAPABILITY_MAP.md` korunur (sıfır kırılım); `fa_scan` skill örnekleri varsayılan `--out-dir docs/architecture` olur | `[Varsayım]` (`Option B` Borda kazananı) | `easy` |
| **Manifest kapısı varsayılanı** | Dosya yoksa `[SKIP]`; varsa doğrula; zorunlu mod `--require-manifest` | `[Varsayım]` (Meta-tooling & küçük repo güvenliği) | `easy` |

### ⏸️ 1.3 Kapsam Dışı Bırakılanlar, Bilinçli Teknik Borç & Ölçek Tetikleyicileri (`Seam` + `Trigger`)
| Ertelenen Özellik / Bilinçli Borç | Koruyucu Mimari Dikiş (`Seam`) | Yükseltme Eşiği (`Upgrade Trigger`) |
|---|---|---|
| `docs/app-map.graph.json` & `CAPABILITY_MAP.md`'nin `docs/architecture/` altına taşınması | `artifact-manifest.json` `path` işaretçisi | `app-map/graph@2` breaking sürümü veya ≥ 3 dış tüketicinin tek klasör zorunluluğu |
| `mermaid_diagrams` dizin / tek tek `.mmd` kaydı | `CANONICAL_ROLES` sözlüğü (`artifact_manifest.py`) | `SecondBrainVault` tarafının `.mmd` dosyalarını doğrudan rol bazlı tüketme ihtiyacı |
| `sarif_report` (`sarif@2.1.0`) manifest kaydı | `register_artifact(..., role=...)` genişletilebilir API | CI/Güvenlik paneli manifest üzerinden SARIF çekmeye başladığında |
| `SecondBrainVault` `artifact_roles.py` değişikliği | `skillsetworks/artifact-manifest@1` kontratı | `artifact_roles.py` tarafında şema sürümü / alan adı uyumsuzluğu tespit edildiğinde |
| `projects/skillSetWorks/PROJECT.md` `PROFILE_METADATA_INCOMPLETE` (`vision`, `repo_topology`, `team_size`) | Vault profil kartı (`consult_plan` `knowledge_gaps`) | Sonraki Vault bakım turu (bu kod planı kapsamı dışı) |

### 🎯 1.4 E2E Stratejik Değerlendirme
> *Çapraz repo sözleşmesi (Tier 1+) olduğu için 4 boyut eksiksiz dolduruldu.*

#### 1.4.1 Bundan Sonra Kullanım Kararı (Target Operating Model / Next-State)
- **As-Is -> To-Be:** Bugün tüketici sistem (`SecondBrainVault`), `knowledge-graph.json`, `context-snapshot.json`, `app-map.graph.json` ve `CAPABILITY_MAP.md` bulmak için `docs/`, `docs/plans/council/<tarih>/` ve `docs/plans/prd-review-scan/` altında sezgisel tarama yapıyor. To-Be durumunda `fa_scan.py --out-dir ...` ve `test_spec_scanner.py --emit-graph` (veya `check_capability_map.py --sync`) çalıştığı anda `docs/architecture/artifact-manifest.json` tek otorite olarak atomik güncellenir.
- **Eski Akış / Geçiş & Kaldırma:** Eski `docs/app-map.graph.json` ve `docs/CAPABILITY_MAP.md` yolları kırılmadan korunur; skill dokümanlarındaki (`feature-architect/SKILL.md`, `review-prd/SKILL.md`) tarihli `--out-dir docs/plans/council/<YYYY-MM-DD>` ve `docs/plans/prd-review-scan` örnekleri `docs/architecture` olarak sadeleştirilir.

#### 1.4.2 Proaktif Best-Practice Eksik Tespiti (Gap Discovery)
| Tespit Edilen Eksik / Kör Nokta | Karar | Gerekçe / Bağlantı |
|---|---|---|
| `snapshot_out["project_metadata"]["root"]` mutlak makine yolu içeriyor | `Plana Dahil (Must-Have)` | `compute_snapshot_structure_hash` mutlak yolları dışlayarak makineden bağımsız deterministik hash üretir |
| `CAPABILITY_MAP.md` zaman damgası satırı her üretimde ham SHA-256'yı bozar | `Plana Dahil (Must-Have)` | `canonical_capability_map` rolü `docs/app-map.graph.json` `structure_hash` değerini taşır (`E2_HASH_MISMATCH` ile birebir uyumlu) |
| İki üretici (`fa_scan`, `test_spec_scanner`) birbirinin kaydını ezebilir | `Plana Dahil (Must-Have)` | `upsert_artifact()` mevcut manifest'i okuyup merge eder |
| `fa_scan.py --root <proj> --out-dir <dis_tmp>` testlerde dış yol yazma riski | `Plana Dahil (Must-Have)` | `out_dir` `root` dışındaysa manifest yazımı güvenle atlanır; sıfır sızıntı |
| Windows'ta yarı-yazılmış JSON / `PermissionError` riski | `Plana Dahil (Must-Have)` | Aynı dizinde `NamedTemporaryFile(delete=False)` + `os.replace()` + `finally` temizliği |
| `check_no_local_paths.py` yasaklı klasör adı / kullanıcı profili sızıntısı | `Plana Dahil (Must-Have)` | Yalnız relative POSIX yollar yazılır; kod/dokümanlarda yasaklı vault klasör adı geçmez |
| Eşzamanlı dosya kilidi (`flock`/lockfile) | `Ertelendi (Seam+Trigger)` | Tek geliştirici/CI ortamında `os.replace` atomiktir; paralel yazıcı ≥ 2 olduğunda lock eklenir |

#### 1.4.3 Proje Vizyonu & Tema Uyumu (`PRODUCT.md` + `DESIGN.md`)
- **Vizyon Uyumu:** `skillSetWorks` tek gerçek kaynak meta-tooling deposu olarak 100+ hedef projede deterministik, sıfır LLM'li denetim sözleşmeleri sağlar; `artifact-manifest@1` bu vizyonun doğrudan çekirdeğidir.
- **Tema & Tasarım Dili Bütünlüğü:** `Tier 0 / UI Kapsam Dışı` (salt Python CLI, JSON şema ve Markdown kılavuz).

#### 1.4.4 Maliyet & Bütçe Değerlendirmesi (FinOps / Cost Impact)
| Maliyet Boyutu | Mevcut / Planlanan Etki | Bütçe / Charter Uyumu | Maliyet Eşiği (`Cost Trigger`) |
|---|---|---|---|
| **Altyapı / Cloud / Harici API** | `$0` (pure Python 3.11+ stdlib, 0 LLM, 0 ağ çağrısı) | Charter `$0` / `Tier 0` ile %100 uyumlu | Yok |
| **Operasyon & Bakım Yükü** | Düşük (tek modül `artifact_manifest.py` + 1 kapı + 1 test dosyası, 0 yeni bağımlılık) | Düşük | Dış JSON Schema validator bağımlılığı gerekirse yeniden değerlendirilir |

---

## 2. 🏛️ Council Deliberation & Alternatif Yaklaşımlar (`/6HAT` + Borda Hakemliği)

### 2.1 6 Şapka Sentezi (`/6HAT` — Onaylama, Sına)
| Şapka | Kritik Değerlendirme & Risk | Karara Etkisi |
|---|---|---|
| **PO** | Asıl değer 100+ projede tek sabit giriş noktası (`docs/architecture/artifact-manifest.json`). Eski dosyaları taşımak sıfır değer, yüksek risk. | Büyük taşımayı (`Option C`) reddeder; minimal sözleşmeyi korur. |
| **ARCH** | `fa_engine/artifact_manifest.py` tek kaynak olmalı (`test_spec_scanner` zaten `fa_engine` import ediyor). Atomik + idempotent yazım zorunlu. | `Option B` ile kanonik varsayılan + geriye dönük uyum. |
| **UX** | Geliştirici/ajan bilişsel yükünü düşürmek için tek satır `[OK]` / `[SKIP]` / `[ERR]` çıktılı `check_artifact_manifest.py`. | `indent=2`, `sort_keys=True`, POSIX `/` yollar. |
| **SEO** | Web SEO yok; makine keşfedilebilirliği = sabit `schema` sabiti, RFC 3339 UTC `generated_at`, deterministik rol anahtarları. | `artifacts` rol-anahtarlı `dict` + her kayıtta `role` alanı. |
| **GRW** | 100+ projede sıfır konfigürasyonla yayılım için `delivery.py` ile otomatik dağıtılan üreticilere kancalama şart. | `fa_scan.py` + `test_spec_scanner.py` otomatik upsert. |
| **QA** | Path traversal/symlink kaçışı, root dışı `--out-dir`, mutlak yol içeren `snapshot.project_metadata.root`, zaman damgalı `CAPABILITY_MAP.md`, iki üreticinin birbirini ezmesi ve bozuk JSON red-team riskleridir. | `Option A`'yı düşük churn nedeniyle 1. sıraya koydu; tüm red-team kalkanları zorunlu. |

### 2.2 Borda Hakemliği (`council_ranker.py` Gerçek Çıktısı)
| Seçenek | Yaklaşım | Avantajlar (+) | Riskler / Dezavantajlar (-) | Ort. Sıra | Borda (3-2-1) |
|---|---|---|---|:---:|:---:|
| **Option A (Pointer-Only Registry)** | Mevcut yollar ve `SKILL.md` örnekleri hiç değişmez; yalnız `artifact-manifest.json` üretilir. | Sıfır doküman/yol churn'ü; en düşük regresyon riski (`QA` #1) | Yeni taramalar hâlâ tarihli `docs/plans/council/<tarih>/` altında dağılmaya devam eder | `1.83` | `13` |
| **Option B (Canonical Default + Dual-Compatible Registry)** | `artifact-manifest.json` tek otorite; `app-map.graph.json` & `CAPABILITY_MAP.md` korunur; `fa_scan` skill örnekleri varsayılan `--out-dir docs/architecture` olur; özel `--out-dir` yine desteklenir ve manifest'e yazılır. | Sıfır kırılım + tarihli klasör dağınıklığını bitirir + 0 tahmin (`PO, ARCH, UX, SEO, GRW` #1) | 2 `SKILL.md` dosyasındaki örnek komut satırı güncellenir | **`1.17`** | **`17`** |
| **Option C (Big-Bang Move)** | Tüm yapısal haritaları `docs/architecture/` altına zorla taşır ve eski yolları kaldırır. | Tek fiziksel klasör | `check_capability_map`, `check_prd_sync`, `verify_prd_auditor`, testler ve dış projeler topluca kırılır | `3.00` | `6` |

- **Seçilen Yol & Gerekçe:** **Option B** (5/6 birincilik oyu, ort. sıra `1.17`, Borda `17/18`). `QA`'in işaret ettiği tüm kalkanlar (path escape, root dışı `--out-dir`, deterministik hash, idempotency, upsert/merge) plana doğrudan eklendi.

---

## 3. User Review Required (Kullanıcı İncelemesi & Kritik Kararlar)
> [!IMPORTANT]
> Onaylanacak kritik tasarım kararları:
> 1. **`Option B`** uygulanır (`docs/app-map.graph.json` ve `docs/CAPABILITY_MAP.md` kırılmaz; `fa_scan` varsayılan örnek yolu `docs/architecture` olur).
> 2. **`artifacts` alanı** **`list` (dizi)** (`canonical_graph`, `canonical_capability_map` + `graph_path`, opsiyonel `context_snapshot`) ve **`structure_hash`** çıplak **16-hex** (`sha256:` öneksiz, `^[a-f0-9]{16}$`) olarak kesinleştirildi (2026-12-29 kullanıcı yanıtı).
> 3. **Meta-tooling / manifestsiz repolarda** `check_artifact_manifest.py` varsayılan `[SKIP]` döner (`--require-manifest` ile zorlanır).
> 4. **Hedef projelere `python delivery.py` dağıtımı** bu iş doğrulandıktan sonra ayrı onayla yapılır (`PLN-53016695`).
>
> **2-Modlu Onay Seçenekleri (Planı Nasıl İlerletelim?):**
> - **Seçenek A — Mühürle & Sıraya Al (`/seal-plan` / `"planı mühürle, kodlama yapma"`):** Planı `docs/plans/` altına arşivler, `HANDOFF.md` §3 ve `KANBAN.md` `Bekliyor` durumunda tutar; **kod yazmadan durur**.
> - **Seçenek B — Onayla & Hemen Başla (`Proceed` / `"onayla ve başla"`):** Faz 0 mühürlemesini yapıp hemen Faz 1 (Gherkin + TDD Kırmızı Test) ile geliştirmeye başlar.

## 4. Open Questions (Açık Sorular)
Açık soru bulunmamaktadır. *(2026-12-29 kullanıcı yanıtıyla `artifacts: list`, `structure_hash: <16-hex>` ön eksiz, `schema_version`, `project_root_name`, `canonical_graph` ve `canonical_capability_map` + `graph_path` kesinleştirildi.)*

---

## 5. 📋 Sprint, HANDOFF & KANBAN Durumu (Deterministik Görev Kimlikleri)
| Görev ID (`[DOM]-[TIP]-[NO]`) | Mevcut Durum | Hedef Durum (Proceed Sonrası) | Kapsam / KANBAN Kartı |
|---|---|---|---|
| `GSW-ART-001` | `Bekliyor` | `Yapılıyor` (`HANDOFF.md` §3 + `KANBAN.md`) | `S2-39` · WIP 1/3 |

### 5.1 🔗 Kardeş Uygulama (Cross-Repo) Etkisi & Yürütme Sahipliği
- **Etkilenen Kardeş Uygulama, Yol & Topoloji:** `SecondBrainVault` (Farklı dizin — `artifact_roles.py` seam'i zaten hazır; bu plan kapsamında kardeş repo koduna **dokunulmaz**).
- **Kardeş `HANDOFF.md` + Süreç Dosyalarına Yazılacak Görevler & Sözleşme Özeti:** `GSW-ART-001` zaten `SecondBrainVault` kaynaklı handoff maddesidir; teslim sonrası tek satır kapanış bilgisi (`skillsetworks/artifact-manifest@1` canlı, şema doğrulandı) bırakılabilir.
- **Kardeş UI Wireframe Beklentisi:** `UI Kapsam Dışı`
- **Yürütme Sahipliği:** `Tek repo icrası (skillSetWorks)` — kardeş repo değişikliği gerekmez.

### 5.2 🛡️ Ön-Mühürleme Çakışma, Tekrar ve Sıralı Plan Ezme Matrisi (Pre-Seal Conflict Check)
> *`plan_conflict_guard.py` canlı tarama sonucu: **`0 CRITICAL · 2 WARNING` (`SHARED_SURFACE_OVERWRITE`)**.*

| Hedef / Yüzey | Sınıflandırma | İlgili Canlı Dosya / Bekleyen Plan | Alınacak Önlem |
|---|---|---|---|
| `.agent/skills/feature-architect/scripts/fa_engine/artifact_manifest.py` | `NEW_CLEAN` | Yok (`.agent/` altında `*artifact*` bulunamadı) | `[NEW]` pure stdlib tek kaynak |
| `.agent/skills/musgoku/scripts/check_artifact_manifest.py` | `NEW_CLEAN` | Yok | `[NEW]` çapraz-skill doğrulama kapısı |
| `docs/specs/S2-39.feature` | `NEW_CLEAN` | Yok | `[NEW]` Gherkin kabul senaryoları |
| `tests/test_artifact_manifest.py` | `NEW_CLEAN` | Yok | `[NEW]` TDD birim/entegrasyon testi |
| `.agent/skills/musgoku/scripts/run_all_gates.py` | `SHARED_SURFACE_OVERWRITE` (`WARNING`) | `docs/plans/plan_kb-sdlc-enrichment_20261228_110405.md` | `[MODIFY]` cerrahi append (mevcut satırlara dokunma; çakışma yok) |
| `tests/run_all.py` | `SHARED_SURFACE_OVERWRITE` (`WARNING`) | `docs/plans/plan_kb-sdlc-enrichment_20261228_110405.md` | `[MODIFY]` `TEST_SCRIPTS` sonuna tek satır ekleme (ezme yok) |
| `fa_scan.py`, `test_spec_scanner.py` | `ENRICHED_SUPERSET` | Mevcut canlı kod | `[MODIFY]` geriye dönük tam uyumlu kanca |

### 5.3 🔒 PRD Faz / Kapı Kilidi & Özellik Bayrağı Sözleşmesi (Phased Scope Guard)
`Tek Faz / Bayrak Kısıtı Yok`

---

## 6. 🏗️ 5 Katmanlı Dikey Dilim Mimarisi (Full-Stack Vertical Slice)
> *Salt CLI/meta-tooling işi olduğu için katmanlar CLI/Sözleşme eşleniğine haritalandı.*

| Katman | Yapılacak İşlem / Değişiklik | İlgili Dosya / Şema |
|---|---|---|
| **1. DB / Şema / Migration** | `skillsetworks/artifact-manifest@1` veri şeması & `CANONICAL_ROLES` sabitleri | `fa_engine/artifact_manifest.py` |
| **2. Backend / Engine / RPC** | `compute_kg_structure_hash`, `compute_snapshot_structure_hash`, güvenli yol normalizasyonu, atomik+idempotent `upsert_artifacts`, `verify_artifact_manifest` | `fa_engine/artifact_manifest.py` |
| **3. Üretici Entegrasyonu** | `fa_scan.py --out-dir` (`canonical_graph`, opsiyonel `context_snapshot`) ve `test_spec_scanner.emit_capability_artifacts()` (`canonical_capability_map` + `graph_path`) otomatik upsert | `fa_scan.py`, `test_spec_scanner.py` |
| **4. CLI / Kullanıcı Yüzeyi** | `check_artifact_manifest.py` (`--root`, `--check`, `--require-manifest`, `--json`) + 2 `SKILL.md` varsayılan `--out-dir docs/architecture` | `check_artifact_manifest.py`, `SKILL.md` |
| **5. Döngü Kapanışı (Gate)** | `run_all_gates.py` otomatik koşum (manifest varsa) + `tests/test_artifact_manifest.py` → `tests/run_all.py` | `run_all_gates.py`, `tests/run_all.py` |

```mermaid
flowchart LR
    FA["fa_scan.py (--out-dir)"] --> AM["fa_engine/artifact_manifest.py\n(atomic + idempotent upsert)"]
    TS["test_spec_scanner.py (--emit-graph)"] --> AM
    CM["check_capability_map.py --sync"] --> TS
    AM --> JSON["docs/architecture/artifact-manifest.json\n(skillsetworks/artifact-manifest@1)"]
    JSON --> GATE["check_artifact_manifest.py\n(run_all_gates.py)"]
    JSON --> SB["SecondBrainVault\n(artifact_roles.py seam)"]
```

---

## 7. 🎨 Tema ve Bileşen İskeleti Sözleşmesi
`Salt Backend / CLI — UI Kapsam Dışı`

### 7.1 🖼️ UI/UX Ön-Tasarım Önizlemesi
`Tier 0: Salt Backend / CLI — UI Kapsam Dışı`

---

## 8. 🧪 TDD Kırmızı-Yeşil Dikiş Noktaları (Seams) ve Sıralı İcra Fazları (FAA AC 121-24C)

### 📌 Faz 0: Onay Sonrası Mühürleme
1. **[Adım 1 - Ön-Mühürleme Çakışma Kalkanı & Plan Arşivi]:** `python .agent/skills/musgoku/scripts/archive_plan.py --plan <plan-yolu> --slug artifact-manifest-contract` -> **Beklenen Çıktı:** `plan_conflict_guard.py` yeşil ve `[ARCHIVED] docs/plans/plan_artifact-manifest-contract_<YYYYMMDD_HHMMSS>.md`.
2. **[Adım 2 - Pano & Gherkin Senkronu]:** `KANBAN.md` `S2-39` kartını `Yapılıyor`'a taşı ve `HANDOFF.md` §3 plan referansını güncelle -> **Beklenen Çıktı:** `python .agent/skills/musgoku/scripts/check_handoff.py` ve `check_sprint_board.py` `0` hata döner.

### 🔴 Faz 1: Gherkin & Kırmızı Test (Red Loop)
1. **[Adım 1 - Gherkin Oluştur]:** `docs/specs/S2-39.feature` dosyasını Bölüm 1'deki 6 senaryoyla yaz -> **Beklenen Çıktı:** Dosya mevcut ve UTF-8.
2. **[Adım 2 - Kırmızı Test Yaz & Koştur]:** `tests/test_artifact_manifest.py` içinde şema, upsert/merge, idempotency, path traversal/symlink kaçışı, root dışı `--out-dir`, bayat hash, kayıp dosya, bozuk JSON, `fa_scan` & `test_spec_scanner` uçtan uca testlerini yaz; `python tests/test_artifact_manifest.py` çalıştır -> **Beklenen Çıktı:** Testler **KIRMIZI (FAIL / ModuleNotFoundError)**.

### 🟢 Faz 2: Minimal Çekirdek Kütüphane (Green Loop)
1. **[Adım 1 - `artifact_manifest.py` Yaz]:** `.agent/skills/feature-architect/scripts/fa_engine/artifact_manifest.py` içine şema sabitleri, `compute_kg_structure_hash`, `compute_snapshot_structure_hash`, `_normalize_rel_posix_path`, `_atomic_write_json`, `upsert_artifacts`, `load_artifact_manifest`, `verify_artifact_manifest` ekle -> **Beklenen Çıktı:** Birim testleri **YEŞİL (PASS)**.

### 🧩 Faz 3: Üreticiler, Doğrulama Kapısı & Doküman Senkronu
1. **[Adım 1 - Üretici Bağlantıları]:** `fa_scan.py` (`--out-dir` blok içi upsert, root dışı güvenli `[SKIP]`) ve `test_spec_scanner.py` (`emit_capability_artifacts` içinde `same_hash` durumunda da manifest eksikse upsert) güncelle -> **Beklenen Çıktı:** Entegrasyon testleri **YEŞİL (PASS)**.
2. **[Adım 2 - Kapı CLI & `run_all_gates.py`]:** `.agent/skills/musgoku/scripts/check_artifact_manifest.py` yaz (`--root`, `--check`, `--require-manifest`, `--json`) ve `run_all_gates.py` içine manifest varsa otomatik koşum kancası + `GATE_REMEDIATION_HINTS` kaydı ekle -> **Beklenen Çıktı:** Manifest yokken `[SKIP]`, varken `[OK]`/`[FAIL]`.
3. **[Adım 3 - Skill Örnekleri & Test Kaydı]:** `feature-architect/SKILL.md` & `review-prd/SKILL.md` örnek komutlarında varsayılan `--out-dir docs/architecture` kullan; `tests/run_all.py` listesine `Test Artifact Manifest` ekle -> **Beklenen Çıktı:** Token bütçesi ve katalog kapıları yeşil.

### 🧹 Faz 4: Refactor, Öz-Doğrulama (`--self-check`) & Kapanış
1. **[Adım 1 - Tam Regresyon & Öz-Doğrulama]:** `python tests/run_all.py` + `python .agent/skills/musgoku/scripts/run_all_gates.py --self-check` + `python .agent/skills/musgoku/scripts/check_no_local_paths.py` + `python .agent/skills/musgoku/scripts/check_token_budget.py --enforce` + `cd .agent/skills/ui-ux-pro-max/scripts/tests && python -m unittest discover -p "test_*.py"` çalıştır -> **Beklenen Çıktı:** Tümü `PASS` / `[OK]`.
2. **[Adım 2 - Pano, KB & Walkthrough Kapanışı]:** `KANBAN.md` `S2-39` → `Yapıldı` (`test` alanı somut komutla dolar), `HANDOFF.md` (`GSW-ART-001` tamamlandı) ve `knowledge-base.md` (karar kaydı) güncelle; `walkthrough.md` arşivle (`archive_plan.py --walkthrough --for-plan ...`). Dağıtım (`python delivery.py`) için kullanıcıdan ayrı onay iste.

---

## 9. Proposed Changes (Önerilen Dosya Değişiklikleri)

### Çekirdek Manifest Sözleşmesi (`feature-architect`)
#### [NEW] `.agent/skills/feature-architect/scripts/fa_engine/artifact_manifest.py`
- Sabitler: `MANIFEST_SCHEMA_VERSION = "skillsetworks/artifact-manifest@1"`, `MANIFEST_REL_PATH = "docs/architecture/artifact-manifest.json"`, `CANONICAL_ROLES` (`canonical_graph`, `canonical_capability_map`, opsiyonel `context_snapshot`).
- Kontrat (`artifacts` dizi, `(role, path)` bazlı merge/upsert, `structure_hash` çıplak 16-hex):
```json
{
  "schema_version": "skillsetworks/artifact-manifest@1",
  "project_root_name": "<repo>",
  "generated_at": "2026-12-29T10:30:00Z",
  "artifacts": [
    {
      "role": "canonical_graph",
      "schema": "feature-architect/knowledge-graph@2",
      "path": "docs/architecture/knowledge-graph.json",
      "structure_hash": "a1b2c3d4e5f60718",
      "producer": "feature-architect/fa_scan.py"
    },
    {
      "role": "canonical_capability_map",
      "schema": "app-map/graph@1",
      "path": "docs/CAPABILITY_MAP.md",
      "graph_path": "docs/app-map.graph.json",
      "structure_hash": "9f8e7d6c5b4a3210",
      "producer": "test-spec-generator/check_capability_map.py"
    }
  ]
}
```
- Fonksiyonlar: `compute_kg_structure_hash(kg_dict)`, `compute_snapshot_structure_hash(snapshot_dict)`, `resolve_safe_rel_path(root, target_path)`, `upsert_artifacts(root, entries, *, project_root_name=None, generated_at=None)`, `load_artifact_manifest(root)`, `verify_artifact_manifest(root, *, require_manifest=False)`.

#### [MODIFY] `.agent/skills/feature-architect/scripts/fa_scan.py`
- `if args.out_dir:` bloğunda dosyalar yazıldıktan sonra `out` `root_path` içindeyse `upsert_artifacts` ile `canonical_graph` (ve opsiyonel `context_snapshot`) kaydedilir; dışındaysa `stderr` bilgi notuyla atlanır.

#### [MODIFY] `.agent/skills/feature-architect/SKILL.md`
- Satır 61–62 örnek komutlarını `--out-dir docs/architecture` olarak güncelle; özel `--out-dir` verildiğinde manifest'in otomatik işaretçiyi güncellediğini tek satır not et.

### Test Envanteri & Harita Üreticisi (`test-spec-generator`)
#### [MODIFY] `.agent/skills/test-spec-generator/scripts/test_spec_scanner.py`
- `emit_capability_artifacts()` sonunda `canonical_capability_map` (`path: "docs/CAPABILITY_MAP.md"`, `graph_path: "docs/app-map.graph.json"`, `structure_hash` = mevcut `compute_graph_structure_hash` çıktısı, `producer: "test-spec-generator/check_capability_map.py"`) rolünü `upsert_artifacts` ile kaydet (`same_hash` iken bile manifest yoksa veya rol eksikse upsert çalışır; idempotent olduğu için varsa diske yazmaz).

### Çapraz-Skill Kapı & Testler (`musgoku`, `review-prd`, `tests`)
#### [NEW] `.agent/skills/musgoku/scripts/check_artifact_manifest.py`
- `--root`, `--check`, `--require-manifest`, `--json` CLI; `fa_engine.artifact_manifest` modülünü yeniden kullanır (sıfır kod tekrarı).
- Hata kodları: `E_MISSING_MANIFEST`, `E_INVALID_JSON`, `E_BAD_SCHEMA`, `E_PATH_ESCAPE`, `E_MISSING_ARTIFACT`, `E_HASH_MISMATCH`.

#### [MODIFY] `.agent/skills/musgoku/scripts/run_all_gates.py`
- `GATE_REMEDIATION_HINTS` + `docs/architecture/artifact-manifest.json` varsa otomatik `check_artifact_manifest.py` koşumu (`yoksa SKIPPED`).

#### [MODIFY] `.agent/skills/review-prd/SKILL.md`
- Satır 37 örnek komutunda `--out-dir docs/architecture` kullan.

#### [NEW] `docs/specs/S2-39.feature`
- Bölüm 1'deki 6 Gherkin senaryosu.

#### [NEW] `tests/test_artifact_manifest.py`
- Unit + security (traversal/symlink) + integration (`fa_scan` + `test_spec_scanner` + `check_artifact_manifest`) testleri.

#### [MODIFY] `tests/run_all.py`
- `TEST_SCRIPTS` listesine `("Test Artifact Manifest", HERE / "test_artifact_manifest.py")` ekle.

---

## 10. Verification Plan (Doğrulama Planı)

### Automated Tests (Otomasyon Testleri)
```bash
# 1. Kırmızı -> Yeşil (Faz 1 & 2)
python tests/test_artifact_manifest.py

# 2. Mevcut graf & yetenek haritası regresyonu
python tests/test_graph_capability_pipeline.py
python tests/test_feature_architect.py

# 3. Yeni kapı (meta-tooling deposunda SKIP)
python .agent/skills/musgoku/scripts/check_artifact_manifest.py --root .

# 4. Tam regresyon ve kalite kapıları (Faz 4)
python tests/run_all.py
python .agent/skills/musgoku/scripts/run_all_gates.py --self-check
python .agent/skills/musgoku/scripts/check_no_local_paths.py
python .agent/skills/musgoku/scripts/check_token_budget.py --enforce
cd .agent/skills/ui-ux-pro-max/scripts/tests && python -m unittest discover -p "test_*.py"
```

### Manual Verification (Kullanıcı Doğrulama Adımları — FAA AC 121-24C Standardı)
1. **[Adım 1 - Örnek Uygulama Üretimi]:** Geçici veya aktif bir uygulama reposunda `fa_scan.py --root . --out-dir docs/architecture` ve `check_capability_map.py --sync` çalıştır -> **Beklenen Çıktı:** `docs/architecture/artifact-manifest.json` `artifacts` dizisinde `canonical_graph` + `canonical_capability_map` (ve opsiyonel `context_snapshot`) rolleriyle oluşur; mutlak yol ve `sha256:` öneki içermez.
2. **[Adım 2 - İdempotency]:** İki komutu ikinci kez çalıştır -> **Beklenen Çıktı:** `git diff docs/architecture/artifact-manifest.json` boş döner.
3. **[Adım 3 - Kapı Doğrulaması]:** `python .agent/skills/musgoku/scripts/check_artifact_manifest.py --root . --require-manifest` -> **Beklenen Çıktı:** `[OK]` ve exit code `0`.

---

<!-- PRE-FLIGHT-CONTRACT:BEGIN -->
### 📌 Ön-Uçuş Kapanış Sözleşmesi (Pre-Flight Contract — Otomatik Türetildi)
- **Dokunulan Katmanlar:** `DOCS_RULES`
- **Zorunlu Senkron Hedefleri:** `HANDOFF.md`, `PRODUCT.md (veya docs/*-prd.md)`, `docs/KULLANICI_TEST_REHBERI.md`
- **Kapsam İçi Otomatik Kontroller:** `diff_triage`
- **Kapanış Öz-Doğrulama Komutu:** `python .agent/skills/musgoku/scripts/run_all_gates.py --self-check` *(Bitti demeden önce sessiz koş; bulgu varsa içeride maks 2 tur onar)*
<!-- PRE-FLIGHT-CONTRACT:END -->

<!-- PRE-SEAL-CONFLICT-AUDIT:BEGIN -->
## ⚠️ Ön-Mühürleme Çakışma, Tekrar ve Sıralı Plan Ezme Analizi (Pre-Seal Conflict Audit)
- **Genel Sınıflandırma:** `SHARED_SURFACE_OVERWRITE` (Kritik: `0` · Uyarı: `2`)

| Seviye | Sınıflandırma | Hedef | Tespit & İlgili Kaynak | Önerilen Eylem |
|---|---|---|---|---|
| 🟡 WARNING | `SHARED_SURFACE_OVERWRITE` | `.agent/skills/musgoku/scripts/run_all_gates.py` | Bekleyen `docs/plans/plan_kb-sdlc-enrichment_20261228_110405.md` planı da `.agent/skills/musgoku/scripts/run_all_gates.py` dosyasını `[MODIFY]` ediyor; sıralı geliştirme sırasında kod ezme riski var. | İkinci plan geliştirilirken `docs/plans/plan_kb-sdlc-enrichment_20261228_110405.md` içindeki değişiklikler korunarak birleştirilmelidir. |
| 🟡 WARNING | `SHARED_SURFACE_OVERWRITE` | `tests/run_all.py` | Bekleyen `docs/plans/plan_kb-sdlc-enrichment_20261228_110405.md` planı da `tests/run_all.py` dosyasını `[MODIFY]` ediyor; sıralı geliştirme sırasında kod ezme riski var. | İkinci plan geliştirilirken `docs/plans/plan_kb-sdlc-enrichment_20261228_110405.md` içindeki değişiklikler korunarak birleştirilmelidir. |
<!-- PRE-SEAL-CONFLICT-AUDIT:END -->

## 11. 🚨 Ditching & Emergency Exit (Plan Geri Dönüş ve Acil Durum Tablosu)

| Belirti / Hata | Olası Neden | Anında Düzeltici Eylem |
|---|---|---|
| `test_feature_architect.py` veya eski testlerde `ValueError` | `--out-dir` proje kökü dışında verildi | `resolve_safe_rel_path` `None` döndüğünde manifest yazımını sessizce atla (yalnız stderr info) |
| `E_HASH_MISMATCH` (`context_snapshot`) | `snapshot` içinde makineye bağlı veya zaman damgalı alan hash'e girdi | `compute_snapshot_structure_hash` alan whitelist'ini kontrol et; `project_metadata.root` hariç tut |
| `check_no_local_paths.py` ihlali | Kod/plan/doküman içinde yasaklı vault klasör adı veya `C:\Users\...` geçti | Nötr `SecondBrainVault` / relative POSIX path ile değiştir |
| `artifact-manifest.json` bozuk / yarım | Üretici yarıda kesildi | Atomik `NamedTemporaryFile + os.replace` uygula; üreticiyi tekrar koş |
| Rollback ihtiyacı | Beklenmedik hedef repo uyumsuzluğu | `git revert <commit>` (eski `docs/app-map.graph.json` ve `CAPABILITY_MAP.md` hiç taşınmadığı için 0 veri kaybı) |
