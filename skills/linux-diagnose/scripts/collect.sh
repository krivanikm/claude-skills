#!/usr/bin/env bash
set -u
area="${1:-general}"
section() { printf '\n### %s\n' "$1"; }
have() { command -v "$1" >/dev/null 2>&1; }
section "System"; echo "$(uname -r), uptime $(uptime -p), boot: $(uptime -s)"
section "Errors since last boot (journalctl -b -p err, last 30)"; journalctl -b -p err --no-pager -q 2>/dev/null | tail -30
section "Failed services"; systemctl --failed --no-legend 2>/dev/null; systemctl --user --failed --no-legend 2>/dev/null
case "$area" in
  network) section "Network"; have nmcli && { nmcli general; nmcli device; nmcli -t -f NAME,TYPE,DEVICE connection show --active; }
        ip -br addr; ip route | head -5; echo "DNS:"; resolvectl status 2>/dev/null | grep -E 'DNS Servers|Current DNS' | head -4
        echo "Ping 1.1.1.1:"; ping -c2 -W2 1.1.1.1 2>&1 | tail -2; echo "DNS archlinux.org:"; getent hosts archlinux.org || echo "DNS failed"
        journalctl -b -u NetworkManager --no-pager -q 2>/dev/null | grep -iE 'fail|error|deauth|timeout' | tail -15 ;;
  audio) section "Audio"; systemctl --user --no-pager -l status pipewire pipewire-pulse wireplumber 2>/dev/null | grep -E '●|Active:'
        have wpctl && wpctl status 2>/dev/null | sed -n '/Audio/,/Video/p'
        journalctl --user -b --no-pager -q -u wireplumber -u pipewire 2>/dev/null | tail -15 ;;
  bluetooth) section "Bluetooth"; systemctl is-active bluetooth; rfkill list 2>/dev/null
        have bluetoothctl && { bluetoothctl show | head -12; echo "Paired:"; bluetoothctl devices Paired 2>/dev/null; }
        journalctl -b -u bluetooth --no-pager -q | tail -15 ;;
  graphics) section "Graphics"; lspci -k 2>/dev/null | grep -A3 -E 'VGA|3D|Display'; echo "Session: ${XDG_SESSION_TYPE:-?} / ${XDG_CURRENT_DESKTOP:-?}"
        journalctl -b -k --no-pager -q | grep -iE 'drm|amdgpu|i915|nvidia|nouveau' | grep -iE 'err|fail|warn' | tail -15 ;;
  disk) section "Disks"; df -h -x tmpfs -x devtmpfs -x efivarfs; lsblk -o NAME,SIZE,FSTYPE,MOUNTPOINTS
        journalctl -b -k --no-pager -q | grep -iE 'I/O error|ext4.*error|btrfs.*error|nvme.*(error|timeout)' | tail -10
        echo "(SMART: sudo smartctl -H /dev/nvme0n1 - requires sudo)" ;;
  thermal) section "Temperatures and load"; have sensors && sensors 2>/dev/null; uptime; free -h
        echo "Top CPU:"; ps -eo pid,comm,%cpu,%mem --sort=-%cpu | head -8; echo "Top RAM:"; ps -eo pid,comm,%mem,rss --sort=-%mem | head -6 ;;
  usb) section "USB"; lsusb 2>/dev/null; journalctl -b -k --no-pager -q | grep -iE 'usb' | tail -20 ;;
  *) section "Load"; uptime; free -h; df -h / /home 2>/dev/null | uniq
     section "Kernel warnings (last 15)"; journalctl -b -k -p warning --no-pager -q | tail -15 ;;
esac
section "Previous boot - did it crash? (last lines)"; journalctl -b -1 -n 8 --no-pager -q 2>/dev/null || echo "unavailable"
