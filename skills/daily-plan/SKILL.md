---
name: denny-plan
description: Denný plán a úlohy v jednoduchých Markdown súboroch (~/Poznámky/denne/RRRR-MM-DD.md + ~/Poznámky/ulohy.md). Ráno zostaví plán dňa (prenesie nedokončené úlohy, termíny, úlohy do školy), počas dňa pridáva a odškrtáva úlohy, večer urobí krátke zhrnutie a ukáže, čo sa blíži. Použi, keď používateľ napíše „čo mám dnes“, „plán na dnes“, „ranný prehľad“, „pridaj úlohu“, „pripomeň mi“, „mám do piatku…“, „hotovo s…“, „čo sa blíži“, „zhrň mi deň“, „týždenný prehľad“, alebo len hodí úlohu či termín do chatu.
---

# Denný plán

Jednoduchý systém v čistom Markdowne, ktorý sa dá čítať aj bez Claude (v nvim, na mobile cez sync). Komunikuj po slovensky a stručne. Dátumy počítaj zo `date`, nehádaj.

## Súbory

- `~/Poznámky/ulohy.md`: všetky otvorené úlohy. Formát riadku:
  `- [ ] Text úlohy 📅 2026-11-20 #skola #matematika`
  (`📅` = termín, voliteľný; hotové úlohy: `- [x] … ✅ 2026-11-14`). Ak súbor neexistuje, vytvor ho s nadpismi `## Termíny`, `## Bez termínu` a `## Hotové`.
- `~/Poznámky/denne/RRRR-MM-DD.md`: plán a záznam daného dňa.

Úlohy upravuj cez Edit (odškrtnutie, pridanie riadku) a nikdy neprepisuj celý súbor naslepo, lebo používateľ ho môže upravovať aj ručne.

## Ráno: „čo mám dnes“

Vytvor (alebo otvor) dnešný denný súbor:

```markdown
# Piatok 13. 11. 2026

## Dnes
- [ ] … (úlohy s termínom dnes/zajtra a po termíne, najprv tie najdôležitejšie)

## Blíži sa (7 dní)
- 2026-11-18 Písomka z matematiky #skola

## Poznámky
```

Úlohy po termíne vyznač ⚠️. Ak sú k dispozícii, pripoj aj nepushnutú prácu (skill `stav-projektov`, len počet) a dôležité systémové veci (napr. 140+ aktualizácií). Nech je to max 1 obrazovka. Používateľovi odpovedz len stručným zhrnutím, nie celým súborom.

## Počas dňa

- „pridaj…“ / „mám do piatku…“: preveď relatívny termín na dátum (`date -d 'next friday' +%F`), urči tag (#skola, #projekt, #osobne) a pridaj riadok do `ulohy.md` pod správny nadpis. Potvrď jedným riadkom.
- „hotovo s…“: nájdi úlohu podľa podobnosti a odškrtni ju aj s dátumom. Ak nájdeš viac kandidátov, opýtaj sa.
- Myšlienky a poznámky zapisuj do `## Poznámky` v dnešnom súbore.
- Pripomenutie na konkrétny čas: `systemd-run --user --on-calendar='2026-11-13 18:00' notify-send 'Pripomienka' '<text>'`, potvrď čas a vypíš, ako sa dá zrušiť (`systemctl --user list-timers`).

## Večer / týždeň

„Zhrň deň“: čo sa stihlo, čo sa presúva na zajtra (bez obviňovania) a 1 riadok o tom, čo je zajtra najdôležitejšie. Zhrnutie pripíš do denného súboru. „Týždenný prehľad“: hotové úlohy za 7 dní podľa tagov a termíny na budúci týždeň.
