import json
import subprocess
import sys
from pathlib import Path

import pytest

from tvclean import Adb, apply_plan, classify, plan, restore

HERE = Path(__file__).parent


def test_classify():
    assert classify("com.example.sponsored.content") == "bloat"
    assert classify("com.example.analytics.tracker") == "bloat"
    assert classify("com.netflix.ninja") == "keep"
    assert classify("com.android.systemui") == "protected"
    assert classify("android") == "protected"


def test_protected_wins_over_bloat_hint():
    assert classify("com.google.android.gms.ads") == "protected"


def test_plan_splits():
    result = plan(["android", "com.x.recommendations", "com.netflix.ninja"])
    assert result["disable"] == ["com.x.recommendations"]
    assert result["keep"] == ["com.netflix.ninja"]
    assert result["protected"] == ["android"]


class FakeAdb(Adb):
    def __init__(self):
        self.calls = []
        super().__init__(runner=self._fake)

    def _fake(self, args):
        self.calls.append(args)
        if args[:3] == ["shell", "pm", "list"]:
            return "package:com.x.recommendations\npackage:android\n"
        return "ok"


def test_packages_parsed():
    assert FakeAdb().packages() == ["android", "com.x.recommendations"]


def test_disable_refuses_protected():
    with pytest.raises(ValueError):
        FakeAdb().disable("com.android.systemui")


def test_clean_needs_yes(tmp_path):
    adb = FakeAdb()
    done = apply_plan(adb, ["com.x.recommendations"],
                      tmp_path / "s.json", confirm=lambda _: "no")
    assert done == []
    assert adb.calls == []


def test_clean_and_restore_roundtrip(tmp_path):
    adb = FakeAdb()
    state = tmp_path / "s.json"
    done = apply_plan(adb, ["com.x.recommendations", "android"],
                      state, confirm=lambda _: "yes")
    assert done == ["com.x.recommendations"]
    assert json.loads(state.read_text())["disabled"] == done
    assert restore(adb, state) == done
    assert ["shell", "pm", "enable", "com.x.recommendations"] in adb.calls


def test_cli_demo():
    out = subprocess.run([sys.executable, "tvclean.py", "demo", "--json"],
                         cwd=HERE, capture_output=True, text=True)
    assert out.returncode == 0
    data = json.loads(out.stdout)
    assert data["disable"] and "android" in data["protected"]
