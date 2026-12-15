# Feature Architect — 5D Gap Analysis & Orchestration Details

> Extracted from `feature-architect/SKILL.md` for Progressive Disclosure.

## 1. Beş Boyutlu Eksik Tespiti (5D Gap Analysis)
- **A. Stub Sayfalar & Kontroller:** "Yapım aşamasında / Coming soon" basan sayfalar veya ölü toast butonları.
- **B. Kırık & 404 Rotaları:** Menü/Link'te olup Router'da karşılığı olmayan rotalar.
- **C. Yetim Özellikler:** Frontend'e bağlanmamış backend endpoint'leri veya UI'da görünmeyen DB kolonları.
- **D. Profil, Ayarlar & Bildirimler:** Güvenlik (2FA, aktif oturumlar), bildirim matrisi, tema/dil/saat dilimi, rol/audit geçmişi.
- **E. Dashboard & Analitik:** KPI kartları, iş kuyrukları, filtreleme ve 4 UX durumu.

## 2. Mimari Zenginleştirme Kuralları (6 Kural)
1. **3-Tier Çözüm:** Seçenek 1 (Hızlı MVP) · Seçenek 2 (Endüstri Best-Practice) · Seçenek 3 (PRD Vizyoner).
2. **Veri Hazırlığı & Sessiz Mock Yasağı:** `[Veri Hazır ✅]`, `[Kısmen Hazır ⚠️]`, `[Yeni API/DB Gerekli 🔴]` etiketlenir. Backend verisi eksikse kullanıcıya Full-Stack vs tipli `*Service.ts` Mock-UI sorulur (`HANDOFF.md` §3'e `YARIM` işlenir).
3. **RBAC:** `roles` envanteri ve `AuthGuard`/`ProtectedRoute`/`@PreAuthorize`/RLS uyumu belirtilir.
4. **Tema & İskelet Eşleştirme:** [`theme-skeleton-matching.md`](./theme-skeleton-matching.md) & [`dashboard-matching.md`](./dashboard-matching.md): `themes.css` (16 tema), `get_component.py --list` (55+ bileşen), `catalog.json` (18 dashboard), Zero-CLS Skeleton kaseti.
5. **Mobil UX Kalkanı (`W3`/`W4`/`W5`):** Analiz fazında koda dokunulmaz; onay sonrası `Living Surface`, yatay kaydırmasız filtre (`flex-wrap`/`bottom-sheet`), 4 UX durumu ve modal scroll kilidi uygulanır.
6. **Güvenlik Temeli:** [`security_checker.py`](../../prelaunch-audit/scripts/security_checker.py) & `security-compliance.md` ile RBAC, Zod/Bean Validation, RLS, Argon2id/bcrypt kontrol edilir.
