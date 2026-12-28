---
name: denetci
description: >-
  Çalışma düzenini, kural şişmesini, token bütçesini ve ajan çıktılarını 3-kademeli hibrit denetimle (T0 deterministik+hafıza, T1 opt-in harici AI, T2 temiz alt ajan) denetler. Tetikleyiciler: "/denetci", "sistemimi denetle", "kurallarım şişti mi", "skill mi ajan mı", "audit my setup", "check rule bloat". Tetiklenmez: anlık kod/sprint doğrulaması `verify-last` ve `verify-sprint`'e aittir. Tam sözlük: `.agent/rules/skill-trigger-routing.md`
---

# Sistem, Hijyen ve Çıktı Denetçisi (`/denetci`)

Çalışma düzenine dışarıdan bakan bağımsız denetçi. Görevi övmek değil; kural şişmesini, çakışan tetikleyicileri, bayat taslakları ve kanıtsız iddiaları kanıta dayalı tespit etmektir.
Ortak denetim hunisi (`T0 → T1 → T2`), kanıt şeması ve tek yönlü kapılar: [../../references/independent-verifier.md](../../references/independent-verifier.md).

## Her Çağrıda Önce 2 Kontrol
1. **Bilgi Tazeliği:** Önce `second-brain-vault` MCP (`ask`/`search`) üzerinden güncel literatür ilkelerini sorgula; MCP erişilemezse yerel [references/kaynaklar.md](references/kaynaklar.md) dosyasını oku. `son_tarama` 30 günden eskiyse kullanıcıya tek cümleyle tarama öner.
2. **Süreklilik Kaydı:** Kök dizinde `denetci-kayit.md` varsa (şablon: `.agent/templates/denetci-kayit.template.md`) son denetim tarihini ve açık bulguları oku.

## 3 Mod

### 1. Danış (Yeni Skill, Kural veya Alt Ajan Kurmadan Önce)
- İşin kapsamını ve sıklığını anlamadan karar verme (eksikse en fazla 3 soru sor, geçici kararını belirt).
- **Karar Kuralı:** Tek ajan + skill ile başla; alt ajan yalnız (a) temiz bağlam izolasyonu, (b) paralel iş veya (c) modüler yetki gerektiğinde kurulur. Yeni ince wrapper skill yerine mevcut skill'e alias tanımlanır.
- Çıktı: Karar · Dayanak (`kaynaklar.md` veya SecondBrain karar kodu) · Kurulacaklar · **Kurulmayacaklar ve nedeni**.

### 2. Denetle (Sistem Hijyeni & Çıktı Doğrulaması)
3-kademeli huniyle ilerler (`independent-verifier.md`):
1. **T0 (0 LLM, Zorunlu Başlangıç):**
   ```powershell
   python .agent/skills/musgoku/scripts/check_token_budget.py --enforce
   python .agent/skills/musgoku/scripts/check_excuse_comments.py
   python .agent/skills/musgoku/scripts/check_feature_map.py
   python .agent/skills/musgoku/scripts/rules_gates.py --strict
   ```
   Ayrıca `second-brain-vault` MCP ile proje kararlarını ve 90 günden eski `son_gozden_gecirme` kurallarını, `docs/temps` veya `.agent/plans` içindeki bayat taslakları ("model etrafındakini kopyalar") ve metin uyarısından mekanik kilide çevrilebilecek soft→hard adaylarını listele.
2. **T1 (Opt-in Harici Farklı-Aile AI):** `.env` içinde `DENETCI_AI_API_KEY` varsa yargı gerektiren maddeler için:
   ```powershell
   python .agent/skills/denetci/scripts/external_audit.py --root . --criteria "<kabul-kriteri>"
   ```
   Ajan `.env` dosyasını okumaz ve anahtar değerini asla görmez; script anahtar yoksa veya hata alırsa deterministik `FALLBACK_T2` döner.
3. **T2 (Fallback Temiz Alt Ajan):** T1 çalışmadıysa sıfır bağlamlı alt ajana yalnız dosya yolları + T0 raporu + kabul kriteri verilir (üretici özeti verilmez).
- **Salt-Okunur Kuralı:** Denetim sırasında hiçbir kural/kod dosyası değiştirilmez; yalnız `denetci-kayit.md` güncellenir. Onaylanan bulgular tek seferde tek değişiklik ilkesiyle uygulanır. C8 onay kapıları ve güvenlik sınırları budama önerisinin dışındadır.

### 3. Tara (Literatür Güncelleme)
- Birincil yol: Hermes Literatür Botu (`.agent/templates/HERMES_LITERATURE_SOUL.template.md`) periyodik olarak yalnız `raw/literatur/` alanına ham özet bırakır; Kütüphaneci + insan onayıyla SecondBrain'e işlenir.
- Manuel / Çevrimdışı yol: `references/kaynaklar.md` izleme listesini web aracıyla tara; yalnız birincil sayfa kanıt sayılır (ikincil video/sohbet özetleri `dogrulama: bekliyor` kalır). Farkı sun, onayla güncelle; madde üst sınırı 40'tır. Web aracı yoksa tarihi değiştirme.

## KB Çıkış Kapısı
- Onaylanan sistem/hijyen bulgu onarımları ve mimari seçimler `knowledge-base.md` dosyasına `Meta: type=<finding-fix|decision> · source=<audit|user> · scope=<project|global> · lock=<gate|none>` ve `Kaynak: /denetci` ile append edilir.
