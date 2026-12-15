# 24 Tasarım Fiili (Design Verbs) Yönlendirme Matrisi

> Bu dosya `.agent/rules/skill-trigger-routing.md` §G referansıdır.

| Fiil (Verb) | Kategori | Tetikleyiciler (TR / EN) | Sahip Skill & Eylem |
|---|---|---|---|
| `shape [hedef]` | Build | UX planla, kullanıcı akışı çıkar / shape UX, plan UI flow | `frontend-design` + `ui-ux-pro-max` |
| `document` | Build | tasarım sistemini belgele, DESIGN.md üret / document design | `design-system` + `brand` |
| `extract [hedef]` | Build | token çıkar, bileşeni ayır / extract tokens, extract component | `design-system` + `ui-styling` |
| `critique [hedef]` | Evaluate | tasarımı eleştir, UX critique / critique UI, review design | `ui-ux-pro-max` + `frontend-design` |
| `audit [hedef]` | Evaluate | teknik denetim, a11y, kontrast / audit a11y, technical UI audit | `ui-ux-pro-max` + `musgoku` |
| `polish [hedef]` | Refine | son cila, arayüzü parlat / polish UI, final quality pass | `frontend-design` + `ui-styling` |
| `bolder [hedef]` | Refine | daha cesur yap, güçlendir / make bolder, amplify design | `frontend-design` |
| `quieter [hedef]` | Refine | sakinleştir, gürültüyü azalt / make quieter, tone down | `frontend-design` |
| `distill [hedef]` | Refine | sadeleştir, özüne indir / distill design, strip complexity | `frontend-design` |
| `harden [hedef]` | Refine | sağlamlaştır, uç durumları bağla / harden UI, edge cases | `frontend-design` + `ui-styling` |
| `onboard [hedef]` | Refine | tur ekle, ürün turu / onboard flow, product tour | `onboarding-tour` |
| `animate [hedef]` | Enhance | animasyon ekle, hareket kat / animate UI, add motion | `frontend-design` + `ui-styling` |
| `colorize [hedef]` | Enhance | renklendir, hiyerarşik renk / colorize UI | `theme-factory` + `ui-styling` |
| `typeset [hedef]` | Enhance | tipografiyi düzelt, fontları ayarla / typeset, improve typography | `frontend-design` + `ui-ux-pro-max` |
| `layout [hedef]` | Enhance | yerleşimi düzelt, boşlukları ayarla / fix layout, spacing | `frontend-design` |
| `delight [hedef]` | Enhance | zarafet kat, tarayıcı yüzeyleri / add delight, polish details | `frontend-design` |
| `overdrive [hedef]` | Enhance | sınırları zorla, deneysel yap / overdrive, push limits | `frontend-design` + `canvas-design` |
| `clarify [hedef]` | Fix | metinleri netleştir, hata mesajı / clarify copy, fix labels | `frontend-design` |
| `adapt [hedef]` | Fix | responsive uyarla, mobilde düzelt / adapt responsive | `frontend-design` + `ui-styling` |
| `optimize [hedef]` | Fix | performansı artır, render optimize et / optimize UI | `react-best-practices` + `ui-styling` |
| `generate [n] [öğe]` | Iterate | varyasyon üret, 3 alternatif sun / generate variants | `frontend-design` + `theme-factory` |
