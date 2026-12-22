"""Run the private known-answer check from a folder outside the repo.

The folder holds check-*.json files with an order, settings overrides and expected results. They are private and
never enter this repository. Usage, from the repo root:

    backend/.venv/bin/python scripts/private_check.py /path/to/private-checks/cutting-room-calculator

It prints each line's name and PASS or FAIL, and exits 1 on any failure or a missing folder. A PASS line prints no
value. Run in a terminal, a FAIL line also prints the expected value, the app's value and their difference (the
owner's ask, Dec 22, so a failing line can be traced). When the output is not a terminal (an agent's shell, a pipe or a
log file), those values stay hidden, so a private value does not reach a transcript or a log. This script writes no
file.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.engine.calc import calculate  # noqa: E402
from app.engine.settings import load_seed, values  # noqa: E402


def pick(result: dict, dotted: str):
    node = result
    for part in dotted.split("."):
        node = node[part]
    return node


def run_check(path: Path) -> bool:
    spec = json.loads(path.read_text(encoding="utf-8"))
    profile = load_seed()["site_profiles"][0]
    site = values(profile["settings"]) | spec["site_overrides"]
    fabrics = {"Check": spec["fabric"]}
    line = spec["line"] | {"fabric_type": "Check"}
    result = calculate(site, fabrics, [line], spec["choices"])
    ok = True
    for name, expected in spec["expected"].items():
        actual = pick(result, name)
        passed = abs(actual - expected) <= 1e-6 * max(1.0, abs(expected)) and round(actual, 2) == round(expected, 2)
        ok &= passed
        out = f"{'PASS' if passed else 'FAIL'}  {path.name}  {name}"
        if not passed:
            out += (f"  expected {expected!r}, app {actual!r}, difference {actual - expected:+.10g}" if sys.stdout.isatty()
                    else "  (values hidden: not a terminal)")
        print(out)
    return ok


def main() -> int:
    if len(sys.argv) != 2 or not Path(sys.argv[1]).is_dir():
        print("Private check folder not found: pass the folder that holds check-*.json")
        return 1
    files = sorted(Path(sys.argv[1]).glob("check-*.json"))
    if not files:
        print("No check-*.json files in the private check folder")
        return 1
    return 0 if all([run_check(f) for f in files]) else 1


if __name__ == "__main__":
    sys.exit(main())
