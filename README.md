# Redmi AX6000 (ubootmod) ImmortalWrt 云编译仓库

参考 [Se7enMuting/Actions-OpenWrt](https://github.com/Se7enMuting/Actions-OpenWrt) 的云编译工作流结构，基于 [chasey-dev/immortalwrt-mt798x-rebase](https://github.com/chasey-dev/immortalwrt-mt798x-rebase)（`rework-24.10`）构建红米 AX6000（`ubootmod` 110MB 大分区）定制固件。

> **刷机前务必备份原厂分区**：刷入 `ubootmod` 分区表前，请通过 SSH 完整导出原厂 `BL2`、`FIP`、`Factory`（无线射频校准数据）分区并保存到本地。

## 核心配置
- **Target**：`mediatek/filogic` → `xiaomi_redmi-router-ax6000-ubootmod`
- **基础配置**：继承 `defconfig/mt7986-ax6000.config`（保留 MT7986 硬件 Wi-Fi / WED / HWNAT），并由 `config.seed` 精确控制插件清单。
- **预置二进制**：编译期自动拉取 `jasonxtt/mosdns`（`linux-arm64`）写入 `files/usr/bin/mosdns`（`chmod 755`）。
- **严格排除**：`docker`、`dockerd`、`samba4`、`passwall`、`openclash`、`homeproxy`、`luci-app-ssr-plus`、`dae`。

## 刷机后验证
```bash
df -h /overlay && mosdns version
```
确认 `/overlay` 剩余空间大于 70MB 且 `mosdns` 正常输出版本号。
