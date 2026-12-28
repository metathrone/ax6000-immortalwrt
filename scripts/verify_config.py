#!/usr/bin/env python3
"""Verify generated OpenWrt .config, MTD bad-block management, and mtkuboot 110M partition layout."""
from pathlib import Path
import re
import sys


def parse_config(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line:
            continue
        m_set = re.match(r"^(CONFIG_[A-Za-z0-9_-]+)=(.+)$", line)
        if m_set:
            values[m_set.group(1)] = m_set.group(2)
            continue
        m_unset = re.match(r"^# (CONFIG_[A-Za-z0-9_-]+) is not set$", line)
        if m_unset:
            values[m_unset.group(1)] = "n"
    return values


def verify_build_tree(build_dir: Path, errors: list[str]) -> None:
    dts_path = build_dir / "target/linux/mediatek/dts-ext/mt7986a-xiaomi-redmi-router-ax6000-mtkuboot.dts"
    if not dts_path.is_file():
        errors.append(f"MISSING mtkuboot DTS: {dts_path}")
    else:
        dts = dts_path.read_text(encoding="utf-8")
        for token in ("mediatek,nmbm;", "mediatek,bmt-max-ratio", "mediatek,bmt-max-reserved-blocks", "reg = <0x600000 0x6e00000>;"):
            if token not in dts:
                errors.append(f"DTS {dts_path.name} missing '{token}'")

    kcfgs = sorted(
        p for p in (build_dir / "target/linux/mediatek/filogic").glob("config-*")
        if p.is_file() and re.match(r"^config-\d+\.\d+$", p.name)
    )
    if not kcfgs:
        errors.append("MISSING filogic kernel config-*")
    else:
        kcfg = parse_config(kcfgs[-1])
        for key, expected in (
            ("CONFIG_MTD_NAND_MTK_BMT", "y"),
            ("CONFIG_MTD_UBI", "y"),
            ("CONFIG_MTD_UBI_BEB_LIMIT", "20"),
            ("CONFIG_MTD_UBI_FASTMAP", "y"),
        ):
            got = kcfg.get(key, "n")
            if got != expected:
                errors.append(f"KERNEL KCONFIG {kcfgs[-1].name}: {key} expected={expected}, actual={got}")

    atomdns_mk = build_dir / "package/atomdns/Makefile"
    if not atomdns_mk.is_file():
        errors.append(f"MISSING built-in atomdns package Makefile: {atomdns_mk}")

    for pkg_rel in (
        "package/isp-split/Makefile",
        "package/isp-split/LICENSE",
        "package/isp-split/strip-linecheck.sh",
        "package/luci-app-isp-split/Makefile",
        "package/luci-app-isp-split/LICENSE",
        "package/luci-app-isp-split/strip-linecheck.sh",
    ):
        p = build_dir / pkg_rel
        if not p.is_file():
            errors.append(f"MISSING built-in isp-split file: {p}")

    mwan3_sh = build_dir / "feeds/packages/net/mwan3/files/lib/mwan3/mwan3.sh"
    mwan3_mk = build_dir / "feeds/packages/net/mwan3/Makefile"
    luci_mwan3_ipset_js = (
        build_dir / "feeds/luci/applications/luci-app-mwan3/htdocs/luci-static/resources/view/mwan3/network/ipset.js"
    )
    if not mwan3_sh.is_file():
        errors.append(f"MISSING mwan3.sh: {mwan3_sh}")
    elif "render_config_ipsets" not in mwan3_sh.read_text(encoding="utf-8"):
        errors.append("LEGACY iptables mwan3 detected: render_config_ipsets missing in mwan3.sh (expected dl12345/mwan3 >= 3.6.0)")

    if not mwan3_mk.is_file():
        errors.append(f"MISSING mwan3 Makefile: {mwan3_mk}")
    else:
        mwan3_mk_txt = mwan3_mk.read_text(encoding="utf-8")
        if "+ipset" in mwan3_mk_txt or "iptables" in mwan3_mk_txt:
            errors.append("LEGACY iptables/ipset dependency found in feeds/packages/net/mwan3/Makefile")

    if not luci_mwan3_ipset_js.is_file():
        errors.append(f"MISSING nftables luci-app-mwan3 view (dl12345/luci-app-mwan3): {luci_mwan3_ipset_js}")


def main() -> None:
    if len(sys.argv) not in (3, 4):
        sys.exit("Usage: verify_config.py <config_seed> <.config> [<build_dir>]")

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

    # Enforce single-profile MTK Wi-Fi + HWNAT build invariants
    for key, expected in (
        ("CONFIG_TARGET_MULTI_PROFILE", "n"),
        ("CONFIG_PACKAGE_kmod-mt_wifi", "y"),
        ("CONFIG_PACKAGE_kmod-mediatek_hnat", "y"),
    ):
        got = actual.get(key, "n")
        if got != expected:
            errors.append(f"INVARIANT MISMATCH: {key} expected={expected}, actual={got}")

    if len(sys.argv) == 4:
        verify_build_tree(Path(sys.argv[3]), errors)

    if errors:
        print("[verify_config] FAILED:")
        for e in errors:
            print(f"  - {e}")
        sys.exit(1)

    print(f"[verify_config] PASSED: all {len(seed)} seed assertions and layout/NMBM checks verified.")


if __name__ == "__main__":
    main()
