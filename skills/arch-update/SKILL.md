---
name: aktualizuj-system
description: Bezpečná aktualizácia Arch Linuxu. Pred aktualizáciou skontroluje novinky na archlinux.org (manuálne zásahy), zoznam aktualizácií vrátane kernelu, NVIDIA, mesa a systemd, AUR balíčky cez yay a miesto na disku. Potom pripraví príkazy, po aktualizácii vyrieši .pacnew a povie, či treba reštart. Použi vždy, keď používateľ napíše „aktualizuj“, „update“, „pacman -Syu“, „yay“, „sú nejaké aktualizácie“, „môžem aktualizovať?“, „niečo sa pokazilo po update“ alebo „treba reštart?“.
---

# Aktualizuj systém

Na Archu sa aktualizácia väčšinou nepokazí. Keď áno, dôvod býva zvyčajne v novinkách na archlinux.org, ktoré nikto nečítal. Tento skill ich teda prečíta za používateľa. Komunikuj po slovensky a stručne.

## 1. Kontrola pred aktualizáciou

Spusti `scripts/pred-aktualizaciou.sh` (len číta). Potom:
- **Novinky** novšie ako posledná aktualizácia (dátum je vo výpise) otvor cez WebFetch a over, či sa týkajú balíčkov, ktoré má používateľ nainštalované (`pacman -Q <balík>`). Ak áno, vysvetli presne, aký ručný zásah je potrebný a kedy (pred aktualizáciou alebo po nej).
- **Dôležité balíčky:** pri kerneli a NVIDIA pripomeň, že bude treba reštart. Pri `nvidia` / `nvidia-dkms` skontroluj, či sa verzia ovládača zhoduje s `nvidia-utils`.
- **AUR:** upozorni na balíčky, ktoré sa aktualizujú zriedka alebo majú nové PKGBUILD od iného maintainera. Novinka o škodlivých AUR balíčkoch je dôvod pozrieť diff (yay ho ukáže).
- Ak je na disku menej ako 5 GB voľného miesta, odporuč najprv skill `uprac-pocitac`.

Výsledok zhrň do 3 až 6 riadkov: počet balíčkov, či je potrebný ručný zásah, či bude treba reštart a odporúčanie (aktualizovať teraz alebo počkať).

## 2. Aktualizácia

Heslo pre sudo nevieš zadať a aktualizácia je interaktívna. Daj preto používateľovi príkaz, ktorý spustí v tomto okne:

```
! yay -Syu
```

(alebo `! sudo pacman -Syu`, ak nechce aktualizovať AUR). Nikdy nenavrhuj `-Sy <balík>` bez `u`, lebo vznikne čiastočná aktualizácia a rozbité knižnice.

## 3. Po aktualizácii

- `tail -60 /var/log/pacman.log`: hľadaj `warning`, `error` a nové `.pacnew`.
- `.pacnew`: pre každý ukáž `diff <súbor> <súbor>.pacnew` a navrhni zlúčenie. Pri `mirrorlist.pacnew` navrhni `! sudo reflector --country Slovakia,Czechia,Germany --protocol https --sort rate --latest 10 --save /etc/pacman.d/mirrorlist`. Na interaktívne zlúčenie slúži `! sudo DIFFPROG='nvim -d' pacdiff`.
- **Reštart:** porovnaj `uname -r` s verziou balíka `linux` (balík `7.2.14.arch1-1` zodpovedá kernelu `7.2.14-arch1-1`). Ak sa líšia, alebo sa aktualizovali systemd, glibc či NVIDIA, odporuč reštart.
- `systemctl --failed`: zlyhané služby po aktualizácii.

## Keď sa niečo pokazilo

Zisti z `pacman.log`, čo sa zmenilo, a ako prvé navrhni downgrade zo zachovanej cache: `! sudo pacman -U /var/cache/pacman/pkg/<balík>-<stará-verzia>*.pkg.tar.zst`. Ak nefunguje grafika, poraď, ako sa dostať na TTY (Ctrl+Alt+F3). Pri ďalšom hľadaní príčiny pomôže skill `diagnostika`.
