---
name: smerovac
description: Smerovanie úloh medzi workerov — auto-worker (sám vyberie), opencode-worker (OpenCode, zadarmo modely Zen), antigravity-worker (Google agy, Gemini 4 Hydrogen), copilot-worker (GitHub Copilot CLI), sonnet-worker, haiku-worker a hlavný Opus. Ukáže zostávajúce kredity a posledné behy, rozdelí prácu na časti, vyberie workera aj level/model, pošle úlohy paralelne a overí výsledok. Použi pred každou netriviálnou implementáciou a vždy, keď používateľ napíše „kredity“, „koľko mám kreditov“, „stav workerov“, „čo robia workeri“, „daj to copilotovi/antigravity/opencode/sonnetu/haiku“, „rozdeľ to medzi workerov“, „kto to má robiť“, „smerovač“ alebo „/smerovac“.
---

# Smerovač workerov

Komunikuj po slovensky a stručne. Cieľ: čo najmenej Claude usage, práca rozdelená medzi externých workerov, kvalita overená hlavným modelom.

## Stav a kredity
- `ai-kredity` — Copilot kredity, Antigravity týždenná kvóta, OpenCode (bez kreditov), posledné behy a súčty za mesiac. `--refresh` obíde 10-min cache, `ai-kredity 30` ukáže 30 behov, `--short` jeden riadok.
- Claude usage sa skriptom zistiť nedá → povedz používateľovi `/usage`.
- Logy: `~/.cache/ai-workers/logs/`, prehľad behov: `~/.cache/ai-workers/runs.tsv`.

Keď ide používateľ len o stav, spusti `ai-kredity` a výstup ukáž, nič iné.

## Postup pri úlohe
1. **Rozdeľ** úlohu na nezávislé časti s jasným vlastníctvom súborov (jeden súbor = jeden worker). Ak časti zdieľajú rozhranie (názvy CSS tried, API, typy), napíš ho do zadania každej časti.
2. **Priraď** každej časti workera a level podľa tabuľky. Externých uprednostni pred Claude workermi.
3. **Priprav git**: externí workeri len v git repozitári s čistým stavom. Ak nie je git, `git init` + `.gitignore` + úvodný commit (lokálne, vratné) a povedz to jednou vetou.
4. **Spusti paralelne** v jednom kroku (Agent tool, každý s vlastným zadaním). Používateľovi jeden riadok: kto dostal čo.
5. **Over**: `git diff --stat`, build/testy, pri webe screenshot (chromium --headless). Skontroluj v `runs.tsv` alebo podľa riadku `<<< `, že úlohu naozaj spravil externý worker — ak chýba, robil to Haiku sám, a povedz to.
6. Zlý výsledok neopakuj naslepo — oprav cez sonnet-worker alebo sám. Commit (bez Claude attribution).
7. Na konci krátka tabuľka: worker, model, úloha, výsledok, čas/kredity.

## Ako určiť náročnosť
Pýtaj sa: koľko súborov, aká logika, aké jasné je zadanie, či treba kontext tejto session.
- **low**: výsledok sa dá opísať v 3 vetách, žiadne rozhodovanie, chyba sa ľahko odhalí (HTML sekcia podľa vzoru, config, .gitignore, preklad, premenovanie, CRUD boilerplate).
- **medium**: jasné zadanie, 1–3 súbory, bežná logika (celá stránka, CSS téma, CLI skript, modul s testami).
- **high**: viac súborov naraz, algoritmy, stav/konkurencia, integrácia API, väčší refaktor — ale zadanie je stále jasné.
- **Opus sám**: zadanie nejasné, treba vybrať architektúru, neznáma príčina chyby, review, bezpečnosť.
- Pri pochybnosti o úroveň vyššie; ak výsledok nesedí, ďalší pokus o úroveň vyššie alebo sonnet-worker.
- Nedeleguj: mentoring/učenie (SOČ, OI príprava), kde kód píše používateľ; 1–2 tool cally.

## Orchestrátor ai-orch (predvolený spôsob pre 2+ úlohy)
Keď sa práca dá rozdeliť na 2 a viac častí (alebo má jedna časť jasný `verify`), nepoužívaj Agent tool s wrappermi — napíš plán a spusti `ai-orch`. Šetrí Claude tokeny (žiadni Haiku prostredníci), stráži súbory, overuje a sám opakuje.

1. Repo musí byť git s čistým stavom (inak `git init` / commit). Ak je zdieľané rozhranie, najprv ho zapíš do súboru v repe (CONTRACT.md / SPEC.md) a commitni.
2. Plán zapíš do `<repo>/.ai-orch/plan.toml` (adresár je ignorovaný, `repo = ".."`):
   ```toml
   repo = ".."
   rules = "jazyk, knižnice, štýl; u používateľa vždy: žiadne komentáre v kóde"
   context = ["CONTRACT.md"]
   final_verify = "python -m pytest -q"
   [limits]
   agy = 2
   [[task]]
   id = "combat"
   worker = "agy"          # auto|opencode|agy|copilot (podľa tabuľky nižšie)
   level = "high"          # low|medium|high|xhigh
   files = ["rpg/combat.py"]   # glob vzory, ktoré smie meniť; paralelné úlohy sa nesmú prekrývať
   after = []              # závislosti (beží až po ich zlúčení)
   prompt = """čo presne urobiť"""
   verify = "príkaz, ktorý musí prejsť"   # vždy daj, ak sa dá — bez neho niet spätnej väzby
   tests = ["tests/test_combat.py"]   # test-first: testy napíše a commitne Opus PRED behom; worker ich nesmie meniť (zmeny sa vrátia)
   review = "sonnet"       # none|haiku|sonnet|opus — po verify skontroluje diff `claude -p`; FAIL = ďalší pokus so spätnou väzbou (dá sa aj na úrovni plánu)
   ```
   - **Kvalita ako Opus:** pri netriviálnej logike napíš kľúčové testy sám (kontrakt + príklady), commitni, daj ich do `tests`, a nastav `review = "sonnet"` (pri bezpečnosti/architektúre `opus`). Nejasné zadanie testy neodhalia — preto testy píše Opus, nie worker.
   - Vo `verify` nikdy nesymlinkuj `node_modules` (použi `npm ci --prefer-offline`).
3. `ai-orch check <plan>` (validácia, vlny, varovania; `--show-prompts` ukáže prompty).
4. **Predvolene viditeľne (používateľ chce vidieť pomenovaných workerov):** `ai-orch prepare <plan> --json` → dostaneš `run_id` a vlny. Pre každú úlohu z vlny spusti v jednom kroku Agent so `subagent_type` podľa `worker` úlohy (`opencode` → opencode-worker, `agy` → antigravity-worker, `copilot` → copilot-worker, `auto` → auto-worker), `description` = „<worker>: <čo robí>“ a promptom:
   `Režim orchestrátora. Repo: <repo>, id: <id>. Príkaz: ai-orch task .ai-orch/plan.toml --run <run_id> --id <id>`
   Ďalšiu vlnu spúšťaj, keď dobehnú jej závislosti (exit 3 = závislosti ešte nie sú hotové). Na konci `ai-orch finish <plan> --run <run_id>` (tabuľka + final_verify).
   Bez potreby viditeľnosti (dlhé nočné behy): `ai-orch run <plan>` cez Bash s `run_in_background: true`.
5. Po dobehnutí: `ai-orch status <repo>`, skontroluj `git log`/`git diff` zlúčených zmien, pri webe/hre screenshot. Zlyhané úlohy majú worktree v `.ai-orch/wt/...` — pozri diff, oprav plán/prompt a spusti úlohu znova (`ai-orch task` s tým istým run_id funguje aj pre failed úlohu), alebo to daj sonnet-workerovi. Na konci `ai-orch clean <repo>`.
- Čo robí sám: každá úloha vo vlastnom git worktree, zmeny mimo `files` zahodí, `verify` → pri zlyhaní opakuje so spätnou väzbou (2. pokus rovnako, 3. vyšší level, 4. náhradný worker podľa kvót — free opencode má prednosť, agy <15 % a copilot <20 sa preskakuje), úspech zlúči `--no-ff` do aktuálnej vetvy, závislé úlohy po zlyhaní preskočí, na konci `final_verify`. Logy: `.ai-orch/runs/<id>/state.json|report.json`.
- Commity sú len lokálne v danom repe, nič nepushuje.
- Jednu malú úlohu bez overenia stačí `ai-run <worker> --level L "..."` priamo v Bash.

## Kto čo robí

| Úloha | Worker | Level |
|---|---|---|
| hľadanie súborov/textu, sumarizácia logov, preklady, jednoduché shell veci | haiku-worker | — |
| boilerplate, mechanická zmena, premenovanie, formátovanie, jednoduchý súbor | opencode-worker (zadarmo) | low |
| bežná implementácia podľa jasného zadania (stránka, modul, skript) | antigravity-worker alebo opencode-worker (NIM Kimi, zadarmo) | medium |
| ťažšia implementácia, väčší refaktor | antigravity-worker | high |
| keď je jedno kto, alebo dochádzajú kvóty | auto-worker | podľa náročnosti |
| druhý paralelný kus mechanickej práce | copilot-worker | low/medium |
| práca nadväzuje na kontext session, treba istotu, testy, debug so známou príčinou | sonnet-worker | — |
| architektúra, návrh, rozdelenie práce, ťažký debug, review, nejasné zadanie | hlavný Opus sám | — |
| 1–2 tool cally | hlavný model sám, nedeleguj | — |

## Automatický výber modelu (ai-run)
- `ai-run <worker> --level low|medium|high|xhigh "zadanie"` — model sa nastaví sám:
  - agy: low→gemini-4-hydrogen-low, medium→medium, high→high, xhigh→xhigh
  - opencode: zadarmo Zen + NVIDIA NIM (~40 req/min). low: Zen (big-pickle → deepseek-v4.1-flash-free → …) → NIM; medium/high: NIM (kimi-k3.1-pro → minimax-m3.1-flash → nemotron-3-ultra → glm-5.3-flash) → Zen. Pri rate limite automaticky ďalší.
  - copilot: `auto` (Copilot vyberie sám)
- `ai-run auto --level L "zadanie"` vyberie workera podľa levelu a kvót, pri limite prepne na ďalšieho:
  - low: opencode → copilot → agy
  - medium: agy → opencode → copilot (šetrí copilot kredity)
  - high/xhigh: agy → copilot → opencode (NIM Kimi ako posledná záloha)
  - copilot < 20 kreditov alebo agy < 15 % sa preskakuje; exit 3 = nikto nemá kvótu → sonnet-worker.
- `--model` dávaj len keď ho používateľ určí.

## Zadanie pre externého workera
Externí workeri štartujú bez kontextu. Zadanie musí mať:
- absolútnu cestu adresára a presne ktoré súbory smie meniť (a ktoré nie),
- požiadavky a obmedzenia (jazyk, knižnice, štýl — u používateľa bez komentárov v kóde),
- zdieľané rozhranie s ostatnými workermi,
- príkaz na overenie (build/test) a čo má vrátiť (krátko).

## Spúšťanie
- Pre 2+ úlohy `ai-orch` (vyššie). Pre jednu úlohu Agent tool so `subagent_type` auto-worker / opencode-worker / antigravity-worker / copilot-worker / sonnet-worker / haiku-worker — v konverzácii je vidno, kto beží.
- Priamo bez subagenta (lacnejšie, keď mám kontext a čakám na výsledok): Bash `ai-run ...` v cieľovom adresári, dlhé behy `run_in_background`. Výstup končí riadkom `<<< worker model | čas | exit | kredity | log`.
- Používateľ môže workera určiť sám („daj to copilotovi“) — rešpektuj to.
