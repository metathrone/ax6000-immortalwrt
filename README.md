# Redmi AX6000 ImmortalWrt 25.12 云编译固件（MTK U-Boot 110M 大分区版）

面向小米 / 红米 Redmi Router AX6000（MediaTek Filogic `MT7986A`，128 MiB SPI-NAND，512 MiB DDR4）的 GitHub Actions 云编译仓库。

---

## 1. 固件与上游基线配置

| 配置项 | 说明 |
| --- | --- |
| **上游源码** | [`chasey-dev/immortalwrt-mt798x-rebase`](https://github.com/chasey-dev/immortalwrt-mt798x-rebase)（`25.12` 分支） |
| **系统版本** | ImmortalWrt 25.12（Linux 内核 `6.12`，包管理器 `apk-tools`） |
| **目标机型 Profile** | `xiaomi_redmi-router-ax6000-mtkuboot`（单机型精简构建） |
| **无线与硬件加速** | MediaTek 闭源 `mt_wifi`（`kmod-mt_wifi`）+ `kmod-mediatek_hnat`（HWNAT）+ `kmod-warp`（WED 硬件卸载）+ `luci-app-mtwifi-cfg` |
| **基础配置种子** | 继承上游 [`defconfig/mt7986-ax6000.config`](https://github.com/chasey-dev/immortalwrt-mt798x-rebase/blob/25.12/defconfig/mt7986-ax6000.config) 后叠加本仓库 [`config.seed`](./config.seed) |
| **默认主题与语言** | `luci-theme-argon`（25.12 已内置集成 `argon-config`）+ `luci-ssl` + 简体中文（`zh-cn`） |

---

## 2. 分区 Layout（适配 `bl-mt798x-dhcpd` 110M 大分区）

本固件已从旧版 `ubootmod`（无 NMBM 的 FIT-in-UBI 布局）切换为 **`mtkuboot`（MTK U-Boot 大分区布局）**，与 [`Yuzhii0718/bl-mt798x-dhcpd`](https://github.com/Yuzhii0718/bl-mt798x-dhcpd) 项目的默认单布局 `112640k(ubi)` 及多布局 **`immortalwrt-110m`** 字节级对齐。

对应上游设备树 `target/linux/mediatek/dts-ext/mt7986a-xiaomi-redmi-router-ax6000-mtkuboot.dts`：

| MTD 分区名 | 起始偏移 | 大小 | 权限 / 用途说明 |
| --- | --- | --- | --- |
| `BL2` | `0x000000` | `1024 KiB` (`0x100000`) | 只读；Preloader（含 NMBM 初始化） |
| `Nvram` | `0x100000` | `256 KiB` (`0x40000`) | U-Boot 主环境变量（`uboot-envtools` 映射到 `/dev/mtd1`） |
| `Bdata` | `0x140000` | `256 KiB` (`0x40000`) | 出厂 SN / MAC / 国家码等（`/dev/mtd2`） |
| `Factory` | `0x180000` | `2048 KiB` (`0x200000`) | 只读；无线射频校准数据 EEPROM（务必永久备份） |
| `FIP` | `0x380000` | `2048 KiB` (`0x200000`) | 只读；BL31 + `bl-mt798x-dhcpd` U-Boot |
| `crash` | `0x580000` | `256 KiB` (`0x40000`) | 只读；保留原厂结构兼容 |
| `crash_log` | `0x5c0000` | `256 KiB` (`0x40000`) | 只读；保留原厂结构兼容 |
| **`ubi`** | `0x600000` | **`110 MiB` (`112640 KiB` / `0x6e00000`)** | **合并内核、SquashFS 与 `/overlay` 的 110M 单一大分区** |

> [!WARNING]
> **布局不兼容提示**：
> - `mtkuboot`（`110m` + NMBM，`*mtkuboot-squashfs-factory.bin` / `*mtkuboot-squashfs-sysupgrade.bin`）**不可**直接从 `ubootmod`（`.itb`）或小米官方未改写分区的旧系统直接 Web 保留配置跨布局热更新。
> - 刷机前请先刷入 [`Yuzhii0718/bl-mt798x-dhcpd`](https://github.com/Yuzhii0718/bl-mt798x-dhcpd) 的 `mt7986_redmi_ax6000` U-Boot，并确认 U-Boot 已选用 `immortalwrt-110m` 布局（或在单布局 110M 版本 U-Boot 下直接刷入 `*mtkuboot-squashfs-factory.bin`）。
> - 在 `bl-mt798x-dhcpd` WebUI 刷入前可在「环境变量 / 多布局设置」选择 **`immortalwrt-110m`**（`mtdparts: nmbm0:1024k(bl2),256k(Nvram),256k(Bdata),2048k(factory),2048k(fip),256k(crash),256k(crash_log),110m(ubi)`）；首次刷机务必备份 `BL2`、`Nvram`、`Bdata`、`Factory`、`FIP`。

---

## 3. 坏块校验与 Flash 健康机制

固件在构建期、内核驱动层与用户态巡检层同时开启了完整的 SPI-NAND 坏块管理与校验：

| 层级 | 启用项 | 作用 |
| --- | --- | --- |
| **内核 / NMBM** | `CONFIG_MTD_NAND_MTK_BMT=y` + DTS `mediatek,nmbm;` (`bmt-max-ratio=<1>`, `bmt-max-reserved-blocks=<64>`) | 在 128 MiB SPI-NAND 顶部保留最多 64 个物理块作为 NMBM 坏块映射池，开机扫描并在擦写失败时透明重映射 |
| **UBI 坏块容错** | `CONFIG_MTD_UBI=y`, `CONFIG_MTD_UBI_BEB_LIMIT=20`, `CONFIG_MTD_UBI_FASTMAP=y` | 启用 UBI 坏块容限控制与 Fastmap 快速挂载校验 |
| **后台 ECC 巡检** | `ubi-utils`（含自启服务 `ubihealthd`、`ubinfo`、`ubicrc32`、`ubiformat`） | `ubihealthd` 后台周期性读取 UBI PEB 检测位翻转（bitflip），提前触发 UBI 数据搬迁（scrubbing） |
| **NAND 校验工具** | `nand-utils`（`nandtest`、`nandbiterrs`、`mtdinfo`、`nanddump`、`nandwrite`、`flash_erase`） | 支持在 SSH 终端直接查看坏块表、页级 bit-error 压力测试与校验 |
| **内核测试模块** | `kmod-mtdtests`（`mtd_readtest`、`mtd_oobtest`、`mtd_nandbiterrs`、`mtd_torturetest` 等） | 按需手动 `insmod` 进行底层驱动级 OOB/ECC/读校验 |
| **CI 断言门禁** | [`scripts/verify_config.py`](./scripts/verify_config.py) + CI 检查 | 编译前强校验 `.config`、内核 BMT 配置与 `mtkuboot` 设备树节点，任一缺失立即阻断构建 |

常用终端坏块查看命令：

```sh
dmesg | grep -iE 'nmbm|bmt|bad|ubi'
cat /proc/mtd
ubinfo -a
mtdinfo -a
```

---

## 4. 内置插件与组件清单

### 核心网络与 DNS

| 组件 | 来源 / 配置 | 说明 |
| --- | --- | --- |
| **AtomDNS（内置编译）** | [`metathrone/atomdns-openwrt`](https://github.com/metathrone/atomdns-openwrt) (`CONFIG_PACKAGE_atomdns=y`) | CI 自动拉取最新 Release 静态 Rust 二进制、默认分流配置/规则、`atomdns-dnsctl`/`atomdns-configctl`、LuCI 控制台（**服务 → AtomDNS 智能 DNS**）与原生 WebUI；默认监听 `:5335`（`realip` 模式，开机自动通过 `dnsmasq` 接管 LAN DNS 并带 30s 保活防掉线，WebUI 端口 `9099`） |
| **AdGuardHome** | ImmortalWrt 25.12 官方源（`adguardhome` + `luci-app-adguardhome`） | 预置备用；默认处于 `enabled='0'` 关闭状态，不与 AtomDNS 冲突 |
| **dnsmasq-full** | `dnsmasq-full` (纯 `nftset`，关闭旧版 `ipset`) | 替代标准版 `dnsmasq`，原生对接 `fw4` / `mwan3-nft` 与多线路 `confdir` 解析 |
| **多线策略路由（纯 nftables）** | [`dl12345/mwan3`](https://github.com/dl12345/mwan3) + [`dl12345/luci-app-mwan3`](https://github.com/dl12345/luci-app-mwan3) (`3.6.x`) | 替换上游 `2.12.x` `iptables` 旧版，独立运行于原生 `table inet mwan3` + `ucode` `rtmon`，与 `fw4` 及 MTK HWNAT 零冲突 |
| **运营商分流与多线路 DNS** | [`jihebube/openwrt-isp-split`](https://github.com/jihebube/openwrt-isp-split) (`isp-split` + `luci-app-isp-split` + `socat`) | 主源 `china-operator-ip` + 校验源 `ispip.clang.cn` 双源漂移校验、互斥 `nftables` 区间集自动维护、多线路 DNS / 域名钉线与双 STUN 线路体检（LuCI：**网络 → 运营商分流**） |

### 远程访问、DDNS 与日常运维

| 组件 | 说明 |
| --- | --- |
| **WireGuard VPN** | `luci-proto-wireguard` + `wireguard-tools` + `kmod-wireguard` + `qrencode`（带外应急通道，支持二维码配置） |
| **Tailscale（Headscale 接入）** | `tailscale` + `luci-app-tailscale-community` + `kmod-tun`（`fw_mode=nftables`，支持 LuCI 配置自定义 Headscale 服务器、子网路由与局域网免装客户端访问 Tailnet） |
| **UPnP（游戏主机联机）** | `luci-app-upnp` + `miniupnpd-nftables`（适配 `fw4` nftables） |
| **DDNS** | `ddns-scripts` + `ddns-scripts-cloudflare`（Cloudflare API v4）+ `luci-app-ddns`（中文翻译） |
| **MTK 专属 LuCI 工具** | `luci-app-mtwifi-cfg`、`luci-app-turboacc-mtk`（HWNAT）、`luci-app-eqos-mtk`、`uboot-envtools` |
| **运维与排障工具** | `curl`、`ca-bundle`、`ca-certificates`、`ip-full`、`openssh-sftp-server`、`tcpdump-mini`、`kmod-br-netfilter`、`nano`、`htop`、`zram-swap` |
| **二层隧道扩展** | `vxlan`、`kmod-vxlan`、`gre`、`kmod-gre`（支持无标签 IPv4 承载 `VXLAN` / `GRETAP` 二层隧道，用于绕开部分光猫 2.5G 口 VLAN 过滤实现网口回传扩展） |

### 明确排除的重型 / 冲突包

已在 [`config.seed`](./config.seed) 中显式禁用以下软件包以保持轻量稳定并与 `fw4` / `mwan3-nft` 纯 `nftables` 栈对齐：`ipset`、`kmod-ipt-ipset`、`iptables-nft`、`ip6tables-nft`、`dnsmasq_full_ipset`、`nftables-nojson`（统一使用 `nftables-json`）、`ddns-go` / `luci-app-ddns-go`（改用轻量 `ddns-scripts` + `ddns-scripts-cloudflare`）、`mosdns` / `luci-app-mosdns`、`docker` / `dockerd` / `luci-app-dockerman`、`samba4-server` / `luci-app-samba4`、`luci-app-passwall` / `passwall2`、`luci-app-openclash`、`luci-app-homeproxy`、`luci-app-ssr-plus`、`dae` / `luci-app-dae`、`tcpdump`（改用 `tcpdump-mini`）。

---

## 5. 云编译工作流说明

工作流文件位于 [`.github/workflows/build-ax6000.yml`](./.github/workflows/build-ax6000.yml)：

- **触发方式**：仅支持 `workflow_dispatch` 手动触发（无定时自动触发）。
- **可选参数**：
  - `operation`：`build`（完整编译并收集固件）或 `configure`（仅验证 feeds、`atomdns-openwrt`、`.config` 与内核/DTS 断言，适合快速回归）。
  - `publish_release`：`true` / `false`，编译完成后自动发布至 GitHub Releases，并清理旧版 Release 与 Tag，始终仅保留最新一份制品。
  - `source_branch`：默认 `"25.12"`（对应 `chasey-dev/immortalwrt-mt798x-rebase`）。
- **主要构建产物**：
  - `*-xiaomi_redmi-router-ax6000-mtkuboot-squashfs-factory.bin`（U-Boot WebUI / TFTP 首次刷入 `110m` 布局）
  - `*-xiaomi_redmi-router-ax6000-mtkuboot-squashfs-sysupgrade.bin`（同布局下 LuCI 系统升级；各固件 SHA256 与内置插件版本直接写在 Release 说明页，不额外上传 `sha256sums.txt` / `initramfs` / `.manifest`）

### 本地校验脚本

```bash
# 对 chasey-dev defconfig 合成配置并校验（需传入上游源码目录）
python3 scripts/configure.py <immortalwrt-src> config.seed
python3 scripts/verify_config.py config.seed <immortalwrt-src>/.config <immortalwrt-src>
```
