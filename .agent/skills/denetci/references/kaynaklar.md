# Denetçi Kaynak Dosyası

sürüm: 2026-12-23
son_tarama: 2026-12-23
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
| S1 | 2026-12-09 (erişim 2026-12-23) | `dogrulandi` | Anthropic, *"The political economy of multi-agent governance"* — https://www.anthropic.com/research/multi-agent-governance (`anthropics/multi-agent-political-economy`). Açık sahiplik kuralları teşvik/ücret mekanizmalarından üstün; kural birikimi (rule proliferation) ve bilgi kaskadları kanıtlandı. |
| S2 | 2026-12-08 (erişim 2026-12-23) | `dogrulandi` | Anthropic / claude.dev (Lance Martin), *"Unhobbling agent harnesses"* — https://claude.dev/blog/unhobbling-agent-harnesses/. Claude Code sistem promptunun >%80'i kayıpsız çıkarıldı; her araç çağrısında denetçi ~%89 maliyet artışı (0 doğruluk kazancı); `IMPORTANT`/`MUST`/`CRITICAL` gürültü etkisi; `prompt-audit`/`harness-audit`. |
| S3 | 2026-11-11 (erişim 2026-12-23) | `dogrulandi` | Anthropic Alignment, *"Worse together: How performance breaks down in multi-user multi-agent teams"* — https://alignment.anthropic.com/2026/worse-together/ (`MAMUBench`). Merkezi koordinatör, eşgüdümsüz çoklu ajan ekiplerinden tutarlı biçimde üstün. |
| S6 | 2026 (erişim 2026-12-23) | `dogrulandi` | Anthropic / claude.com, *"Building multi-agent systems: When and how to use them"* — https://claude.com/resources/articles/building-multi-agent-systems-when-and-how-to-use-them. Tek ajanla başla; çoklu ajanı yalnız bağlam kirliliği, paralel keşif veya araç/prompt çakışmasında kullan. |
| S10 | 2025-11 (erişim 2026-12-23) | `dogrulandi` | Barry Zhang & Mahesh Murag (Anthropic), *"Don't Build Agents, Build Skills Instead"*, AI Engineer. Tek genel amaçlı ajan + progressive disclosure Skill klasörleri (`SKILL.md`, script, referans). |

## Doğrulanmış Çekirdek İlkeler (Bağlayıcı)

- **P1 (Ters Güven Piramidi):** Metin kuralı en zayıf katmandır; tekrar eden her hata önce deterministik kapıya (tip, linter, test, script) dönüştürülür. `[L1]`
- **P2 (Kanıt Zorunluluğu):** Komut çıktısı, test sonucu veya tarayıcı ekran görüntüsü olmadan hiçbir iş tamamlanmış sayılmaz. `[L1, L2]`
- **P3 (Yüzey Haritası — `FEATURE_MAP.md`):** Ajan tahmin yürütmek yerine proje içi haritaya bakarak gerçek kullanıcı/istemci gibi doğrular. `[L1, L2]`
- **P4 (Üreten ≠ Denetleyen & T0 Önceliği):** Önce 0-LLM deterministik + hafıza kontrolleri (T0) çalışır; yargı gerektiren maddeler temiz bağlamla (mümkünse farklı model ailesinden) denetlenir. `[L1, M2]`
- **P5 (Bahçe Hijyeni & Yama Yasağı):** Modeller etrafındaki eski/bozuk dosyaları kopyalar; bahane yorumları mekanik kapıyla reddedilir, ortam temiz tutulur. `[L1]`
- **P6 (Progressive Disclosure & Kural Diyeti):** Her turda yüklenen sabit bağlam (`AGENTS.md` + açıklamalar) minimum tutulur; detaylar `references/` altında talep üzerine okunur. `[M1, S2, S10]`
- **P7 (Tek Yönlü Kapılar — C8):** Geri dönüşü zor işlemler (commit/push, deploy, veri silme, kural silme) insan onay kilidinde kalır ve budama kapsamı dışındadır. `[L1, S2]`
- **P8 (Tek Ajan + Açık Sahiplik):** Önce tek ajan + skill; alt ajan/ekip yalnız bağlam izolasyonu, paralel keşif veya araç çakışmasında kurulur ve tek sahip atanır. `[S1, S3, S6, S10]`

## Birincil Doğrulama Bekleyen İkincil Notlar (`docs/temps/makale-SpaceX-Loren.md`)

> `dogrulama: bekliyor` — Aşağıdaki spesifik alt kaynaklar/oranlar birincil URL'de henüz tekil olarak teyit edilmedi; bağlayıcı kural yapılmaz.

- **S4, S5, S7, S8, S9 (`dogrulama: bekliyor`):** `safely-scaling-multi-agent-teams-with-fable-5-2`, `building-agents-when-to-fold-subagents-into-your-main-agent-loop`, Claude Code `agent-teams` dokümanı, `claude-code-expertise`, `employment-at-anthropic` ve tam oran iddiaları (`+%55`, `+%11`, `+%23`, 50k oturumda `1/5` ekleme vs `1/100` silme).

## İzleme Listesi (Hermes Bot & `/denetci tara`)
- https://ai.engineer/talks
- https://www.anthropic.com/research
- https://www.anthropic.com/engineering
- https://claude.com/resources/articles
- https://alignment.anthropic.com/
- https://github.com/anthropics/skills
- https://nousresearch.com/
