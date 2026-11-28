# Redmi AX6000 (ubootmod) ImmortalWrt 24.10 云编译固件

基于 [chasey-dev/immortalwrt-mt798x-rebase](https://github.com/chasey-dev/immortalwrt-mt798x-rebase)（`rework-24.10` 分支），面向红米 AX6000（`ubootmod` 110MB 大分区，MT7986A 平台）的**高稳定家庭主路由**云编译固件仓库。

> [!WARNING]
> **刷机前务必备份原厂分区**：首次刷入 `ubootmod` 分区表前，请通过 SSH 完整导出原厂 `BL2`、`FIP`、`Factory`（无线射频校准数据）分区并离线保存。

## 核心特性
- **硬件驱动与加速**：保留 `mt7986-ax6000` 闭源无线驱动（支持 **WED 2.0** 无线硬件卸载）与 **MTK HWNAT (`mediatek_hnat`)**，兼容 `mwan3` 双线分流。
- **内置核心软件**：
  - **DNS 分流**：预置 [jasonxtt/atomdns](https://github.com/jasonxtt/atomdns) 纯 Rust 静态链接版（`/usr/bin/atomdns`）+ 内置 WebUI（`/etc/atomdns/ui/main`）+ `procd` 服务（`/etc/init.d/atomdns`）。
  - **广告过滤**：`AdGuardHome` + `luci-app-adguardhome`。
  - **双线与远程回家**：`mwan3` + `luci-app-mwan3`、`WireGuard`、`ddns-go`、`UPnP`。
  - **Web 主题**：`luci-theme-argon` + `luci-app-argon-config` + 中文语言包。
- **轻量化裁剪**：严格排除 `mosdns`、`docker`、`samba4`、`passwall`、`openclash`、`homeproxy`、`dae` 等高占用组件，保持主路由极简高稳。

## 云编译策略
- **仅手动触发**（`workflow_dispatch`，无定时编译），支持 `config-check`（快速依赖校验）与 `build`（完整固件编译）。
- **GitHub Releases 仅保留最新制品**，每次发布后自动清理旧 Release 与对应 Tag。

## 刷机后验证
```bash
df -h /overlay && atomdns version
```
确认 `/overlay` 剩余空间充裕且 `atomdns` 正常输出版本号。
