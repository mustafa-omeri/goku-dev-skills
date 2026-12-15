---
name: Mandatory Git Release Workflow
description: Tüm commit, etiketleme ve dağıtım işlemlerinde git-release-workflow skillinin kullanılmasını zorunlu kılar.
sinif: SUREC
son_gozden_gecirme: 2026-12-15
---

# ⛔ KESİN KURAL: Tüm Commit İşlemlerinde git-release-workflow Kullanılır

1. **İstisnasız skill kullanımı.** Projedeki her commit ve sürümleme işlemi
   `.agent\skills\git-release-workflow\SKILL.md` adımlarına uygun yürütülür.
   Ad hoc, tek başına `git commit` çalıştırılmaz.
2. **Semantik etiketleme.** En son tag okunur ve bir sonraki semantik sürüme
   artırılır (`vX.Y.Z` → `vX.Y.Z+1`). Analiz kök nedeni belgeliyorsa `+1` yerine
   gerçek artış (minor/major) yapılır.
3. **Önce onay ve zorunlu teklif.** Değişiklikler ve önerilen mesaj kullanıcıya sunulur; açık onay
   alınmadan commit ve tag adımlarına geçilmez
   (bkz. `no-unauthorized-commit.md`).
   ⛔ **Commit Teklifini Atlama Yasağı:** Ajan, yapılan iş veya defect çözümü bittiğinde
   çalışma ağacında değişiklik varsa (`git status --short`), commit konusunu atlayamaz;
   mutlaka önerilen mesaj, semantik tag ve test adımlarını sunarak kullanıcıya
   "Commit/Push işlemini başlatayım mı?" teklifini götürmek zorundadır.
4. **Uzak depo senkronu.** Commit sonrası hem aktif dal (`git push origin HEAD`)
   hem yeni tag'ler (`git push --tags`) gönderilir.
5. **Kesintisizlik.** Onay sonrası tüm pipeline tek seferde yürütülür; ara
   komut onayı istenmez.
6. ⛔ **Kapsam-Duyarlı Doğrulama (Gereksiz Build/Test Yasağı):** Commit öncesinde
   yalnızca `.agent/**`, `*.md`, `docs/**` veya `.gitignore` değiştiğinde
   uygulama derleme (`build`), tip (`typecheck`) veya birim/e2e testlerini
   koşturmak **YASAKTIR (ATLANIR)**. Kaynak kod değişmemiştir; test çalıştırmak
   gereksiz zaman ve token israfıdır. Yalnızca `src/`, `package.json`, `pom.xml` gibi
   uygulama kodu değiştiğinde derleme ve testler zorunludur.
   ⚠️ **Kapsam-Duyarlılık ≠ Kapı Atlama:** Bu madde yalnızca ağır derleme/test
   komutlarının gereksiz çalıştırılmasını önler; `run_all_gates.py` çalıştırıldığında
   herhangi bir kapı (`[FAIL]`) kırmızı dönerse *"değişiklik diff dışında / önceden var /
   false-positive"* gerekçesiyle tek taraflı commit/push **yapılamaz**. Önce kök neden
   (kod/CSS veya kapı scripti) düzeltilir ya da kullanıcıdan açık istisna onayı alınır.

## Adım özeti

1. `git status` — değişiklik yoksa dur ve bildir.
2. `git tag -l` — en son semantik tag'ı bul, sonraki sürümü hesapla.
3. `git add .`
4. Dosya listesi + önerilen mesaj + önerilen tag + kullanıcının bizzat gözüyle test edeceği adımları (`docs/KULLANICI_TEST_REHBERI.md`, minor rötüş ise geçerli mevcut senaryoyu) kullanıcıya göster, onay al.
   💡 **İstisna (`commitx`, `commitle`):** Kullanıcı doğrudan `commitx` veya `commitle` yazdığında bu adım peşinen onaylanmıştır; ara onay sorulmaz, doğrudan Adım 5, 6 ve 7 kesintisiz tamamlanır ve bilgiler nihai raporda sunulur.
5. `git commit -m "<mesaj>"`
6. `git tag <yeni_tag>`
7. `git push origin HEAD` ve `git push --tags`

## Dikkat

- PowerShell'de `&&` zincirlemesi çalışmayabilir; komutları sırayla çalıştır.
- Push hatasında otomatik pull/merge yapma; hata çıktısını kullanıcıya göster.
- Force push (`--force`, `--force-with-lease`) asla kullanılmaz.

---

## Proje Bazlı Ek Kurallar

> ⛔ **Kural Ekleme ve Mükerrerlik İlkesi:**
> 1. Yukarıdaki global kurallar projeler arası standarttır ve değiştirilmez.
> 2. Projeye özgü bir git sürüm kuralı gerekirse (ör. özel tag formatı, özel remote adı), önce yukarıdaki global kurallarla mükerrerlik denetimi yapılır.
> 3. Yeni kural yalnızca bu başlığın altına `### <Kural Başlığı>` olarak eklenir.

### Bu Proje İçin Ek Kurallar

### Scout ve Özel Araçlar Yerel Kalmalıdır (.gitignore Önceliği)
- `.gitignore` dosyası git operasyonlarında birincil ve bağlayıcı kılavuzdur.
- `scout/` aracı ve altındaki tüm dosyalar (`scout/**`, planlar, katalog, sunucu, testler, `repos.json`), `temp/`, `scratch/`, `tests/*scout*` yalnızca yerel çalışma amaçlıdır ve `.gitignore` gereği repoya dahil edilmez.
- Ajan asla `git add -f` ile gitignore edilmiş scout dosyalarını zorla stage etmez; `scout/` dosyaları git index'inde tutulmaz, commit veya push döngüsüne sokulmaz.
- Scout işlemleri tamamen yerel (local-only) olarak yürütülür.