#!/usr/bin/env python3
"""Generate .config for Xiaomi Redmi Router AX6000 (mtkuboot 110M NMBM layout) from chasey-dev defconfig + config.seed."""
from pathlib import Path
import sys


def main() -> None:
    if len(sys.argv) != 3:
        sys.exit("Usage: configure.py <build_dir> <config_seed>")

    build_dir = Path(sys.argv[1])
    seed_path = Path(sys.argv[2])
    base_cfg = build_dir / "defconfig" / "mt7986-ax6000.config"
    out_cfg = build_dir / ".config"

    if not base_cfg.is_file():
        sys.exit(f"Base defconfig not found: {base_cfg}")

    kept_lines: list[str] = []
    drop_prefixes = (
        "CONFIG_TARGET_MULTI_PROFILE",
        "CONFIG_TARGET_PER_DEVICE_ROOTFS",
        "CONFIG_TARGET_DEVICE_",
        "CONFIG_TARGET_mediatek",
        "CONFIG_PACKAGE_dnsmasq=",
        "CONFIG_PACKAGE_miniupnpd=",
        "CONFIG_PACKAGE_tcpdump=",
        "CONFIG_PACKAGE_atomdns",
        "CONFIG_PACKAGE_adguardhome",
        "CONFIG_PACKAGE_luci-app-adguardhome",
        "CONFIG_PACKAGE_luci-app-passwall",
        "CONFIG_PACKAGE_luci-app-ssr-plus",
        "CONFIG_PACKAGE_luci-app-vssr",
        "CONFIG_PACKAGE_luci-app-rclone",
        "CONFIG_PACKAGE_luci-app-openclash",
        "CONFIG_PACKAGE_luci-app-homeproxy",
        "CONFIG_PACKAGE_docker",
        "CONFIG_PACKAGE_samba4",
        "CONFIG_PACKAGE_dae",
        "CONFIG_PACKAGE_mosdns",
        "CONFIG_PACKAGE_luci-app-mosdns",
        "CONFIG_PACKAGE_luci-theme-argon",
    )

    for line in base_cfg.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if any(stripped.startswith(p) or stripped.startswith(f"# {p}") for p in drop_prefixes):
            continue
        kept_lines.append(line)

    seed_lines = seed_path.read_text(encoding="utf-8").splitlines()
    combined = (
        "\n".join(kept_lines)
        + "\n\n# === Custom AX6000 mtkuboot seed ===\n"
        + "\n".join(seed_lines)
        + "\n"
    )
    out_cfg.write_text(combined, encoding="utf-8")
    print(f"[configure] Wrote {out_cfg} ({len(kept_lines)} base lines + {len(seed_lines)} seed lines)")


if __name__ == "__main__":
    main()
