#!/usr/bin/env bash
set -u
echo "## Arch Linux news (latest 5)"
parser='import sys, xml.etree.ElementTree as E, email.utils as U
for i in list(E.parse(sys.stdin).getroot().iter("item"))[:5]:
    d = U.parsedate_to_datetime(i.findtext("pubDate")).date()
    print(d, " ", i.findtext("title"), " ", i.findtext("link"))'
curl -fsS --max-time 10 https://archlinux.org/feeds/news/ | python3 -c "$parser" || echo "(download failed)"
echo; echo "Last system upgrade: $(grep -a 'starting full system upgrade' /var/log/pacman.log | tail -1 | cut -c2-17)"
echo; echo "## Available updates (repo)"
updates=$(checkupdates 2>/dev/null); echo "Count: $(printf '%s' "$updates" | grep -c .)"
printf '%s\n' "$updates" | grep -E '^(linux|linux-lts|linux-zen|nvidia[^ ]*|mesa|systemd|glibc|grub|pacman|python|plasma-desktop|gnome-shell|xorg-server|pipewire) ' | sed 's/^/  important: /'
command -v yay >/dev/null && { echo; echo "## AUR"; yay -Qua 2>/dev/null || true; }
echo; echo "## Status"
running=$(uname -r); installed=$(pacman -Q linux 2>/dev/null | awk '{print $2}')
echo "Running kernel: $running, installed linux package: ${installed:-?}"
df -h /var/cache/pacman/pkg | tail -1 | awk '{print "Free space for packages: "$4}'
pacnew_count=$(find /etc -name '*.pacnew' 2>/dev/null | wc -l); echo "Unresolved .pacnew: $pacnew_count"
