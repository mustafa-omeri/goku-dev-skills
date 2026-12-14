# Cerrahi Referans — Skill Değerlendirme Çerçevesi (5 Eksen)

> Kaynak: `NVIDIA/SkillEvaluator` (scout id 43). Ağır Python/Docker bağımlılığı alınmaz;
> doktrin ve opsiyonel statik denetim alınır.

## 5 Eksen

1. **Kalite:** İfade netliği, kapsam ve tetikleyici tutarlılığı.
2. **Güvenlik:** Tehlikeli komut, sır sızıntısı, dış API/kimlik riski.
3. **Örtüşme (Overlap):** Aynı işi yapan iki skill/ekip ve yetki çakışması.
4. **Uyumluluk:** Sözleşme (description 25-70 kelime, pozitif/negatif tetikleyici) ve
   hedef runtime uyumu.
5. **Etki:** Skill'in task sonucuna **gerçek katkısı** (skill'li vs skill'siz karşılaştırma).

## Kural (Yeni Skill Eklerken)

- Yeni skill/eklenti eklenmeden **önce** 5 eksen denetimi yapılır; örtüşme taraması
  `scout/repos.json` ve `.agent/skills/` üzerinden yürütülür.
- Statik denetimler (LLM anahtarı gerektirmez) öncelikli; LLM gerektiren ağır analiz
  opsiyoneldir.

## Opsiyonel Statik Denetim (Varsayılan Kapalı)

- `skillevaluator` paketi, istenirse opt-in olarak statik kural taraması için kullanılabilir;
  zorunlu bağımlılık **değildir**. Sıfır-runtime ilkesi korunur.
