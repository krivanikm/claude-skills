---
name: linux-diagnose
description: Finds out why something on Linux (Arch) does not work - Wi-Fi and internet, sound (PipeWire), Bluetooth, graphics and monitors, disk, overheating and slowness, USB devices, system or application crashes, failed services. Collects logs (journalctl, dmesg, systemctl), finds the cause and proposes a fix starting with the safest. Use whenever the user says "X does not work", "no sound/wifi/bluetooth", "my computer is slow", "it lags", "it froze", "it crashed", "what does this error mean", "USB is not detected", "after reboot..." or pastes an error message.
---

# Linux diagnose

Work like a good technician: gather facts first, infer the cause next, and only then fix. Be concise.

## 1. Collect

From the problem description pick an area and run `scripts/collect.sh <area>`. Areas are `network`, `audio`, `bluetooth`, `graphics`, `disk`, `thermal` (also for "slow" or "lags"), `usb` and `general`. The script is read-only.

If the problem relates to a specific application, also look at `journalctl --user -b --no-pager | grep -i <application> | tail -30` and `coredumpctl list --since today`. If the problem started "after an update", look at `grep -E 'upgraded|installed' /var/log/pacman.log | tail -40`.

## 2. Evaluate

- Separate noise from the real cause. Many messages in `-p err` are harmless (for example "TDX not supported", duplicate dbus names, "multicast RX registrations are not supported"). Mention them in one sentence at most so the user is not alarmed.
- Look for correlation in time: what happened right before the problem (timestamps in logs, pacman.log).
- For crashes compare with the previous boot (`journalctl -b -1 -e`). If the log ends without shutdown lines, the system crashed or was powered off hard.
- If you are unsure, say so and suggest another test (for example a different port, different headphones, `ping` to the gateway, then to 1.1.1.1, then to a domain, which rules out DNS).

Present the result like this: **Cause** (or the 1 to 2 most likely causes) -> **Evidence** (1 to 3 log lines) -> **Fix**.

## 3. Fix, least invasive first

1. Restart a service: `systemctl --user restart pipewire pipewire-pulse wireplumber`, `! sudo systemctl restart NetworkManager` or `bluetooth`.
2. Settings: `wpctl set-default`, `nmcli`, `rfkill unblock`.
3. Downgrade a package from cache or change the configuration, but only with a backup of the original file (`cp x x.bak`).
4. Reboot the computer.

Give commands that need sudo to the user with the `!` prefix. After the fix, verify that the problem is gone (repeat the test from step 1).

Interpret data from `smartctl` (disk health), `sensors` and battery state in plain language. For example "Percentage Used: 12 %" means the disk has used 12 % of its guaranteed lifetime.
