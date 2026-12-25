# uefi-zorn

[English](README.md)

红米 K80（`zorn`，SM8650-AB，12 GB / 16 GB + 256 GB+）的 Mu-Silicium 板级包。**当前主线为 iOS 26.6.2（`23G90`，`iPhone18,1` / `V53AP`）**；已退役的 iPadOS 17.7.11 记录见 [UniXNU-zorn](https://github.com/kerrinz/UniXNU-zorn/blob/main/docs/archived-os.md)。

本仓库负责板级 DSC/FDF、内存图、`BootShim`、`ZornBootMemoryDxe`、启动菜单模板与镜像封装工具。内核、驱动与移植记录位于 [UniXNU-zorn](https://github.com/kerrinz/UniXNU-zorn)。

## 需要准备什么

- **设备**：已解锁 Bootloader 的 **Redmi K80（`zorn`，SM8650-AB，槽位 `_a`）** 与可用的 Recovery（`adb` / `fastboot`）。
- **iOS 系统输入（二选一）**：官方 **`iPhone18,1`（`V53AP`）iOS 26.6.2（`23G90`）** 恢复镜像（`iPhone18,1_26.6.2_23G90_Restore.ipsw`），**或** 对应的 iOS 26.6.2（`23G90`）预构建系统卷 / 数据卷。
- **代码仓库**：同级放置官方 `UniXNU`、`UniXNU-zorn`（`--recursive`）与 `uefi-zorn`（不依赖 `UniXNU-houji` 等其他机型仓库）。
- **仅在重编 3 MiB UEFI FD 时需要**：`Mu-Silicium`（`42fe563791e51bf5500c2e470ed294ca0c94b97c`）、`EDK II`（`cfb93724a06ff86ff5ba971413368a7809ee42a5`）、本机 SM8650 DXE 模块及 CLANGPDB 工具链。

## 构建与打包

1. **暂存并构建 UEFI FD**（详见[固件构建与交接指南](docs/build-and-handoff.md)）：

```sh
mu="$PWD/Mu-Silicium"
sh uefi-zorn/scripts/stage-into-mu.sh "$mu"
python3 -B uefi-zorn/scripts/build-zorn-firmware.py --uefi "$mu" \
  --out "$PWD/out/zorn/firmware-review"
```

2. **可选 12 GiB 自适应连续内存暂存**：运行 `scripts/stage-zorn-ram.py --source UniXNU/drivers/DarwinBoot/DarwinBootPkg --out out/zorn/ram-stage`，并在隔离构建中将该目录置于 `PACKAGES_PATH` 最前。
3. **负载与启动镜像封装**：使用 `scripts/make-zorn-payload.py`（支持 `persistent_data`、`with_wlan`、`with_audio`、`display_gamut`）与 `scripts/package-zorn-boot.py`（开启 `--pre-dxe-watchdog` 保障自动回 Recovery）。

## 安全上机

遵循[存储边界与保护](docs/storage-unixnu64.md)（`zorn` / 槽位 `_a`）：
- 确认电池温度 `≤ 36.3°C`，备份 8192 字节 `misc`，仅写前 864 字节 `boot-recovery` BCB。
- 核验 `fastboot getvar current-slot` 为 `a`，提前开启 USB CDC 串口日志，仅执行 **`fastboot boot boot.img`**（严禁 `fastboot flash`）。
- 回到 Recovery 后校验或恢复 `misc` 8192 字节 SHA-256。

## 许可与合规

新增固件代码使用 [BSD-2-Clause-Patent](LICENSE)。

> **重要提示（严禁传播构建产物）：** **请勿分享、发布或传播任何构建镜像及衍生产物**（包括 `boot.img`、`payload.img`、`SILICIUM_UEFI.fd`、厂商 DXE 模块、Apple IPSW / 系统卷 / 数据卷、`trustcache`、厂商固件及私钥等），否则可能违反《数字千年版权法》（DMCA）及相关著作权法律法规。所有专有输入与构建产物必须仅保留在本地工作区，`.gitignore` 已默认排除。
