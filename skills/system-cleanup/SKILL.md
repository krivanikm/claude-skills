---
name: uprac-pocitac
description: Celkové upratanie počítača (Linux, najmä Arch). Zistí, čo zaberá disk, a podľa rizika navrhne, čo vyčistiť – cache balíčkov (pacman/paccache, yay/paru, apt, dnf), osirelé balíčky, systémový žurnál, coredumpy, ~/.cache, kôš, cache npm/pip/uv/cargo, node_modules a venv v starých projektoch, Docker, veľké a staré súbory, Downloads, nevyriešené .pacnew a zlyhané služby. Nič nezmaže bez súhlasu, používateľské súbory len presúva do ~/ZMAZAT a na konci ukáže, koľko miesta sa uvoľnilo. Použi vždy, keď používateľ napíše „uprac počítač“, „dochádza mi miesto“, „plný disk“, „čo mi zaberá miesto“, „vyčisti systém“, „údržba systému“, „zmaž cache“, „osirelé balíčky“, „zrýchli/odľahči počítač“, aj keď nespomenie konkrétny priečinok.
---

# Uprac počítač

Cieľ: uvoľniť čo najviac miesta s čo najmenším rizikom a dať systém do poriadku. Používateľ musí vždy vedieť, čo sa stane, a nesmie prísť o nič, čo nevie získať späť. Komunikuj po slovensky a stručne, výsledky ukazuj v tabuľkách.

## 1. Analýza (len čítanie)

Spusti `scripts/analyza.sh` (relatívne k tomuto skillu). Prepínač `--hlboko` pridá vývojársky odpad v projektoch a duplikáty, ale beží dlhšie. Použi ho, keď používateľ chce dôkladné upratanie alebo bežná analýza nenájde veľa. Skript nič nemení.

Ak niečo vyzerá podozrivo veľké, preskúmaj to podrobnejšie (`du -xh --max-depth=1 <cesta> | sort -rh | head`). Zisti, čo to je, a nehádaj podľa názvu.

## 2. Návrh rozdelený podľa rizika

Ukáž jednu tabuľku: **Čo · Veľkosť · Návrh · Riziko · Treba sudo**. Riziko má tri úrovne:

**🟢 Bezpečné:** dá sa to znova stiahnuť alebo vytvoriť a nič sa nestratí.
- pacman cache: `paccache -rk2` (ponechá 2 verzie, kvôli možnosti vrátiť sa) a `paccache -ruk0` (odinštalované balíčky). Nikdy nepoužívaj `pacman -Scc`, lebo zmaže aj možnosť downgradu.
- AUR cache: `yay -Sc` / `paru -Sc` alebo vyčistenie `~/.cache/yay` a `~/.cache/paru`.
- žurnál: `journalctl --vacuum-time=4weeks` (alebo `--vacuum-size=200M`), coredumpy v `/var/lib/systemd/coredump`.
- cache nástrojov: `npm cache clean --force`, `pip cache purge`, `uv cache clean`, `go clean -modcache`, `~/.cache/thumbnails`.
- Docker: `docker image prune` (iba nepoužívané images; `-a` až po potvrdení, lebo sa budú sťahovať znova).

**🟡 Skontroluj:** zvyčajne v poriadku, ale ukáž zoznam a nechaj používateľa vybrať.
- osirelé balíčky (`pacman -Qdtq`): vypíš ich a pri známych nástrojoch (go, rustup, cmake, qemu…) upozorni, že ich používateľ mohol inštalovať zámerne, no zapísali sa ako závislosť. Odstránenie: `sudo pacman -Rns <vybrané>`. Ak má balíček zostať, `sudo pacman -D --asexplicit <balík>`.
- `node_modules`, `venv` a Rust `target` v projektoch, ktoré sa dlho nemenili (viac ako 30 dní). Dajú sa obnoviť cez `npm install` / `pip install` / `cargo build`. Aktívne projekty nechaj.
- cache prehliadačov (`~/.cache/mozilla`, `~/.cache/chromium`) a Spotify: je to bezpečné, ale prehliadač musí byť zatvorený a stránky sa načítajú pomalšie.
- kôš: vysypanie je nevratné, preto ukáž, čo v ňom je.

**🔴 Opatrne:** osobné alebo jedinečné dáta, ktoré nikdy nemaž priamo.
- veľké súbory, staré súbory v Downloads, duplikáty a zálohy (`*.img`, `*.iso`, `*.zst`…): presuň ich do `~/ZMAZAT/` (pozri krok 3) a nechaj rozhodnutie na používateľovi.
- dáta aplikácií v `~/.config` a `~/.local/share` (VM obrazy, indexy ako baloo, profily): vysvetli, čo to je, a navrhni riešenie cez samotnú aplikáciu, napríklad jej nastavenia, `balooctl` alebo odinštalovanie. Súbory nemaž ručne.

**Nikdy sa nedotýkaj:** `~/.ssh`, `~/.gnupg`, `~/.password-store`, keyringov, profilov prehliadačov (okrem cache), git repozitárov s necommitnutými zmenami, `/boot`, `/etc` (okrem nahlásenia `.pacnew`) ani súborov iných používateľov.

Uveď odhad, koľko miesta uvoľní každá skupina a koľko spolu. Potom sa opýtaj, ktoré skupiny alebo položky má vykonať (napr. „všetky 🟢 + osirelé okrem go a rustup“).

## 3. Vykonanie (iba odsúhlasené položky)

- **Pred začiatkom** si zapíš voľné miesto (`df -h / /home`).
- **Príkazy bez sudo** spúšťaj sám, postupne a s kontrolou výsledku.
- **Príkazy so sudo:** heslo nevieš zadať, preto ich nevolaj naslepo. Daj používateľovi jeden pripravený blok, ktorý spustí v tomto okne s prefixom `!` (napr. `! sudo paccache -rk2 && sudo paccache -ruk0`), alebo ho spusti, ak sudo heslo nevyžaduje (`sudo -n true`).
- **Používateľské súbory** (🔴) presúvaj cez `mv -n` do `~/ZMAZAT/<pôvodná-relatívna-cesta>`, aby bolo jasné, odkiaľ pochádzajú. Používateľ ich zmaže sám. Na súbory nikdy nepoužívaj `rm -rf`. Výnimkou sú iba regenerovateľné cache a vývojárske priečinky (`node_modules`, `venv`, `target`) z odsúhlaseného zoznamu.
- Ak niečo zlyhá, zastav sa a povedz to. Nepokračuj ďalšími krokmi naslepo.

## 4. Údržba (nahlás, sám neopravuj)

- `.pacnew` / `.pacsave`: vysvetli, že treba porovnať a zlúčiť (`pacdiff` z pacman-contrib). Pri `mirrorlist.pacnew` navrhni `reflector`.
- Zlyhané služby: ukáž `systemctl status <služba>` a navrhni ďalší krok.
- Ak je disk zaplnený nad 90 %, upozorni na to hneď na začiatku.

## 5. Záverečná správa

Zapíš `~/uprac-pocitac-<YYYY-MM-DD>.md`:
- voľné miesto pred a po,
- tabuľku **Akcia · Uvoľnené · Vratné?** (napr. „paccache -rk2 · 2,6 GB · áno, balíky sa dajú stiahnuť znova“),
- čo leží v `~/ZMAZAT/` a odkiaľ to pochádza,
- čo zostalo na rozhodnutie používateľa (🔴 položky, `.pacnew`).

V odpovedi uveď len krátky súhrn: koľko miesta sa uvoľnilo, čo čaká v `~/ZMAZAT/` a čo ešte treba urobiť ručne.
