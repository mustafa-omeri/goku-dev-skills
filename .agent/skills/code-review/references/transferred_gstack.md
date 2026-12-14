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
