# uefi-zorn

[简体中文](README_CN.md)

Mu-Silicium board package for the **Redmi K80 (`zorn`, SM8650-AB, 12 GB / 16 GB + 256 GB+)**. **iOS 26.6.2 (`23G90`, `iPhone18,1` / `V53AP`)** is the active UniXNU mainline; the retired iPadOS 17.7.11 port is archived in [UniXNU-zorn](https://github.com/kerrinz/UniXNU-zorn/blob/main/docs/archived-os.md).

This repository owns the board DSC/FDF, memory map, `BootShim`, `ZornBootMemoryDxe`, menu template, and image packing scripts. Kernel, drivers, and porting record live in [UniXNU-zorn](https://github.com/kerrinz/UniXNU-zorn).

## Prerequisites

- **Device**: Bootloader-unlocked **Redmi K80 (`zorn`, SM8650-AB, slot `_a`)** with Recovery (`adb` / `fastboot`).
- **iOS system input (either / or)**: Official **`iPhone18,1` (`V53AP`) iOS 26.6.2 (`23G90`)** IPSW (`iPhone18,1_26.6.2_23G90_Restore.ipsw`) **OR** the corresponding pre-generated iOS 26.6.2 (`23G90`) OS / Data volumes.
- **Repositories**: Official `UniXNU`, `UniXNU-zorn` (`--recursive`), and `uefi-zorn` side-by-side (no dependency on `UniXNU-houji` or other device repos).
- **For rebuilding the 3 MiB UEFI FD only**: `Mu-Silicium` (`42fe563791e51bf5500c2e470ed294ca0c94b97c`), `EDK II` (`cfb93724a06ff86ff5ba971413368a7809ee42a5`), your own SM8650 DXE modules, and CLANGPDB toolchain.

## Build and pack

1. **Stage & build UEFI FD** (see [docs/build-and-handoff.md](docs/build-and-handoff.md)):

```sh
mu="$PWD/Mu-Silicium"
sh uefi-zorn/scripts/stage-into-mu.sh "$mu"
python3 -B uefi-zorn/scripts/build-zorn-firmware.py --uefi "$mu" \
  --out "$PWD/out/zorn/firmware-review"
```

2. **Optional 12 GiB adaptive continuous-RAM staging**: run `scripts/stage-zorn-ram.py --source UniXNU/drivers/DarwinBoot/DarwinBootPkg --out out/zorn/ram-stage` and prepend it to `PACKAGES_PATH`.
3. **Payload & boot image packing**: use `scripts/make-zorn-payload.py` (supports `persistent_data`, `with_wlan`, `with_audio`, `display_gamut`) and `scripts/package-zorn-boot.py` (with `--pre-dxe-watchdog` for safe Recovery return).

## Safe device boot

Follow [storage boundaries](docs/storage-unixnu64.md) on `zorn` / slot `_a`:
- Check battery temperature (`<= 36.3°C`), back up 8192 B `misc`, and write `boot-recovery` BCB only to the first 864 B.
- Verify `fastboot getvar current-slot` is `a`, start USB CDC capture, and run **`fastboot boot boot.img`** (never `fastboot flash`).
- After returning to Recovery, verify/restore the 8192 B `misc` SHA-256.

## Licenses & compliance

New firmware code uses [BSD-2-Clause-Patent](LICENSE).

> **Important (Do Not Redistribute Build Artifacts):** Do **not** share, publish, or redistribute built images or derived artifacts (including `boot.img`, `payload.img`, `SILICIUM_UEFI.fd`, vendor DXE modules, Apple IPSWs/OS/Data volumes, `trustcache`, vendor firmware, and private keys). Doing so may violate copyright laws and the DMCA. Keep all proprietary inputs and generated artifacts strictly in your local workspace; `.gitignore` excludes them by default.
