#!/usr/bin/env bash
# Read-only kontrola pred aktualizáciou Archu. Nič neinštaluje.
set -u
echo "## Novinky z archlinux.org (posledných 5)"
py='import sys, xml.etree.ElementTree as E, email.utils as U
for i in list(E.parse(sys.stdin).getroot().iter("item"))[:5]:
    d = U.parsedate_to_datetime(i.findtext("pubDate")).date()
    print(d, " ", i.findtext("title"), " ", i.findtext("link"))'
curl -fsS --max-time 10 https://archlinux.org/feeds/news/ | python3 -c "$py" || echo "(nepodarilo sa stiahnuť)"
echo; echo "Posledná aktualizácia systému: $(grep -a 'starting full system upgrade' /var/log/pacman.log | tail -1 | cut -c2-17)"
echo; echo "## Dostupné aktualizácie (repo)"
u=$(checkupdates 2>/dev/null); echo "Počet: $(printf '%s' "$u" | grep -c .)"
printf '%s\n' "$u" | grep -E '^(linux|linux-lts|linux-zen|nvidia[^ ]*|mesa|systemd|glibc|grub|pacman|python|plasma-desktop|gnome-shell|xorg-server|pipewire) ' | sed 's/^/  dôležité: /'
command -v yay >/dev/null && { echo; echo "## AUR"; yay -Qua 2>/dev/null || true; }
echo; echo "## Stav"
k=$(uname -r); inst=$(pacman -Q linux 2>/dev/null | awk '{print $2}')
echo "Bežiaci kernel: $k, nainštalovaný balík linux: ${inst:-?}"
df -h /var/cache/pacman/pkg | tail -1 | awk '{print "Voľné miesto pre balíčky: "$4}'
pn=$(find /etc -name '*.pacnew' 2>/dev/null | wc -l); echo "Nevyriešené .pacnew: $pn"
