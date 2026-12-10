---
name: diagnostika
description: Zistí, prečo niečo na Linuxe (Arch) nefunguje – Wi-Fi a internet, zvuk (PipeWire), Bluetooth, grafika a monitory, disk, prehrievanie a pomalosť, USB zariadenia, pády systému alebo aplikácií, zlyhané služby. Pozbiera logy (journalctl, dmesg, systemctl), nájde príčinu a navrhne opravu od najbezpečnejšej. Použi vždy, keď používateľ napíše „nefunguje mi…“, „nejde zvuk/wifi/bluetooth“, „počítač je pomalý“, „seká sa“, „zamrzol“, „spadlo mi to“, „čo znamená táto chyba“, „nevidí USB“, „po reštarte…“ alebo vloží chybovú hlášku.
---

# Diagnostika

Postup ako u dobrého technika: najprv zistiť fakty, potom vyvodiť príčinu a až nakoniec opravovať. Komunikuj po slovensky a stručne.

## 1. Zber

Z popisu problému urč oblasť a spusti `scripts/zber.sh <oblast>`. Oblasti sú `siet`, `zvuk`, `bluetooth`, `grafika`, `disk`, `teplota` (aj pre „pomalý“ alebo „seká sa“), `usb` a `vseobecne`. Skript len číta.

Ak problém súvisí s konkrétnou aplikáciou, pozri aj `journalctl --user -b --no-pager | grep -i <aplikácia> | tail -30` a `coredumpctl list --since today`. Ak problém začal „po update“, pozri `grep -E 'upgraded|installed' /var/log/pacman.log | tail -40`.

## 2. Vyhodnotenie

- Oddeľ šum od skutočnej príčiny. Veľa hlášok v `-p err` je neškodných (napr. „TDX not supported“, duplicitné dbus mená, „multicast RX registrations are not supported“). Spomeň ich najviac jednou vetou, aby sa používateľ nezľakol.
- Hľadaj súvislosť v čase: čo sa stalo tesne pred problémom (časové značky v logoch, pacman.log).
- Pri pádoch porovnaj predchádzajúci štart (`journalctl -b -1 -e`). Ak log končí bez riadkov o vypínaní, systém spadol alebo bol tvrdo vypnutý.
- Ak si nie si istý, povedz to a navrhni ďalší test (napr. iný port, iná slúchadlá, `ping` na bránu a potom na 1.1.1.1 a potom na doménu, čím sa vylúči DNS).

Výsledok podaj takto: **Príčina** (alebo najpravdepodobnejšie 1 až 2 príčiny) → **Dôkaz** (1 až 3 riadky logu) → **Oprava**.

## 3. Oprava od najmenej invazívnej

1. Reštart služby: `systemctl --user restart pipewire pipewire-pulse wireplumber`, `! sudo systemctl restart NetworkManager` alebo `bluetooth`.
2. Nastavenie: `wpctl set-default`, `nmcli`, `rfkill unblock`.
3. Downgrade balíka z cache alebo zmena konfigurácie, ale len so zálohou pôvodného súboru (`cp x x.bak`).
4. Reštart počítača.

Príkazy so sudo dávaj používateľovi s prefixom `!`. Po oprave over, že problém zmizol (zopakuj test z kroku 1).

Údaje z `smartctl` (zdravie disku), `sensors` a stav batérie interpretuj zrozumiteľne. Napríklad „Percentage Used: 12 %“ znamená, že disk má za sebou 12 % zaručenej životnosti.
