# K80 iOS 26 固件构建与交接

iOS 26.6.2（23G90）候选绑定精确 FD、DarwinBoot、菜单、ADT、内核和根镜像。设备仓库维护当前组合及实机证据。 [iOS 26 主线](https://github.com/kerrinz/UniXNU-zorn/blob/main/docs/ios26-mainline.md)

## 板级包与构建

`uefi-zorn` 提供 K80 的 DSC／FDF、内存图、BootShim、启动服务、触控供电交接和封装工具。构建使用匹配的 Mu-Silicium 检出及 Common／Silicon／ACPI、EDK II、giulia SM8650 DXE 和 UniXNU 组件。

在独立工作区放置 `uefi-zorn`、`UniXNU-zorn`、`UniXNU` 和 `Mu-Silicium`。准备好的 Mu-Silicium 检出基于 `42fe563791e51bf5500c2e470ed294ca0c94b97c`，叠加 K80 所需的 DSC 调整并保留 giulia DXE 等依赖。固件构建还需要兼容视图锁定的 EDK II `cfb93724a06ff86ff5ba971413368a7809ee42a5`、匹配的 UniXNU／DarwinBoot 源码和 CLANGPDB 工具链。历史检出的本地调整和组件来源以对应 FD 清单为准。

```sh
mu="$PWD/Mu-Silicium"
sh uefi-zorn/scripts/stage-into-mu.sh "$mu"
python3 -B uefi-zorn/scripts/build-zorn-firmware.py --uefi "$mu" \
  --out "$PWD/out/zorn/firmware-review"
```

构建器按固定兼容视图解析板级参数，检查唯一的 AArch64 `ZornBootMemoryDxe` 与 3 MiB FD，并将 `firmware.inputs.json` 写入 `--out` 指定目录。iOS 26 的每个候选绑定自己的 FD 和加载器。v371 重封装使用原 v371 归档中 SHA-256 为 `1bf94507996700b508474956f5d7f96fa7df764201951b0ce8e5ce8b592a11ab` 的 FD，配方及构建记录见设备仓库。[UniXNU 固件集成指南](https://unixnu.com/zh/porting/uefi-firmware) · [v371 构建记录](https://github.com/kerrinz/UniXNU-zorn/blob/main/docs/evidence/k80-ft3683-v371-early-smmu-cdc-offline-2026-11-19.json)

## 负载与交接

FD 基址为 `0xA7100000`，大小 `0x300000`。BootShim 解压窗口为 `0xA8000000`–`0xB8000000`，负载邮箱为 `0xA7601000`。固定封装使用 Android boot header v4、gzip 及 FAT32 载体。菜单路径为 `EFI/UniXNU/unixnu.toml`，由 DarwinBoot 加载精确候选的内核和 ADT。

K80 封装把 FAT 追加在 FD 后，再一起压入 Android boot 镜像的 kernel 字段。BootShim 把 FAT 的地址和长度写入邮箱，`ZornBootMemoryDxe` 检查范围和 ZORNESP 标记后发布只读 Block I/O，再由 DiskIoDxe 和 FAT DXE 发布文件系统。设备树仍可用于发现 DRAM 和提供备用 initrd。固件卷由板级 DXE 接管该职责，与官方 `UniXNURamDiskDxe` 的 FDT initrd 集成方式不同。[BootShim](../BootShim/BootShim.S) · [板级 DXE](../Platforms/Xiaomi/zornPkg/Drivers/ZornBootMemoryDxe/ZornBootMemoryDxe.c)

固件记录保持 GOP、PSCI 和触控供电交接来源。使用有界回收时，提前 watchdog 由候选 FAT 中 `0x180` 的 `ZORNGHWD` marker 显式选择。设备 runner 只操作 `92988a43`／`zorn`／slot A，先核验 Recovery、保护区和 BCB 整页再执行。 [当前存储与回收边界](storage-unixnu64.md)

iPadOS 17 GPU 适配已退役。 [历史 OS 适配记录](https://github.com/kerrinz/UniXNU-zorn/blob/main/docs/archived-os.md)


## iOS 26 v572 实机交接

本次沿用已核验的 3 MiB FD（SHA-256 `1bf94507996700b508474956f5d7f96fa7df764201951b0ce8e5ce8b592a11ab`），以 `--pre-dxe-watchdog` 封装 BootShim（SHA-256 `8680fa495665f32e8902aabdcf0f01ff50e11666830f756455170976b834da14`）。最终单次 RAM 启动镜像 SHA-256 为 `8384c4d9a3cbf41927e5152c205eb5aa9a2be809e187059bdd7bb5d502a452d3`。当前 DXE 邮箱范围检查另有离线候选 FD，二者的构建证据分别归档。[BootShim 看门狗](evidence/k80-pre-dxe-watchdog-offline-2026-11-22.json) · [邮箱范围检查](evidence/k80-ios26-mailbox-window-2026-11-22.json)

v572 的人工结束由 UniXNU-zorn 内核实现。启动器在 Recovery 中预置并读回 BCB，BootShim 启用早期看门狗。操作后设备回到 TWRP，七处保护窗口与启动前一致。双仓库并排检出时可直接查看设备仓库中的 `docs/evidence/k80-gpu-v572-guarded-package-2026-11-22.json` 和 `docs/evidence/k80-gpu-v572-manual-end-device-2026-11-22.json`。

## 持久化 Data ADT 选项

`scripts/make-zorn-payload.py` 的 `trustcache_adt()` 新增 `persistent_data=False` 开关：启用 `persistent_data=True` 时，仍保留 `PackedRAMDisk` 占位节点，但省略 `/chosen/ephemeral-storage` 属性，供设备仓库的 iOS 26 持久化 Data 候选挂载可写持久卷使用。

## WCN7850 WLAN ADT 选项

`scripts/make-zorn-payload.py` 的 `trustcache_adt()` 新增 `with_wlan=False` 开关：启用 `with_wlan=True` 时，若 ADT 尚未包含 `/chosen/mac-address-wifi0` 则写入默认本地管理 MAC，并在 `/arm-io` 下补齐 `wlan`（`compatible = "qcom,wcn7850"`、`device_type = "wlan"`、`status = "okay"`、`local-mac-address`）节点，供设备仓库的 iOS 26 WCN7850 Wi-Fi 驱动发现与注册使用。

上述 `with_wlan=True` ADT 交接与保留的 3 MiB FD 已在 `UniXNU-zorn` `r162-wifi-ath12k` 实机验证：WCN7850 `ath12k` + `wpa_supplicant` 支持 5GHz WPA2-PSK 无弹窗连接，Safari 可在 `apple.com`（无 SSL 证书告警）与 `bilibili.com` 页面完成 HTTPS 浏览（配合内核 512 MiB WC GPU BO 池、构建期时钟初始化、60Hz 显示与看门狗自动回退 Recovery）；HTML5 视频播放仍待 Iris VideoToolbox 与硬件音频接入。

## 显示色域 ADT 选项

`scripts/make-zorn-payload.py` 的 `trustcache_adt()` 新增 `display_gamut=None` 参数：传入字符串值（如 `"sRGB"`）时，校验并替换静态 ADT `/product/artwork-display-gamut` 属性，供设备仓库打包脚本的 `--display-gamut` 选项控制前端默认色彩空间。

配合上游 `AdrenoMetal` 与 `metal2vulkan` 集成（`UniXNU-zorn` `r177`、`r178`）实机验证：`artwork-display-gamut` 设为 `"sRGB"` 并清理旧 `P3` MobileGestalt 缓存后，CoreAnimation 与 WebKit 原生按 8-bit `BGRA` 分配表面，Safari 浏览 `apple.com` 与后台多任务切换保持稳定，未再触发 `com.apple.WebKit.GPU` 表面格式断言或 `BGR10XR` 拒绝问题。

## 音频 ADT 选项

`scripts/make-zorn-payload.py` 的 `trustcache_adt()` 新增 `with_audio=False` 开关：启用 `with_audio=True` 时，向静态 ADT `/product` 下注入与 `V53AP` 一致的 `/product/audio` 节点（`acoustic-id = 0x1f55`、`wireless-splitter = 1` 及 `speaker-cpms-bgd_*`），同时不注入 `/product/product-id`（避免 K80 上 SpringBoard 循环崩溃）。

配合设备仓库 `pack-trial.py --zorn-audio-adt`、SM8650 ADSP/Glink/AudioReach 与双 CS35L43 扬声器驱动及 `ZornAudio.driver` HAL 在 `UniXNU-zorn` `r245` 实机验证：VirtualAudio 路由与控制中心音量条／物理音量键联动正常，扬声器铃声输出正常（内核与 HAL 双重硬件保护上限 `≤ 30%`）。

## 12 GiB 机型的可选连续内存上限

默认 FD 和 8 GiB 路径保持原样。MemoryMapLib 描述早期板级保留区。
ZornBootMemoryDxe 根据 ABL FDT 和保留区补充可用内存，ADD_LIMIT 为
16 GiB 地址上限。XNU 的连续窗口由 DarwinBoot 另行分配。

从工作区根目录准备独立源码，使用 DarwinBoot `28bf7ae`。

```sh
python3 -B uefi-zorn/scripts/stage-zorn-ram.py \
  --source UniXNU/drivers/DarwinBoot/DarwinBootPkg --out out/zorn/ram-stage
```

在隔离的 Mu 构建中将该输出目录放在原 DarwinBoot 包根目录之前
（PACKAGES_PATH），确认编译记录选用新 Driver/DarwinBoot.c，重建
包含该驱动的 zorn FD，单独记录 SHA-256。23G90 持久化打包时传入
`--ram-gib 12 --adaptive-fd FILE --adaptive-fd-sha256 HEX`。
只有 12 GiB 请求启用回退。连续内存不足时每次减少 256 MiB，最低
8 GiB，分配失败则停止。按实际分配长度交接 XNU，不能跨越保留区。
仅完成源码暂存和主机模拟，尚无新 FD 或设备验证。
