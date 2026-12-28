#!/usr/bin/env python3
"""Clean up an Android TV or Google TV over Wi-Fi with adb.

Original small tool. It lists installed packages, flags common ad and
recommendation bloat, shows a dry run plan first, and only disables
packages (never uninstalls) after you confirm. Everything it disables
can be restored with one command from the saved state file.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

# Packages that commonly drive ads, recommendations and tracking on TVs.
# Matched by substring so brand variants are caught too.
BLOAT_HINTS = [
    "recommendation", "sponsored", "advert", "ads.", ".ads",
    "analytics", "tracking", "telemetry", "bloat", "promo",
    "shopping", "partnercontent", "contentprovider.ads",
]

# Never touch these, whatever the hints say.
PROTECTED = [
    "android", "com.android.systemui", "com.android.settings",
    "com.android.vending", "com.google.android.gms",
    "com.google.android.gsf", "com.android.packageinstaller",
    "com.android.shell", "com.google.android.tvlauncher",
    "com.google.android.apps.tv.launcherx",
]


def classify(package):
    if any(package == p or package.startswith(p + ".") for p in PROTECTED):
        return "protected"
    low = package.lower()
    if any(hint in low for hint in BLOAT_HINTS):
        return "bloat"
    return "keep"


def plan(packages):
    return {
        "disable": [p for p in packages if classify(p) == "bloat"],
        "keep": [p for p in packages if classify(p) == "keep"],
        "protected": [p for p in packages if classify(p) == "protected"],
    }


class Adb:
    def __init__(self, target=None, runner=None):
        self.target = target
        self.runner = runner or self._run

    def _run(self, args):
        cmd = ["adb"]
        if self.target:
            cmd += ["-s", self.target]
        cmd += args
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if out.returncode != 0:
            raise RuntimeError(out.stderr.strip() or "adb failed")
        return out.stdout

    def connect(self, host):
        return self.runner(["connect", host])

    def packages(self):
        out = self.runner(["shell", "pm", "list", "packages"])
        return sorted(
            line.split(":", 1)[1].strip()
            for line in out.splitlines() if line.startswith("package:")
        )

    def disable(self, package):
        if classify(package) == "protected":
            raise ValueError(f"refusing to disable protected package {package}")
        return self.runner(["shell", "pm", "disable-user", "--user", "0", package])

    def enable(self, package):
        return self.runner(["shell", "pm", "enable", package])


def apply_plan(adb, packages, state_path, confirm=input):
    todo = plan(packages)["disable"]
    if not todo:
        print("Nothing to disable. Your TV already looks clean.")
        return []
    print("These packages will be disabled (not uninstalled):")
    for p in todo:
        print(f"  {p}")
    if confirm("Type yes to continue: ").strip().lower() != "yes":
        print("Cancelled. Nothing changed.")
        return []
    done = []
    for p in todo:
        adb.disable(p)
        done.append(p)
    Path(state_path).write_text(json.dumps({"disabled": done}, indent=2))
    print(f"Disabled {len(done)} packages. Restore any time:")
    print(f"  python3 tvclean.py restore --state {state_path}")
    return done


def restore(adb, state_path):
    data = json.loads(Path(state_path).read_text())
    for p in data.get("disabled", []):
        adb.enable(p)
        print(f"restored {p}")
    return data.get("disabled", [])


DEMO_PACKAGES = [
    "android", "com.android.systemui", "com.google.android.gms",
    "com.example.tv.recommendations", "com.example.sponsored.content",
    "com.example.analytics.tracker", "com.netflix.ninja",
    "com.google.android.youtube.tv",
]


def main(argv=None):
    ap = argparse.ArgumentParser(description="Debloat your Android TV over Wi-Fi.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("scan", "clean", "demo"):
        p = sub.add_parser(name)
        p.add_argument("--host", help="TV address like 192.168.1.20:5555")
        p.add_argument("--state", default="tvclean-state.json")
        p.add_argument("--json", action="store_true")
    p = sub.add_parser("restore")
    p.add_argument("--host")
    p.add_argument("--state", default="tvclean-state.json")
    args = ap.parse_args(argv)

    if args.cmd == "demo":
        result = plan(DEMO_PACKAGES)
        print(json.dumps(result, indent=2) if args.json else
              f"Would disable: {result['disable']}\nKeep: {result['keep']}\n"
              f"Protected, never touched: {result['protected']}")
        return 0

    adb = Adb(target=args.host)
    if args.host:
        print(adb.connect(args.host).strip())
    if args.cmd == "restore":
        restore(adb, args.state)
        return 0
    packages = adb.packages()
    if args.cmd == "scan":
        result = plan(packages)
        print(json.dumps(result, indent=2) if args.json else
              f"{len(packages)} packages. Bloat candidates: {result['disable']}")
        return 0
    apply_plan(adb, packages, args.state)
    return 0


if __name__ == "__main__":
    sys.exit(main())
