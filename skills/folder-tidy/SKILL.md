---
name: upratanie-priecinka
description: Uprace neporiadny priečinok bezpečne a v krokoch. Spraví inventúru súborov (overí aj ich skutočný typ, nielen príponu), zapíše STRUKTURA.md, navrhne novú štruktúru podpriečinkov s rozumnými názvami a súbory na zmazanie presunie do priečinka ZMAZAT (sám nikdy nič nemaže). Presúvať začne až po súhlase a nakoniec zapíše MAPOVANIE.md (pôvodný súbor → nové umiestnenie → čo sa stalo). Použi vždy, keď používateľ chce upratať, preusporiadať, roztriediť alebo premenovať súbory v priečinku, napr. „uprac tento priečinok“, „roztrieď súbory“, „čo tu môžem zmazať“, „navrhni štruktúru priečinkov“, „sprav poriadok v Downloads“, aj keď slovo „skill“ nepadne.
---

# Upratanie priečinka

Používateľ chce mať v priečinku poriadok, ale nechce prísť o dáta. Preto sa postupuje v krokoch, každý krok sa dá skontrolovať a nič sa nemaže. Komunikuj po slovensky a stručne.

## 1. Inventúra

```bash
find . -not -path '*/.git/*' | sort
file * | cut -c1-110
ls -la
```

- Over **skutočný typ** súborov cez `file`, nespoliehaj sa na príponu. Napríklad súbor `.pdf`, ktorý je v skutočnosti gzip, treba nahlásiť a navrhnúť mu správnu príponu (`.pdf.gz`).
- Pri HTML pozri `<title>`, pri PDF `pdfinfo`, pri textových súboroch `head`. Až potom vieš navrhnúť zmysluplný nový názov.
- Ak názvy súborov zodpovedajú systémovým súborom (napr. `/etc`, ikony, testovacie súbory balíkov), uveď to ako odhad („podľa názvov“), nie ako fakt.

Výsledok vypíš zoskupený podľa typu a zapíš ho do `STRUKTURA.md`.

## 2. Návrh (zatiaľ nič nepresúvaj)

Ukáž stromovú štruktúru navrhovaného stavu:
- tematické podpriečinky s malými písmenami a pomlčkami (`obrazky/ikony-aplikacii`, `dokumenty/html`, `konfiguracia-etc`…),
- pri premenovaní pôvodný názov ako `← stary-nazov`,
- priečinok `ZMAZAT/` a pri každom súbore v ňom krátky dôvod (duplikát, systém ho obsahuje v predvolenej podobe, nejasný pôvod…).

Do `ZMAZAT/` patrí iba to, čo sa dá ľahko obnoviť alebo nemá hodnotu. Konfiguráciu, ktorú mohol používateľ upravovať, radšej ponechaj ako zálohu. Uveď aj alternatívy, napríklad „môžem PDF rozbaliť a ponechať“. Potom sa opýtaj, či má návrh vykonať.

## 3. Vykonanie (až po súhlase)

- Používaj `mv -n`, aby si nič neprepísal, a `set -e`. Nikdy nepoužívaj `rm`: mazanie z `ZMAZAT/` si používateľ urobí sám.
- Na konci over výsledok cez `find . -type f | sort` a skontroluj, či sedí počet súborov.
- Aktualizuj `STRUKTURA.md`, aby zodpovedal novému stavu (strom).

## 4. Mapovacia tabuľka

Vytvor `MAPOVANIE.md` s dátumom v nadpise a vetou, že nič nebolo zmazané:

```markdown
| Pôvodný súbor | Nové umiestnenie | Čo sa stalo |
|---|---|---|
| `index.html` | `dokumenty/html/cups-domov.html` | presunutý + premenovaný |
| `hostname` | `ZMAZAT/hostname` | na zmazanie |
| `testfile.pdf` | `ZMAZAT/cups-testfile.pdf.gz` | na zmazanie + premenovaný (gzip, nie čisté PDF) |
```

Riadky zoraď abecedne podľa pôvodného názvu a uveď v tabuľke všetky súbory vrátane tých, ktoré zostali na mieste. V odpovedi stačí krátky súhrn počtov (presunuté / premenované / v `ZMAZAT/`).
