# Sprint Delivery Workflow — Detay Referansı

> Bu dosya `.agent/rules/sprint-delivery-workflow.md` kuralının detay referansıdır; sprint açılışı, mid-sprint değişiklik veya kapanış denetiminde derin detay gerektiğinde okunur.

## 1. Sprint Öncesi Planlama, 2-Modlu Onay & Fazlar

### 1.1 "Nasıl Yapılacak?" Planı & Açık Kaynak Önceliği
- Mimari yaklaşım, değişecek dosyalar, veri modelleri, Gherkin (`Given / When / Then`) ve açık kaynak (MIT/Apache 2.0/BSD) 3. parti araç gerekçesi plana eklenir.
- Çoklu Araç Plan Modu: Plan sohbet çıktısı olarak basılmaz; `<artifact-dir>/` veya `.agent/plans/` içinde `.agent/templates/PLAN.template.md` + `FAA AC 121-24C` standardıyla üretilir.

### 1.2 Mod A (`/seal-plan`) vs Mod B (`Proceed`)
- **Mod A (`/seal-plan`):** Yalnız **Faz 0.1..0.4** çalışır (`archive_plan.py --seal-handoff` + `plan_conflict_guard.py`), `HANDOFF.md` §3 + `KANBAN.md` mühürlenir, koda dokunulmaz.
- **Mod B (`Proceed`):**
  - **Faz 0.1:** `archive_plan.py --plan <plan> --slug <slug>` → `docs/plans/plan_<slug>_<ts>.md`
  - **Faz 0.2:** `HANDOFF.md` §3 (`[DOM]-[TIP]-[NO]`, WIP ≤ 3)
  - **Faz 0.3:** `SPRINT_PLAN.md`, `KANBAN.md`, `RELEASE_PLAN.md` güncellemesi
  - **Faz 0.4:** Kardeş repo varsa `sync_sibling_handoff.py` (farklı dizinde kullanıcıya sorulur)
  - **Faz 1+:** Red Loop (FAIL kanıtı) → Green Loop → 5 Katman + Zero-CLS Skeleton Screen UI → `Yapıldı`

### 1.3 Sprint Ortası Major Değişiklik (4 Adım)
1. `PRODUCT.md` / `docs/*-prd.md` Gherkin senaryosuyla güncelle.
2. `SPRINT_PLAN.md` + `RELEASE_PLAN.md` Scope Trade-off (WIP ≤ 3).
3. `docs/specs/<kart-id>.feature` + `KANBAN.md` kartı aç.
4. TDD Red → Green uygula.

### 1.4 Sprint Sonu `/verify-sprint` & Audit Trail Şablonu
Sprint bitiminde hızlı seçim menüsü sunulur (`[1]` `/verify-sprint` + `/commitx` *(Önerilen)* · `[2]` `/commitx` · `[3]` `/verify-sprint` · `[4]` bekle). Bulgu çıkarsa kart `Yapılıyor`'a geri çekilir, `HANDOFF.md` §3 en üste alınır, otonom onarım sonrası `SPRINT_PLAN.md`'ye şu kayıt eklenir:
```markdown
### 🛡️ Sprint Doğrulama & Cerrahi Onarım İzlenebilirlik Kaydı (Audit Trail)
- **Kart / Madde:** `[Kart ID]` · `[Madde Başlığı]`
- **1. İlk Durum:** ✅ Birim testleri PASS
- **2. /verify-sprint Bulgusu:** ❌ [Bulgu]
- **3. Uygulanan Onarım:** 🛠️ [Cerrahi müdahale]
- **4. Doğrulama:** 🧪 [Komut] -> ✅ PASS
- **5. İkinci Denetim:** 🎯 Sıfır bulgu -> `Yapıldı`
```

---

## 2. Kullanıcı Test Edilebilirliği, 5 Katmanlı Dikey Dilim & PRD Senkronu

### 2.1 3 Katmanlı Doğrulama (Veri Toplayan Çıktılar)
1. **Görsel UX:** Formu doldur, gönder, toast ve reset gör.
2. **Ağ (Network):** F12 Network sekmesinde `201 Created` / `200 OK` + payload doğrula.
3. **Veritabanı (DB):** SQL `SELECT` veya Admin panelinde yeni satırı doğrula.

### 2.2 5 Katmanlı Dikey Dilim (Layer Audit Matrix)
| Katman | Durum | Kanıt |
|---|---|---|
| 1. DB / Şema / Migration | ✅ / ❌ / ➖ | [migration veya salt UI gerekçesi] |
| 2. Backend / View / RPC | ✅ / ❌ / ➖ | [view / RPC adı] |
| 3. API & İstemci Entegrasyonu | ✅ / ❌ | [hook / servis / DTO] |
| 4. UI / UX & Eylemler | ✅ / ❌ | [bileşen & event RPC] |
| 5. Yönetim / Giriş Formu (Döngü Kapanışı) | ✅ / ❌ | [form / ekran / kaynak] |

Matriste tek `❌` veya `⚠️ Mock` varsa kart `Yapıldı` olamaz (`YARIM` ilan edilir).


---

## 3. Kart & Gherkin Şablon Detayları
```markdown
### S1-03 · Kullanıcı test rehberi yazılsın
| alan | değer |
|---|---|
| durum | Yapıldı |
| oncelik | P1 |
| sprint | S1 |
| gherkin | docs/specs/S1-03.feature#rehber-nokta-basligi |
| kapi | python .agent/skills/musgoku/scripts/check_sprint_board.py |
| test | Kullanıcı KULLANICI_TEST_REHBERI.md açar, ilgili adımı uygular ve çıktıyı doğrular |
| risk | düşük |
```
- **Gherkin RTM Etiketi:** `@[Gereksinim ID] - SC[Sıra] : [Başlık]`. Tek davranış = tek `Scenario`. Veri toplayan özelliklerde yalnız UI toast yetmez; HTTP durum kodu, DB kaydı ve RLS koruması `Then`/`And` adımlarında yer alır.
- **Şablonlar (`.agent/templates/`):** `SPRINT_PLAN`, `KANBAN`, `RELEASE_PLAN`, `KULLANICI_TEST_REHBERI`, `PLAN` şablonları boş kopyalanmaz; gerçek proje verileriyle doldurulur.
