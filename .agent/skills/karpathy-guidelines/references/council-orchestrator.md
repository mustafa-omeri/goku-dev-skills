# LLM Council Orkestrasyon Protokolü (`/council`)

`karpathy-guidelines` skill'inin 3 aşamalı kör hakemlik ve 5 SDLC temas noktası referansıdır.

## 3 Aşama
1. **Körleştirilmiş Alternatifler:** 2–3 bağımsız seçeneği tarafsız etiketlerle (`Option A/B/C`) eşit derinlikte yaz; ertelenen faz kilitlerini ("şema geniş, inşa dar", `G0..G4`) aşma.
2. **Kör Hakemlik & Borda Sıralaması:**
   ```bash
   python .agent/skills/karpathy-guidelines/scripts/council_ranker.py --sample
   ```
3. **Chairman Sentezi & Kalıcı Kayıt:**
   - Plan fiziksel `.md` dosyasına (`PLAN.template.md` + `FAA AC 121-24C`) yazılır; `second-brain-vault` varsa sunum öncesi `verify_plan_completeness` çalıştırılır.
   - Kardeş proje etkisi varsa aynı dizin vs farklı dizin kuralına göre kullanıcıya açıkça kardeş proje sorusu sorulur ve `sync_sibling_handoff.py` ile kardeş `HANDOFF.md` ve süreç dosyalarına referans işlenir.
   - Kalıcı kararlar `knowledge-base.md` (gerekirse `PROJECT_BRIEF.md` ve `docs/adr/`) dosyasına yazılır; Vault'a doğrudan yazılmaz.

## 5 SDLC Temas Noktası
1. Planlama & Tasarım (`/plan`, `/council`)
2. Teknoloji & Kütüphane Seçimi (`docs/adr/`)
3. Yüksek Riskli Refactoring (`Blast Radius > 3`)
4. Çelişen Hata Hipotezleri (`diagnosing-bugs` Aşama 3)
5. Kod İnceleme İhtilafları (`code-review` / `verify-*`)

## Standart Çıktı Raporu
```markdown
### ⚖️ LLM COUNCIL: MİMARİ HAKEMLİK VE KARAR SENTEZİ
- **Karar Problemi:** [...]
- **Değerlendirilen Seçenekler:** Option A / B / C
- **Borda Hakemlik Skoru:** [...]
- **Chairman Nihai Kararı & Gerekçesi:** [...]
- **Kalıcı Kayıt:** `knowledge-base.md` / `PROJECT_BRIEF.md`
```
