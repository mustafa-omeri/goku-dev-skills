# CLAUDE.md — Claude Code Giriş Kapısı

> Ekip-dostu ortak çalışma şablonu. Bu dosya proje köküne `CLAUDE.md` olarak kopyalanır.

## 1. Oturum Başlangıcı
1. Kök `AGENTS.md` ve `.agent/AGENTS.md` dosyalarını temel al.
2. **`second-brain-vault` MCP** yalnız bu ortamda kurulu ve erişilebilirse kullanılır (`bootstrap`, `get_project_state`). Kurulu değilse veya erişilemezse **lokal vault/kullanıcı yolu aramadan veya yazdırmadan** tek satır not düş (*"second-brain-vault MCP erişilemedi/kurulu değil; yerel HANDOFF.md / KANBAN.md okundu"*) ve doğrudan repo kökündeki `HANDOFF.md` / `KANBAN.md` dosyalarını oku (varsa lokal `DEV_BRIEF.md`).
3. *"Bana atanan / sıradaki işleri listele"* isteklerinde sahip etiketine (`@kullanici` / `@ekip`) göre filtrele.
4. Kurallar `.agent/rules/*.md`, skill'ler `.agent/skills/<ad>/SKILL.md` altındadır (yönlendirme: `.agent/rules/skill-trigger-routing.md`).

## 2. Kişisel Konfigürasyon Güvenliği (Claude Code)
- Claude Code repo kökündeki `.mcp.json` dosyasını oturum başında otomatik okur.
- Bu nedenle `.mcp.json` ve `DEV_BRIEF.md` kişiye özeldir ve `.gitignore` ile repo dışında tutulur; repoda yalnız placeholder içeren `.mcp.json.example` commit edilir.
- Commit öncesi `python .agent/skills/musgoku/scripts/check_no_local_paths.py --staged` çalıştırılabilir.
