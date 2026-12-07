# AGENTS.md — AI Kod Geliştirme Ajanı Anayasası

Bu dosya, bu repoda çalışan AI kod geliştirme ajanları (Antigravity, Claude Code, Cursor, Windsurf) için bağlayıcıdır.

## 1. MD Dosyalarını Yazma ve Okuma Anayasası (Kesin Kural)
⛔ **YAZAR AMA OKUMAZ (Büyük Hafıza Logları & Görev Panoları):** AI kod ajanı projede gerekli markdown dosyalarını (`knowledge-base.md`, `HANDOFF.md`, `KANBAN.md` vb.) oluşturur ve günceller (yazar), ancak durum/görev/hata geçmişi sorularında bu dosyaları dosya sisteminden ham olarak okumaz!
💡 **Tek Otorite (MCP-First):** `PROJECT_BRIEF.md`, `HANDOFF.md` ve `KANBAN.md` içindeki canlı durum ile **Kesin Başlangıç Sırası** kararı oturum başlangıcında ve görev sorularında **yalnızca `second-brain-vault` MCP** üzerinden alınır (yerel okuma yalnız MCP erişilemezse açık hata beyanıyla fallback'tir).

🔍 **Bilgi Edinme ve Okuma Hiyerarşisi (Kesin Kural):**
1. **Birincil Öncelik (Second Brain MCP):** Bilgi, mimari karar, kullanıcı profili veya proje bağlamını öğrenmek istediğinizde kesinlikle **`second-brain-vault`** MCP sunucusunu kullanın (`ask_decision`, `get_brief`, `get_project_state`, `search` vb.).
2. **Yedek Okuma (Fallback - MyFileSystem MCP):** Eğer `second-brain-vault` MCP sunucusu yanıt vermiyorsa veya ulaşılamıyorsa, dosya okuma işlemini **`myFilesystem`** MCP sunucusu (`read_file`, `read_text_file`) aracılığıyla yapın.
3. **Doğrudan Ham Dosya Okuma Yasağı:** Gerekmedikçe veya MCP'ler devredeyken yerel md dosyalarını doğrudan context'e ham olarak yüklemek yasaktır.

## 2. Vault Erişimi ve Değişiklik Kuralları
Bu projede `.mcp.json` aracılığıyla **`second-brain-vault`** ve **`myFilesystem`** MCP sunucuları aktiftir:
- `ask_decision("konu")` &rarr; Global ve mimari kararları sorgulayın.
- `get_brief()` &rarr; Kullanıcı profilini ve anayasal kuralları öğrenin.
- `get_project_state("skillSetWorks")` &rarr; Vault'taki proje durumunu görün.

⛔ **Kural:** Vault dosyalarına asla doğrudan yazmayın. Tüm hata ve kararları bu reponun `knowledge-base.md` dosyasına işleyin.
