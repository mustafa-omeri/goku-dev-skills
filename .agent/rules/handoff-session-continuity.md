---
name: Handoff Session Continuity
description: Oturum başlangıcında MCP-First proje durumu okumasını, HANDOFF.md tek görev panosunu, sıfır-buharlaşma ve kardeş repo senkronunu tanımlar.
sinif: OLCULEBILIR
gecerlilik: Her oturum açılışında, görev bitiminde ve plan mühürlemede.
son_gozden_gecirme: 2026-12-15
kapi:
  - yigin: "Proje Yönetimi / Oturum Devri ve Görev Panosu"
    komut: "python .agent/skills/musgoku/scripts/check_handoff.py"
  - yigin: "Güvenlik / Lokal Path ve Kişisel MCP Sızıntısı"
    komut: "python .agent/skills/musgoku/scripts/check_no_local_paths.py"
---

# Oturum Köprüsü (HANDOFF)

> Detaylar (RTM ID standardı, Zero-Amnesia, kardeş repo `sync_sibling_handoff.py` ve mükerrer dosya reddi): [`references/rules/handoff-session-details.md`](../references/rules/handoff-session-details.md).

## Konum & Tek Kaynak
- `HANDOFF.md` yalnız repo kökünde yaşar; alt klasöre kopyalanmaz. `TASK.md`, `ACTIVE_TASK.md`, `TODO.md`, `TASKS.md` açılmaz.
- **Kişisel MCP İzolasyonu:** `.mcp.json` ve `DEV_BRIEF.md` kişiye özeldir ve `.gitignore` ile repo dışında tutulur (Claude Code kökteki `.mcp.json` dosyasını oturum başında otomatik okur). Ekip paylaşımı için yalnız placeholder içeren `.mcp.json.example` commit edilir.
- **Worktree Koruması:** Geçici `git worktree` içinde çalışılırken (`--git-dir != --git-common-dir`), `HANDOFF.md` / `knowledge-base.md` çıktıları silinebilir worktree yerine `--git-common-dir` ana depo köküne yazılır.

## Akış (Ekip-Dostu MCP-First)
1. **Birincil Otorite (Tanımlıysa):** Oturum başında ve *"nerede kaldık / açık işler"* sorularında ortamda kurulu ve erişilebilirse `second-brain-vault` MCP (`bootstrap`, `get_project_state(depth="full")`) çağrılır.
2. **Fallback (MCP Kurulu Değilse / Erişilemezse):** Ortamda lokal second-brain kurulu değilse (ör. ekip arkadaşının Claude Code ortamı) bunu hata gibi büyütme; lokal vault veya kullanıcı dizini yolu aramadan/yazdırmadan tek satır not düş (*"second-brain-vault MCP erişilemedi/kurulu değil; yerel HANDOFF.md / KANBAN.md okundu"*) ve doğrudan repo kökündeki `HANDOFF.md` / `KANBAN.md` üzerinden devam et. *"Bana atanan / sıradaki işleri listele"* isteklerinde varsa sahip etiketine (`@kullanici` / `@ekip`) göre filtrele. MCP aktifken yerel hafıza/görev dosyaları ham okunmaz — yalnız yazılır.
3. **Dosya Yoksa Yeniden Kur:** `git log`, `git status` ve testlerden durumu çıkarıp eksiksiz `HANDOFF.md` yaz.
4. **Güncelleme:** Her iş bittiğinde `knowledge-base.md` (dosya sonuna append; `Meta:` + `Kaynak:` — tipler: `fix`, `decision`, `override`, `finding-fix`), `HANDOFF.md` (§0 tuzaklar, §1 yapılanlar, §2 gerçek kanıt metrikleri, §3 açık işler `[DOM]-[TIP]-[NO]`, §4 kararlar — `knowledge-base.md` referansıyla) ve gerekirse `PROJECT_BRIEF.md` güncellenir. Tamamlanan iş `§3 Sıradaki` bölümünde bırakılmaz; 5 katman eksikse `YARIM` olarak işaretlenir.
5. **Plan Mühürleme, Walkthrough & Kardeş Repo:** Onaylı plan `archive_plan.py` ile `docs/plans/` altına arşivlenir, maddeler `HANDOFF.md` §3'e işlenir; yürütülen her planın `walkthrough.md` çıktısı `archive_plan.py --plan <walkthrough.md> --walkthrough --for-plan <arşivli-plan>` ile `docs/plans/<plan_stem>_walkthrough.md` olarak taşınır. Kardeş repo etkileniyorsa `sync_sibling_handoff.py` çalıştırılır (farklı dizindeyse koda dokunmadan kullanıcıya sorulur).
6. **Rapor & Onay:** `HANDOFF & KB RAPORU` basılmadan commit onayı istenmez; onaysız `git commit`/`tag`/`push` yapılmaz.

## Doğrulama Kapısı (`check_handoff.py`)
| Kod | Seviye | Anlamı |
|---|---|---|
| `E1` | Hata | Kökte yasaklı mükerrer görev dosyası (`TASK.md`/`TODO.md` vb.) |
| `E2` | Hata | `<repo-kök>/HANDOFF.md` eksik veya `< 50` karakter |
| `E3` | Hata | Uygulama kodu değiştiği halde `HANDOFF.md` güncellenmedi |
| `E4` | Hata | `HANDOFF.md` içinde doldurulmamış şablon yer tutucusu |
| `W1..W4` | Uyarı | `W1`: §3'te bitmiş satır · `W2`: UI değişti rehber yok · `W3`: onaylı plan görevleri HANDOFF'ta eksik · `W4`: sıralı plan çakışması (`plan_conflict_guard.py`) |

## Proje Bazlı Ek Kurallar

> Proje özelinde ek devir kuralı yalnız bu başlık altına eklenir.

### Bu Proje İçin Ek Kurallar
_(Henüz bu projeye özel ek bir kural tanımlanmamıştır.)_
