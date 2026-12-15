# FEATURE_MAP — Proje Yüzey & Kullanım Haritası

> **Amaç:** Ajanın koda bakıp tahmin yürütmeden gerçek bir kullanıcı/istemci gibi nereye tıklayacağını, hangi API ucunu veya CLI komutunu çalıştıracağını bilmesini sağlar.
> **Tüketiciler:** `smoke-test`, `verify-sprint`, `verify-prd`, `test-spec-generator` (`test_spec_scanner.py`) ve `seo-growth`.
> **Kural:** Yalnızca projenizin tipine uyan bölümleri doldurun; kullanılmayan bölümü `Kapsam dışı` bırakın.

## Proje Tipi & Çalışma Ortamı
- **Tip:** `[UI | API | Full-Stack | CLI]`
- **Yerel URL / Giriş Komutu:** `http://localhost:5173` · `http://localhost:8080` · `python cli.py`
- **Test Kullanıcıları (Seed):** `admin@example.test` (ADMIN) · `user@example.test` (USER) *(gerçek şifre/gizli anahtar buraya yazılmaz)*

## 1. UI Yüzeyleri (Frontend / Full-Stack)
| ID | Rota | Ana Aksiyonlar / Butonlar | Rol | Beklenen Görünür Sonuç |
|---|---|---|---|---|
| FM-UI-01 | `/login` | E-posta, şifre, "Giriş Yap" | anon | `/dashboard` yönlenir, kullanıcı adı görünür |
| FM-UI-02 | `/dashboard` | Filtre, "Yeni Ekle" modalı | user | Zero-CLS skeleton → liste yenilenir |

## 2. API Uç Noktaları (Backend / Full-Stack)
| ID | Endpoint (`METHOD /path`) | Rol / Auth | İstek / Yanıt Sözleşmesi |
|---|---|---|---|
| FM-API-01 | `POST /api/auth/login` | anon | `200 OK` + session/token · hatalı şifrede `401` |
| FM-API-02 | `GET /api/items` | user | `200 OK` + sayfalı liste (`limit <= 100`) |

## 3. CLI / Otomasyon Komutları (CLI / Tooling / Library)
| ID | Komut | Girdi / Ön Koşul | Beklenen Çıktı & Exit Kodu |
|---|---|---|---|
| FM-CLI-01 | `python tool.py --verify` | Geçerli config | `exit 0` + `[OK]` özeti |
