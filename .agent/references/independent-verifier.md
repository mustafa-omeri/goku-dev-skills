# Bağımsız Hibrit Denetçi Protokolü (`independent-verifier`)

> Ortak denetim sözleşmesi: `verify-last`, `verify-sprint`, `verify-prd`, `smoke-test`, `review-prd`, `code-review` ve `denetci`.
> İlke: **Ters Piramit** (Lauren Tan, *All Code Is Slop*) — önce deterministik kilit ve 0-LLM hafıza, sonra izole yargı. Ara araç çağrılarında değil yalnız **teslim noktasında** çalışır.

## 1. 3-Kademeli Hibrit Denetim Hunisi (`T0 → T1 → T2`)

| Kademe | Maliyet | Ne Yapar | Ne Zaman Durur / Geçer |
|---|---|---|---|
| **T0 — Deterministik & SecondBrain (0 LLM)** | `$0` · `<2s` | `run_all_gates.py --self-check`, `check_excuse_comments.py`, `check_token_budget.py`, `check_feature_map.py`, birim testler + `second-brain-vault` MCP (`ask_decision`, `get_test_advisory`, `review_test_cases`, `verify_plan_completeness`, `consult_owner_twin`). | Kesin `[FAIL]` varsa LLM açmadan üreticiye somut düzeltme listesi döner. |
| **T1 — Opt-in Harici Farklı-Aile AI** | Opt-in (`<=12 KB` diff) | `.env` içinde `DENETCI_AI_API_KEY` varsa `.agent/skills/denetci/scripts/external_audit.py` (pure stdlib `urllib.request`, secret/PII redacted) yalnız T0 sonrası yargı gerektiren maddeleri denetler. **Kod ajanı anahtar değerini asla görmez/loglamaz.** | Anahtar yoksa veya `401`/`429`/timeout olursa sessizce `FALLBACK_T2` döner. |
| **T2 — Temiz Bağlamlı Alt Ajan (Fallback)** | Standart alt ajan | `invoke_subagent` ile sıfır bağlamlı alt ajan (mümkünse üreticiden farklı katman). **YALNIZ VER:** dosya/diff yolları, T0 raporu, kabul kriteri (Gherkin), bu dosyanın yolu. **VERME:** üreticinin özeti, "bence tamam", beklenen sonuç. | Alt ajan aracı yoksa kendin denetle ve raporda `"izolasyon yok"` yaz. |

### Sahte Alıntı ve Döngü Koruyucuları
- Alt ajanın/T1'in alıntıladığı en az **2 satırı** dosyada doğrula.
- Düzelt → yeniden denet döngüsü en fazla **2 tur** sürer; 2 tur sonunda çözülmeyen bulgular kaybolmaz, `docs/assurance/ledger.json` içinde `OPEN` olarak kalır ve kullanıcıya raporlanır.

## 2. Kanıt Paketi Şeması (Proof-of-Work)

Her "bitti" iddiası aşağıdaki kanıt türlerinden en az birini taşımalıdır:

| Tür | Zorunlu Alan |
|---|---|
| `komut` | çalıştırılan komut + exit kodu + çıktının son 20 satırı |
| `ui` | tarayıcı ekran görüntüsü yolu (`chrome-devtools-mcp`) + `FEATURE_MAP.md` rota ID'si |
| `test` | test adı + `PASS`/`FAIL` sayısı |
| `kaynak` | birincil URL + erişim tarihi |

Kanıtı olmayan madde **`[KANITSIZ]`** işaretlenir ve genel hüküm `YARIM` olur (`AGENTS.md` §2.4).

## 3. Tek Yönlü Kapılar (İnsan Onayı Kilidi)
Geri dönüşü kolay (iki yönlü) işlerde insanı bekletme. Yalnız şu tek yönlü kapılarda insan onayı zorunludur:
- `git commit` / `tag` / `push` (`no-unauthorized-commit.md`)
- Üretim dağıtımı (`deploy`), `delivery.py` gerçek koşusu
- Veritabanı `DROP`/`TRUNCATE`/veri silme (`accidental-data-loss-prevention`)
- Dış servislere toplu mesaj/ödeme gönderimi
- Kural/skill silme veya `vX` mimari kararını tersine çevirme

## 4. Standart Denetim Raporu (Özet `<= 7`, Tam Liste Defterde)
> Ekran özeti en fazla 7 bulgu gösterir; **tüm** bulgular kırpılmadan `docs/assurance/ledger.json` defterine yazılır (`Toplam: N · Gösterilen: <=7 · Defter: docs/assurance/ledger.json` satırı eklenir).

```markdown
Denetim: <kapsam> · <tarih> · kademe: <T0 | T0+T1 | T0+T2>

Genel durum: <PASS | YARIM | FAIL — tek cümle>

Özet Bulgular (en fazla 7, etkisi büyük olan önce; tam liste defterde):
1. [KOD/KANITSIZ] <dosya:satır> → <somut öneri> · <beklenen etki>

Toplam: <N> · Gösterilen: <M> · Defter: docs/assurance/ledger.json
Kanıt tablosu: <komut/test/ui kanıtları>
Yerinde olanlar: <kısa liste>
Eksik korumalar: <varsa eksik tek yönlü kapı veya sınır>
Düzeltme listesi (üreticiye tek seferlik komutlar):
- <madde 1>
```
