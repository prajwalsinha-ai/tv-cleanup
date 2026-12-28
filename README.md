# tv-cleanup

Debloat your Android TV or Google TV over Wi-Fi, safely.

Modern TVs ship with ad rows, sponsored recommendations and tracking packages on the home screen. This small original tool connects with adb, lists what is installed, flags the common ad and recommendation bloat, and disables only those packages. Nothing is uninstalled, no root is needed, and one command restores everything.

Inspired by the idea behind CleanYourTV. This is a fresh, minimal implementation, not a copy.

## Before you start

1. On the TV, enable Developer options and USB or network debugging.
2. Install adb on your computer (Android platform tools).
3. Find the TV IP address in its network settings. Only clean a TV you own.

## Run it

```bash
python3 tvclean.py demo
python3 tvclean.py scan --host 192.168.1.20:5555
python3 tvclean.py clean --host 192.168.1.20:5555
python3 tvclean.py restore --host 192.168.1.20:5555
```

`scan` only reads. `clean` shows the exact list first and does nothing until you type yes. Disabled packages are saved to `tvclean-state.json`, and `restore` re-enables every one of them.

## Safety rules built in

- Disable, never uninstall, so restore always works.
- A protected list (system UI, settings, Play services, the launcher and more) is never touched, even if a name looks like bloat.
- Dry run first: `scan` and `demo` change nothing.
- Explicit confirmation before any change.

## Limits, honestly

It flags packages by name patterns for ads, recommendations, analytics and tracking. Brand bloat with innocent names will be missed, and a package you actually use could match a pattern, which is why you see the list before confirming and restore is one command. It does not install a replacement launcher; your stock home screen stays, just with the ad packages disabled. Not tested on every TV brand, so scan first and read the list.

## Tests

```bash
pip install pytest
python3 -m pytest test_tvclean.py -v
```

Tests use a fake adb, so no TV is needed to run them.

## Licence

MIT
