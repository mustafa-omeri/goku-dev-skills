# Denetçi Kaynak Dosyası

sürüm: 2026-12-15
son_tarama: 2026-12-15
madde_üst_sınırı: 40

> Her madde `dogrulama: dogrulandi | bekliyor` etiketi taşır. **`dogrulama: bekliyor`** maddeleri birincil sayfada teyit edilene kadar bağlayıcı karar dayanağı sayılmaz; yalnızca hipotez olarak gösterilir.

## Doğrulanmış Birincil Kaynaklar

| Kod | Yayın / Erişim | Doğrulama | Kaynak |
|---|---|---|---|
| L1 | 2026 (erişim 2026-12-15) | `dogrulandi` | Lauren Tan (`@poteto`, SpaceXSI / Grokbot), *"All Code Is Slop (Except Mine)"*, AI Engineer — https://ai.engineer/talks/O_zcc6Xl12g-all-code-is-slop-except-mine |
| L2 | 2026 (erişim 2026-12-15) | `dogrulandi` | Lauren Tan (`@poteto`), *`pstack` — Verification-First Skills* (`create-verification-skill`, repo röportajı, deterministik kanıt) |
| M1 | 2026 (erişim 2026-12-15) | `dogrulandi` | Anthropic Agent Skills Progressive Disclosure (L1 metadata ≤1024 karakter, L2 `SKILL.md` ≤500 satır, L3 `references/` on-demand) |
| M2 | 2024–2026 (erişim 2026-12-15) | `dogrulandi` | LLM-as-a-Judge Self-Preference & Family Bias (Panickssery et al.) — aynı aile yanlılığı; programatik doğrulayıcılar LLM kör noktalarıyla korele değildir |
| M3 | 2026 (erişim 2026-12-15) | `dogrulandi` | Nous Research Hermes Agent (`SOUL.md` donuk kimlik, sınırlı `MEMORY.md`, `skills/`, `hermes cron` zamanlanmış akıl yürütme) |

## Doğrulanmış Çekirdek İlkeler (Bağlayıcı)

- **P1 (Ters Güven Piramidi):** Metin kuralı en zayıf katmandır; tekrar eden her hata önce deterministik kapıya (tip, linter, test, script) dönüştürülür. `[L1]`
- **P2 (Kanıt Zorunluluğu):** Komut çıktısı, test sonucu veya tarayıcı ekran görüntüsü olmadan hiçbir iş tamamlanmış sayılmaz. `[L1, L2]`
- **P3 (Yüzey Haritası — `FEATURE_MAP.md`):** Ajan tahmin yürütmek yerine proje içi haritaya bakarak gerçek kullanıcı/istemci gibi doğrular. `[L1, L2]`
- **P4 (Üreten ≠ Denetleyen & T0 Önceliği):** Önce 0-LLM deterministik + hafıza kontrolleri (T0) çalışır; yargı gerektiren maddeler temiz bağlamla (mümkünse farklı model ailesinden) denetlenir. `[L1, M2]`
- **P5 (Bahçe Hijyeni & Yama Yasağı):** Modeller etrafındaki eski/bozuk dosyaları kopyalar; bahane yorumları mekanik kapıyla reddedilir, ortam temiz tutulur. `[L1]`
- **P6 (Progressive Disclosure & Kural Diyeti):** Her turda yüklenen sabit bağlam (`AGENTS.md` + açıklamalar) minimum tutulur; detaylar `references/` altında talep üzerine okunur. `[M1]`
- **P7 (Tek Yönlü Kapılar — C8):** Geri dönüşü zor işlemler (commit/push, deploy, veri silme, kural silme) insan onay kilidinde kalır ve budama kapsamı dışındadır. `[L1]`

## Birincil Doğrulama Bekleyen İkincil Notlar (`docs/temps/makale-SpaceX-Loren.md`)

> `dogrulama: bekliyor` — Aşağıdaki maddeler ikincil sohbet notlarından aktarılmıştır; Hermes Literatür Botu veya `/denetci tara` birincil URL'lerde doğrulamadan bağlayıcı kural yapılmaz.

- **S1–S10 (`dogrulama: bekliyor`):** Tek ajan + skill vs çoklu alt ajan maliyet oranları (3–10x), zorunlu delegasyon (+%55), büyük harf vurgu (+%11), "tekrar kontrol et" ritüeli (+%23), ara-adım denetçisi (+%89), kural tek-yönlü büyüme oranı (50k oturumda 5'te 1 ekleme / 100'de 1 silme).

## İzleme Listesi (Hermes Bot & `/denetci tara`)
- https://ai.engineer/talks
- https://www.anthropic.com/research
- https://www.anthropic.com/engineering
- https://claude.com/resources/articles
- https://alignment.anthropic.com/
- https://github.com/anthropics/skills
- https://nousresearch.com/
