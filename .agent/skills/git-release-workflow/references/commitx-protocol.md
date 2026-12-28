# CommitX — Peşin Yetkili Otonom Yayın Protokolü (`/commitx`)

`git-release-workflow` skill'inin kesintisiz otonom sürüm yayını (`/commitx`, `commitle`) referansıdır.

## 5 Aşamalı Akış
1. **Birleşik Doğrulama Kapıları:** `python .agent/skills/musgoku/scripts/run_all_gates.py --self-check` çalıştır; uygulama kodu değiştiyse build + typecheck + test (`npm run build` / `npx tsc --noEmit` / `mvn clean test-compile` + `pwsh -NoProfile -File .agent/skills/musgoku/scripts/check-unused.ps1`).
   - **Zero-Bypass Kuralı:** Herhangi bir kapı `[FAIL]` dönerse commit durdurulur; "önceden vardı / diff dışı" bahanesiyle geçilemez. Yalnız kullanıcı tüm `[FAIL]` çıktısını görüp açık istisna verirse başlık `⚠️ COMMITX: İSTİSNALI SÜRÜM YAYINI (Onaylı Mevcut Bulgu)` olur.
2. **Devir Senkronu:** `KANBAN.md` (tamamlanan kart `Yapıldı`), `HANDOFF.md`, gerekirse `PROJECT_BRIEF.md`, `DB_MIGRATIONS.md`, `knowledge-base.md` (`check_kb.py`; minor rötüşte `[KB-NO-CHANGE: gerekçe]`) kapanış menüsü sunulmadan **önce** güncellenmiş olmalı. `/commitx` bu kapanışı kapsar; ayrı `"Yapıldı yapıp commitle"` seçeneği sunulmaz.
3. **SemVer:** `feat:` → MINOR, `fix:/perf:/refactor:/docs:/chore:` → PATCH, `BREAKING CHANGE` → MAJOR; `package.json`/`bin/cli.js` sürümüyle eşle.
4. **Kesintisiz Git İcrası (peşin onay sonrası ara onay sormadan):** `git add -A` → `git commit` → `git tag -a vX.Y.Z` → `git push origin HEAD --tags`.
5. **Çıktı Makbuzu:**
```markdown
### 🚀 COMMITX: OTONOM SÜRÜM YAYINI TAMAMLANDI
- **Birleşik Kapılar (`run_all_gates.py`):** ✅ [X geçti · Y kapsam dışı · 0 başarısız]
- **Commit:** `<hash>` — `<commit mesajı>`
- **Sürüm Etiketi (Tag):** `vX.Y.Z`
- **Uzak Depo (Remote):** `origin/<branch>` + `--tags` gönderildi.
```
