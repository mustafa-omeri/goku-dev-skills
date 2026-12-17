# Cerrahi Entegrasyon Referansı: Understand-Anything (`Lum1104/Understand-Anything`)
> Scout motoru tarafından cerrahi olarak sisteme aktarılmıştır (`KISMEN_ALINABILIR`).
> Tarih: 2026-12-17
> Birincil Hedef Skill: `project-summary` · İkincil Dikişler: `verify-last`, `verify-prd`, `code-review`, `handoff-session-continuity.md`

## 1. Kapsam ve Sınır
- **Kaynak Repo:** `https://github.com/Lum1104/Understand-Anything`
- **Alınmayan Gövde:** Node >= 22 + pnpm 10 monorepo, `web-tree-sitter` WASM ve React Flow dashboard/viewer (`.agent/` içine runtime bağımlılığı sokulmaz).
- **Aktarılan 3 Cerrahi Desen:**
  1. **Disk-Tabanlı Ara Aşama & Sembol/Tamlık Doğrulaması**
  2. **`gitCommitHash` Tazelik (Freshness) & 1-Hop Diff Etki (Ripple) Kontrolü**
  3. **Worktree Ana Repo Kökü Koruması (`--git-common-dir`)**

---

## 2. Aktarılan Desenler

### Desen 1 — Disk-Tabanlı Ara Aşama & Tamlık Doğrulaması (`project-summary`, `verify-prd`)
- Çoklu dosya/modül analizlerinde alt ajan çıktıları parent context'e ham dökülmez; geçici ara klasöre (ör. `<artifact-dir>/scratch/` veya `.ua/intermediate/` benzeri gitignored ara dizin) parça parça yazılır.
- **Kayıp-Öğe / Sembol-Kaybı Kapısı:** Artımlı özetleme veya PRD/CAPABILITY_MAP güncellemesinde daha önce var olan bir modül/endpoint/sembol listeden düşüyorsa, kaynak dosyada gerçekten silindiği deterministik doğrulamayla kanıtlanmadan yayından kaldırılmaz (eksik tarama nedeniyle sessiz veri kaybı engellenir).
- Konsolidasyon başarıyla mühürlendikten sonra geçici ara dosyalar temizlenir.

### Desen 2 — Tazelik (`gitCommitHash`) & 1-Hop Diff Etki Kontrolü (`verify-last`, `code-review`)
- **Tazelik Kapısı:** Kod tabanı özeti, `CAPABILITY_MAP.md`, `PROJECT_BRIEF.md` veya `HANDOFF.md` kaynak alınırken `HEAD` / çalışma ağacı (`git status --porcelain`) ile tazelik farkı varsa bayat kaynaklardan körlemesine çıkarım yapılmaz; güncel kod doğrudan okunur ve tazelik uyarısı rapora eklenir.
- **1-Hop Etki (Ripple) Kontrolü:** Değişen her dosya veya imzası değişen her sembol için yalnızca diff satırlarına değil, onu doğrudan import eden / tüketen **1-hop komşu bileşenlere** (`git grep` / import taraması) bakılır.

### Desen 3 — Git Worktree Kök Koruması (`handoff-session-continuity.md`)
- Geçici `git worktree` içinde çalışılırken kalıcı proje hafıza/devir dosyaları (`HANDOFF.md`, `knowledge-base.md`, `PROJECT_BRIEF.md`) oturum kapanınca silinebilen ephemeral worktree içine değil, ana depo köküne yazılır:
  - `git rev-parse --git-dir` ile `git rev-parse --git-common-dir` farklıysa, `--git-common-dir` üst dizini ana repo köküdür (`UNDERSTAND_NO_WORKTREE_REDIRECT` benzeri açık istisna yoksa ana köke yönlendirilir).

---

## 3. Opsiyonel (Opt-In) Harici Araç Kullanımı
100.000+ satırlık büyük kod tabanlarında görsel bilgi grafı ve rehberli kod turu gerektiğinde `.agent/` içine gömmeden harici MCP/plugin olarak kullanılabilir:
- **Sunucu:** `understand-anything-plugin/packages/mcp/bin/understand-anything-mcp.mjs` (Node >= 22, stdio JSON-RPC, salt okunur graf sorgulama: `search`, `explain`, `diff`, `onboard`, `dashboard`).
- **Kural:** Varsayılan kapalıdır; yalnızca kullanıcı açıkça görsel kod grafı veya onboarding turu istediğinde harici kurulum önerilir.
