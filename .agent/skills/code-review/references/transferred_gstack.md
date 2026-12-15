# Cerrahi Referans — Yıkıcı Komut Guard'ı, Çift-Model Panel & Kanıt-PR

> Kaynak: `garrytan/gstack` (scout id 46). 5561 dosya kopyalanmaz; 3 desen alınır.

## 1. Yıkıcı Komut Guard'ı

Yıkıcı komutlar çalıştırılmadan önce sınıflandırılır ve **açık onay ister**:

- Geri dönüşü olmayan silme, force push, `reset --hard`, dal silme, DB drop/truncate gibi
  yıkıcı işlemler ve sır sızdıran ifşalar.
- Yıkıcı komut, kullanıcı onayı olmadan çalıştırılmaz; mümkünse güvenli alternatif önerilir.

## 2. Çift-Model Review Paneli

- Kritik diff'ler tek okuma yerine **iki bağımsız perspektifle** taranır.
- Panel, tek okumadan daha çok bloklayıcı bug yakalar; maliyet artar → yalnız **yüksek riskte**
  kullanılır.

## 3. Kanıt Taşıyan PR

- PR, "ne kontrol edildi" kanıtını taşır: testler, review paneli sonucu ve kapsam.

## 4. Ölç ve İşe Yaramayanı Sil

- Skill'ler ölçülür; kazanç göstermeyen skill silinir (zero-bloat).

## Bizim Uygulamamız

- `code-review` planına guard adımı ve "PR kanıt bloğu" eklenir; `security-audit` ve
  `git-release-workflow` ile bağlanır.

## 5. Onay Sonrası Tamamlanma Disiplini (`ETHOS.md` / "Boil the Ocean" Cerrahi Süzgeci)

- **Reddedilen Ham Kısımlar:** `gstack` `ETHOS.md` içindeki *"plan yerine doğrudan bitmiş ürün ver"* ve kontrolsüz *"okyanusu kaynat"* emirleri **alınmaz**; bunlar `development-workflow.md` Adım 2.1 (*Plan-Before-Code*), `karpathy-guidelines` §2–3 (*Simplicity First / Surgical Changes*) ve `PO` fazlı PRD kilidi (`G0..G4`) ile çelişir.
- **Alınan 2 Cerrahi İlke (Yalnız Onaylı Kapsam İçi):**
  1. **Tembel Erteleme Yasağı (Anti-Lazy-Deferral):** Onaylı dilimde 5 dakikalık açık uç bırakılmaz; test ve dokümantasyonuyla tam kapatılır.
  2. **Workaround Yerine Kalıcı Çözüm:** Gerçek çözüm erişilebilirken geçici yama sunulmaz; zorunlu tavan yalnız `// shortcut: <tavan>, <tetikleyici>` ile kayıtlanır.
- **Uygulama Yüzeyleri:** `.agent/AGENTS.md` §2.5 (hot-zone), `.agent/rules/development-workflow.md` Adım 3.11 (icra), `.agent/skills/karpathy-guidelines/SKILL.md` §4 (ilke), `scripts/sync_agy_global.py` (global plugin) ve `bin/cli.js` (`init`/`update`/`sync-opencode`).
