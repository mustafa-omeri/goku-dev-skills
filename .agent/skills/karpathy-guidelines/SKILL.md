---
name: karpathy-guidelines
description: >
  Cerrahi değişiklik, sadelik, `/caveman` nesir sıkıştırma ve 3 aşamalı LLM konseyi (`/council`) hakemliği. Tetikleyiciler: "/council", "llm council", "basitleştir", "caveman", "surface assumptions", "simplify this", "prose compression". Tetiklenmez: mimari yönlendirme `musgoku`, tasarım kararları tasarım setine aittir. Tam sözlük: .agent/rules/skill-trigger-routing.md
license: MIT
---

# Karpathy Guidelines

Behavioral guidelines to reduce common LLM coding mistakes, derived from [Andrej Karpathy's observations](https://x.com/karpathy/status/2015883857489522876) on LLM coding pitfalls and the [LLM Council](https://github.com/karpathy/llm-council) multi-agent deliberation architecture.

**Tradeoff:** These guidelines bias toward caution over speed. For trivial tasks, use judgment.

---

## 1. Think Before Coding

**Don't assume. Don't hide confusion. Surface tradeoffs.**

Before implementing:

- State your assumptions explicitly. If uncertain, ask.
- If multiple interpretations exist, present them - don't pick silently.
- If a simpler approach exists, say so. Push back when warranted.
- If something is unclear, stop. Name what's confusing. Ask.
- **Derin Sorgulama & Stres Testi (`/grill-me`):** Gereksinim gevşekse, büyük bir plan/fikir öncesi kör noktaları çıkarmak için [`references/transferred_grill_me.md`](references/transferred_grill_me.md) protokolünü (*Frontier Round Batching*, *Assumptions Ledger*, *Grillable/Ungrillable*, *Coverage Check*) uygula.

---

## 2. Simplicity First

**Minimum code that solves the problem. Nothing speculative.**

- No features beyond what was asked.
- No abstractions for single-use code.
- No "flexibility" or "configurability" that wasn't requested.
- No error handling for impossible scenarios.
- If you write 200 lines and it could be 50, rewrite it.

Ask yourself: "Would a senior engineer say this is overcomplicated?" If yes, simplify.
- **6-Basamaklı Yeniden Kullanım Merdiveni (The 6-Rung Reuse Ladder):** Kod yazmadan önce sırasıyla: 1) Var olması şart mı? -> 2) Kod tabanında zaten var mı? -> 3) Standart kütüphane / yerel platform mu? -> 4) Kurulu bağımlılık mı? -> 5) Kolay anlaşılan tek satır mı? -> 6) Minimum çalışan kod + 1 kanıt testi. (Bkz: `references/transferred_ponytail.md`).
- **Bilinçli Kısayol Sözleşmesi (`shortcut:`):** Bilinçli basitleştirmeler `// shortcut: <tavan>, <yükseltme tetikleyicisi>` ile işaretlenir; tetikleyicisiz bırakılamaz.

---

## 3. Surgical Changes

**Touch only what you must. Clean up only your own mess.**

When editing existing code:

- Don't "improve" adjacent code, comments, or formatting.
- Don't refactor things that aren't broken.
- Match existing style, even if you'd do it differently.
- If you notice unrelated dead code, mention it - don't delete it.

Before modifying shared code (Blast Radius / Pre-Edit Impact Analysis):

- Before altering any shared function, class, type, component, or DB schema, search the codebase (`grep`) for all references.
- Know who calls it before you touch it. If your change alters behavior or signature, update all callers in the same batch or preserve backward compatibility.

When your changes create orphans:

- Remove imports/variables/functions that YOUR changes made unused.
- Don't remove pre-existing dead code unless asked.

The test: Every changed line should trace directly to the user's request.

---

## 4. Goal-Driven Execution

**Define success criteria. Loop until verified.**

Transform tasks into verifiable goals:

- "Add validation" → "Write tests for invalid inputs, then make them pass"
- "Fix the bug" → "Write a test that reproduces it, then make it pass"
- "Refactor X" → "Ensure tests pass before and after"

For multi-step tasks, state a brief plan:

```
1. [Step] → verify: [check]
2. [Step] → verify: [check]
3. [Step] → verify: [check]
```

Strong success criteria let you loop independently. Weak criteria ("make it work") require constant clarification.

**Post-Approval Completeness (Planlama ≠ İcra Dengesi):**
- Planlama aşamasında §2 (*Simplicity First*) ve §3 (*Surgical Changes*) ile kapsamı daralt; ancak **onaylı kapsamın icrasında** karmaşıklık veya uzunluk bahanesiyle yarım teslim / tembel erteleme (*"kalanını sonraya bırakalım"*) yapma.
- Kalıcı çözüm erişilebilirken geçici *workaround* sunma; bilinçli bir tavan seçilmesi gerekiyorsa mutlaka §2'deki `// shortcut: <tavan>, <yükseltme tetikleyicisi>` sözleşmesini kullan (`code-review/references/transferred_gstack.md` §5).

---

## 5. Council Deliberation (3-Aşamalı Konsensüs & Kör Hakemlik)

**Karmaşık kararlarda tek model önyargısına kapılma. Anonim akran değerlendirmesi ve sentez yürüt.**

Büyük mimari tercihlerde, riskli refactoring kararlarında veya belirsiz tasarım ikilemlerinde Andrej Karpathy'nin 3 aşamalı konsey protokolü uygulanır:

1. **Stage 1 (First Opinions):** Bağımsız 2-3 alternatif çözüm üretilir (`Option A`, `Option B`, `Option C`).
2. **Stage 2 (Anonymized Peer Review & Doubt Isolation):** Çözümler harflendirilerek kimliği gizlenir (körleme); alt ajanlara kendi sonucunuzu/iddianızı (`CLAIM`) vermeden yalnızca `ARTIFACT + CONTRACT` ile inceletilip sıralanır (`FINAL RANKING:`) (`code-review/references/transferred_agent_skills.md`). Alt ajan görevlerinde model kademelendirmesi uygulanır: mekanik işler hızlı model, final inceleme ve 3+ tur takılan çözümler en yetenekli modelle yürütülür (`transferred_superpowers.md`).
3. **Stage 3 (Chairman Synthesis):** Başkan ajan, akran eleştirilerini ve konsensüs tablosunu inceleyerek çelişkileri ayıklar; en yalın ve sağlam nihai sentezi üretir.

Detaylı rehber ve prompt şablonları için:
- **Hakemlik Rehberi:** `references/llm-council-deliberation.md`
- **Sıralama ve Konsensüs Aracı:** `scripts/council_ranker.py`

```bash
# Örnek konsensüs çalışmasını çalıştır
python .agent/skills/karpathy-guidelines/scripts/council_ranker.py --sample
```

---

## 6. Action-First, `/caveman` & FAA AC 121-24C Ana Ekran Yanıt Sözleşmesi (Zero-Fluff & Prose Compression)

**Ana ekran yanıtları `/caveman` + `FAA AC 121-24C Dokümantasyon Standardı` ile üretilir: bilişsel yük sıfırlanır, teknik kesinlik %100 korunur.**

Derived from [ayghri/i-have-adhd](https://github.com/ayghri/i-have-adhd) and [juliusbrussee/caveman](https://github.com/juliusbrussee/caveman):

1. **Lead with Action:** Açılış cümlesi doğrudan yapılacak işi veya dosya/satırı belirtir; gereksiz giriş (preamble) ve özet (recap) cümleleri yasaktır.
2. **Cap Lists to 5:** Bilişsel aşırı yüklenmeyi önlemek için listeler tek seferde en fazla 5 maddeyle sınırlandırılır.
3. **Single Concrete Next Step:** Karar felcini önlemek için ucu açık sorular yerine tek bir net sonraki adım sunulur.
4. **Prose Compression (Caveman Heuristic):** Kod, tipler ve diff'ler %100 eksiksiz korunur; açıklayıcı metinler ise yüksek yoğunluklu (high-density) tutulur.

Detaylı rehberler:
- **Action-First & ADHD Formatting:** `references/action-first-communication.md`
- **Token-Efficient Prose Compression:** `references/token-efficient-communication.md`

---

## 7. Context Compression & Headroom Principles (Live-Zone & Cache Safety)

**Prompt önbelleğini (cache) koru, bağlam penceresi şişkinliğini önle, kritik hataları kayıpsız tut.**

Derived from [headroomlabs-ai/headroom](https://github.com/headroomlabs-ai/headroom):

1. **Sacred Hot Zone:** Sistem promptu, anayasal kurallar ve araç tanımları oturum içinde dinamik değiştirilmez; prompt önbellek (prompt cache) vuruş oranı tavizsiz korunur.
2. **Live-Zone Target:** Sıkıştırma geçmiş konuşmaları silerek değil, yalnızca en son araç çıktısına (`tool_result`, terminal stdout/stderr) ve kullanıcı komutuna uygulanır.
3. **Pre-Context Admission Control:** Devasa ham loglar veya komut çıktıları context'e sokulmadan önce `grep` ve satır filtreleriyle upstream'de filtrelenir.
4. **Byte-Accurate Fatal Lines:** Hata çıktıları sıkıştırılırken `FATAL`, `FAIL`, `Error:`, `Exception` ve satır numaraları karakteri karakterine korunur.
5. **Büyük Araç Çıktısı Politikası:** Eşik üzeri (ör. 8 KB) ham çıktı bağlama alınmaz; yakala-özetle-kısalt uygulanır; görüntü/doküman/ek muaf tutulur (`references/transferred_antigravity_context_mode.md`).
6. **Toplu Araç Çağrısı & Oturum Snapshot:** Arama/okuma/düzenlemeleri mümkün olduğunca tek çağrıda topla; oturum başında bir kez hafif workspace snapshot'ı al (`references/transferred_agy_fast.md`).

Detaylı rehber:
- **Context Compression & Headroom:** `references/context-compression-headroom.md`
- **LLM Council Orkestrasyon & 5 SDLC Temas Noktası (`/council`):** `references/council-orchestrator.md` · `references/llm-council-deliberation.md`
