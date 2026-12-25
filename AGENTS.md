# AGENTS.md — AI Kod Geliştirme Ajanı Anayasası

Bu dosya, bu repoda çalışan AI kod geliştirme ajanları (Antigravity, Claude Code, Cursor, Windsurf) için bağlayıcıdır.

## 1. MD Dosyalarını Yazma ve Okuma Anayasası (Ekip-Dostu MCP-First)
- **MCP Aktifken:** AI kod ajanı gerekli markdown dosyalarını (`knowledge-base.md`, `HANDOFF.md`, `KANBAN.md` vb.) günceller (yazar), ancak durum/görev/hata geçmişi sorularında bu dosyaları ham olarak okumaz.
- **Birincil (Tanımlıysa):** `PROJECT_BRIEF.md`, `HANDOFF.md` ve `KANBAN.md` içindeki canlı durum ile **Kesin Başlangıç Sırası** ortamda `second-brain-vault` MCP tanımlı ve erişilebilirse MCP üzerinden alınır.
- **Fallback (MCP Kurulu Değilse / Erişilemezse):** Ortamda lokal second-brain yoksa (ör. ekip arkadaşının Claude Code ortamı) lokal vault veya kullanıcı dizini yolu aramadan/yazdırmadan tek satır not düş (*"second-brain-vault MCP erişilemedi/kurulu değil; yerel HANDOFF.md / KANBAN.md okundu"*) ve doğrudan repo kökündeki `HANDOFF.md` / `KANBAN.md` dosyalarından devam et. Görev listelemede varsa sahip etiketine (`@kullanici` / `@ekip`) göre filtrele.

🔍 **Bilgi Edinme ve Okuma Hiyerarşisi:**
1. **Birincil Öncelik (Tanımlıysa Second Brain MCP):** **`second-brain-vault`** (`ask_decision`, `get_brief`, `get_project_state`, `search`).
2. **Yedek Okuma (Fallback):** MCP erişilemezse/kurulu değilse **`myFilesystem`** (tanımlıysa) veya doğrudan repo kökündeki `HANDOFF.md` / `KANBAN.md`.

## 2. Kişisel Konfigürasyon & Vault Kuralı
- `.mcp.json` ve `DEV_BRIEF.md` kişiye özeldir ve `.gitignore` ile repo dışında tutulur (Claude Code kökteki `.mcp.json` dosyasını otomatik okur). Paylaşılan şablon: `.mcp.json.example`.
- Aktif MCP ortamında `ask_decision("konu")`, `get_brief()`, `get_project_state("skillSetWorks")` kullanılabilir.
- Vault dosyalarına asla doğrudan yazma. Tüm hata ve kararları bu reponun `knowledge-base.md` dosyasına işle.
