# Redmi AX6000 (ubootmod) ImmortalWrt 云编译仓库

参考 [Se7enMuting/Actions-OpenWrt](https://github.com/Se7enMuting/Actions-OpenWrt) 的云编译工作流结构，基于 [chasey-dev/immortalwrt-mt798x-rebase](https://github.com/chasey-dev/immortalwrt-mt798x-rebase)（`rework-24.10`）构建红米 AX6000（`ubootmod` 110MB 大分区）定制固件。

> **刷机前务必备份原厂分区**：刷入 `ubootmod` 分区表前，请通过 SSH 完整导出原厂 `BL2`、`FIP`、`Factory`（无线射频校准数据）分区并保存到本地。

## 核心配置
- **Target**：`mediatek/filogic` → `xiaomi_redmi-router-ax6000-ubootmod`
- **主题**：内置 `luci-theme-argon` + `luci-app-argon-config`（含中文语言包）
- **基础配置**：继承 `defconfig/mt7986-ax6000.config`（保留 MT7986 硬件 Wi-Fi / FullCone NAT），并由 `config.seed` 精确控制插件清单。
- **预置 AtomDNS（替代 MosDNS-T）**：编译期自动拉取 [jasonxtt/atomdns](https://github.com/jasonxtt/atomdns) 纯 Rust 静态链接版（`atomdns-linux-arm64.tar.gz`）写入 `files/usr/bin/atomdns`（`chmod 755`），同时内置 WebUI（`files/etc/atomdns/ui/main`）与原生 OpenWrt `procd` 服务（`/etc/init.d/atomdns`、`/etc/config/atomdns`）。
- **严格排除**：`mosdns`、`luci-app-mosdns`、`docker`、`dockerd`、`samba4`、`passwall`、`openclash`、`homeproxy`、`luci-app-ssr-plus`、`dae`。

## 刷机后验证
```bash
df -h /overlay && atomdns version
```
确认 `/overlay` 剩余空间大于 70MB 且 `atomdns` 正常输出版本号。
