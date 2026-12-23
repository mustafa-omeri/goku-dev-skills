# USER_INTENT.md — skillSetWorks ("Ben Ne İstiyorum?")

> **Amaç:** Mustafa Ömeri'nin `skillSetWorks` (`goku-dev-skills`) deposundan ne beklediğini tek yerde, yaşayan ve güncellenebilir şekilde tutmak.
> **Bağlı SSOT:** Second Brain `profile/owner-intent.md` · [`PRODUCT.md`](../PRODUCT.md) · [`PROJECT_BRIEF.md`](../PROJECT_BRIEF.md)
> **Son Güncelleme:** 2026-12-23

## 1. Ana Hedef
- Tüm AI kodlama ajanları (Antigravity IDE/CLI, Claude Code, OpenCode, Cursor, Windsurf) için tek gerçek kaynak (`.agent/`) üzerinden **yalın, deterministik, kanıt-temelli** kural, skill ve doğrulama kapıları sunmak.
- Tekrar eden her ajan hatasını metin uyarısıyla değil, **önce ölçülebilir kapıyla** (test, linter, script) engellemek.
- Denetimlerin (`/verify-prd deep`, `/assure`) her koşuda rastgele yeni bulgu üretmek yerine **parmak izli defter, içerik-hash önbelleği, mercek kaydı ve nesnel yakınsama kapısıyla** sabit noktaya ulaşmasını sağlamak.
- Yeni fikir veya düzeltmelerde mevcut kalite ve çalışma disiplinini **bozmadan**, en küçük ve en temiz değişiklikle ilerlemek.

## 2. Kırmızı Çizgiler (Değişmez İlkeler)
- **Doğrulamadan "bitti" deme:** Komut/test çıktısı yoksa iddia geçersizdir.
- **Yalınlık & Token Diyeti:** Her-tur sabit bağlam (`AGENTS.md` + skill açıklamaları) düşük tutulur; detaylı şablon/örnekler `references/` altında talep üzerine okunur.
- **Sıfır-sızıntı & C8 onay kilidi:** Açık kullanıcı onayı olmadan `git commit`/`tag`/`push` veya yıkıcı silme yapılmaz. Gizli sırlar koda/rapora yazılmaz.
- **Tek kaynak & sıfır-drift:** `skillSetWorks/.agent/` tek kaynaktır; proje-özel geçici artefaktlar (ör. `.agent/plans/acceptance-contract.json`) hedef projelere dağıtılmaz.
- **Vault salt-okunur:** Kod ajanı Second Brain vault'a doğrudan yazmaz; tüm repo değişiklikleri repo içi dosyalara yazılır ve senkron ihtiyacı açıkça raporlanır.
- **Açık bulgu bırakmama:** Denetim sonunda tespit edilen ve repo içinde çözülebilir her bulgu tek tek kapatılır; çözülemeyen (harici/kullanıcı/vault) maddeler dürüstçe işaretlenir.

## 3. İstenmeyenler (Anti-Goals)
- Gereksiz teorik açıklamalar, dolgu metin, aynı kuralın bir dosya içinde 3-4 kez tekrarlanması.
- Yeni ince wrapper skill ekleyerek her-tur token bütçesini şişirmek (mevcut skill'e alias tercih edilir).
- Çalışan yapıyı bozan kör refactor veya doğrulanmamış ikincil notları bağlayıcı kural yapmak (`dogrulama: bekliyor` etiketi korunur).

## 4. Güncelleme Protokolü
- Kullanıcı yeni bir hedef, öncelik, kısıt veya memnuniyetsizlik belirttiğinde bu dosya aynı oturumda güncellenir (`Son Güncelleme` tarihi + ilgili madde).
- `PRODUCT.md` ve `PROJECT_BRIEF.md` bu dosyaya bağlı kalır; `/denetci`, `/verify-sprint`, `/verify-prd` ve `/assure` oturumlarında bu hedeflere göre sapma kontrolü yapılır.

## 5. Hold / Ignore (Bilinçli Reddedilenler)
| ID | Öneri | Karar (`HOLD`/`IGNORE`) | Gerekçe | Tarih | Yeniden değerlendirme |
|---|---|---|---|---|---|
| HOLD-001 | Ayrı ince wrapper `assure` skill'i açmak | IGNORE | Context bütçesini şişirir; `/verify-prd deep` + `/assure` alias'ı yeterli | 2026-12-23 | Skill bütçesi değişirse |
| HOLD-002 | Türetilmiş `docs/assurance/COVERAGE.md` dosyasını commit'lemek | IGNORE | Mükerrer kayıt üretir; `assurance_ledger.py render` anlık üretir | 2026-12-23 | — |

## 6. Kritik Akışlar & Risk Katmanı (Tier-1: para / veri / auth / yasal)
| Akış / Yüzey ID | Tier | Risk Gerekçesi | Dosya / Dizin Glob'ları |
|---|---|---|---|
| FLOW-DELIVERY | 1 | Hedef projelere toplu dağıtım ve koruma/sızıntı sınırı | `delivery.py`, `delivery.md` |
| FLOW-VERIFY | 1 | Doğrulama kapıları, denetim defteri ve sahte-bitti engellemesi | `.agent/skills/verify-prd/**`, `.agent/skills/verify-sprint/**` |
| FLOW-GATES | 2 | Token, kural, tasarım ve belge kapıları | `.agent/skills/musgoku/scripts/**` |
| FLOW-RULES | 2 | Ortak ajan sözleşmeleri ve yönlendirme | `.agent/AGENTS.md`, `.agent/rules/**`, `.agent/references/**` |
