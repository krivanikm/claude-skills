---
name: stav-projektov
description: Ranný prehľad všetkých git repozitárov naraz (predvolene ~/Projects a ~/GitHub, dajú sa pridať ďalšie priečinky). Ukáže necommitnuté zmeny, nepushnuté commity, zaostávanie za remote, repozitáre bez remote a staré vetvy, pomôže všetko commitnúť a pushnúť s rozumnými commit správami. Použi, keď používateľ napíše „stav projektov“, „čo mám necommitnuté“, „pushni všetko“, „zabudol som niečo pushnúť?“, „commitni to“, „čo som robil naposledy“, „pred odchodom zo školy/z domu“, alebo chce prehľad svojich repozitárov.
---

# Stav projektov

Cieľ: aby žiadna práca nezostala len na jednom počítači a aby bolo jasné, kde čo rozrobené. Komunikuj po slovensky a stručne.

## 1. Prehľad

Spusti `scripts/stav.sh`. Ak používateľ spomenie iné priečinky, pridaj ich ako argumenty. Ak treba aktuálne čísla v stĺpci ZA, najprv spusti `git fetch --all -q` v repozitároch s remote (paralelne, napr. `xargs -P8`). Fetch nič nemení, len stiahne informácie.

Výsledok zhrň, nevypisuj celú tabuľku. Ukáž len repozitáre, ktoré potrebujú pozornosť, zoradené podľa naliehavosti:
1. **nepushnuté commity**, ktoré existujú len na tomto disku,
2. **necommitnuté zmeny** (pri každom 1 riadok: ktoré súbory, `git status -s | head`),
3. **zaostávanie za remote**, ktoré treba stiahnuť (`pull`) skôr, ako sa začne pracovať,
4. **bez remote**: navrhni `gh repo create --private --source . --push`, ak ide o vlastný projekt.

Čisté repozitáre zhrň jedným číslom („ďalších 8 je v poriadku“).

## 2. Commit a push (len na požiadanie)

Pre každý repozitár, ktorý používateľ vyberie:
- `git diff --stat` a `git diff` (pri veľkom diffe stačia zmenené časti), aby si pochopil, čo sa zmenilo.
- Nikdy necommituj tajné údaje: `.env`, `*.key`, `*-keys.sh`, tokeny ani heslá v kóde. Ak ich nájdeš, zastav a navrhni `.gitignore`. Necommituj ani `node_modules`, `venv` alebo build výstupy.
- Commit správu píš v jazyku predchádzajúcich commitov v repozitári (`git log --oneline -5`): krátky popis toho, *čo* sa zmenilo, nie „update“.
- Pred `push` skontroluj, či vetva nezaostáva. Ak áno, `git pull --rebase` a pri konflikte zastav a ukáž ho.
- Nikdy nepoužívaj `push --force`, `reset --hard` ani `clean -fd` bez výslovnej žiadosti.

## 3. „Čo som robil naposledy“

`git log --since='7 days ago' --author="$(git config user.email)" --format='%cs %s'` cez všetky repozitáre, zoskupené podľa projektu. Hodí sa ako podklad k týždennému reportu alebo do školy.
