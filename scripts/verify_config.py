#!/usr/bin/env python3
"""Verify generated OpenWrt .config against config.seed requirements."""
from pathlib import Path
import re
import sys


def parse_config(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line:
            continue
        m_set = re.match(r"^(CONFIG_[A-Za-z0-9_]+)=(.+)$", line)
        if m_set:
            values[m_set.group(1)] = m_set.group(2)
            continue
        m_unset = re.match(r"^# (CONFIG_[A-Za-z0-9_]+) is not set$", line)
        if m_unset:
            values[m_unset.group(1)] = "n"
    return values


def main() -> None:
    if len(sys.argv) != 3:
        sys.exit("Usage: verify_config.py <config_seed> <.config>")

    seed = parse_config(Path(sys.argv[1]))
    actual = parse_config(Path(sys.argv[2]))

    errors: list[str] = []
    for key, expected in seed.items():
        got = actual.get(key, "n")
        if expected == "n":
            if got not in ("n", None):
                errors.append(f"FORBIDDEN enabled: {key}={got} (expected not set)")
        else:
            if got != expected:
                errors.append(f"MISMATCH: {key} expected={expected}, actual={got}")

    if errors:
        print("[verify_config] FAILED:")
        for e in errors:
            print(f"  - {e}")
        sys.exit(1)

    print(f"[verify_config] PASSED: all {len(seed)} seed assertions verified.")


if __name__ == "__main__":
    main()
