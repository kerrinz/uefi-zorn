#!/usr/bin/env python3
"""Build the zorn FD and record its compiled early-watchdog capability."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--uefi", type=Path, default=ROOT.parent / "Mu-Silicium")
parser.add_argument("--out", type=Path, help="archive directory for the standard firmware build")
parser.add_argument("--gpu-platform-prepare", action="store_true", help="build the isolated GPU preparation FD; native GPU invocation stays OFF")
parser.add_argument("--gpu-checkpoint-prepare", action="store_true", help="build the isolated checkpoint lifecycle join; storage/GPU invocation stays OFF")
parser.add_argument("--gpu-terminal-collector", action="store_true", help="build the approved offline terminal-record collector FD; storage/GPU invocation stays OFF")
parser.add_argument("--gpu-terminal-commit", action="store_true", help="build the isolated terminal commit join; native body compile0/caller FALSE, no I/O/boot")
parser.add_argument("--gpu-media-qualification-candidate", action="store_true", help="build approved terminal media diagnostic candidate offline; no device I/O or boot")
parser.add_argument("--gpu-unixnu64-checkpoint", action="store_true", help="build the isolated unixnu64 checkpoint FD with every native diagnostic caller OFF")
parser.add_argument("--gpu-unixnu64-media-candidate", action="store_true", help="build the dedicated unixnu64 terminal media candidate offline; no device execution")
parser.add_argument("--gpu-resource-query-checkpoint", action="store_true", help="build the default-OFF resource query/checkpoint source join; no device execution")
parser.add_argument("--gpu-resource-observation-candidate", action="store_true", help="build the isolated selected resource observation candidate offline; no device execution")
parser.add_argument("--record-existing", action="store_true", help="record a just-completed build, after checking output timestamps")
args = parser.parse_args()
args.uefi = args.uefi.resolve()
if args.gpu_platform_prepare or args.gpu_checkpoint_prepare or args.gpu_terminal_collector or args.gpu_terminal_commit or args.gpu_media_qualification_candidate or args.gpu_unixnu64_checkpoint or args.gpu_unixnu64_media_candidate or args.gpu_resource_query_checkpoint or args.gpu_resource_observation_candidate:
    if sum((args.gpu_platform_prepare, args.gpu_checkpoint_prepare, args.gpu_terminal_collector, args.gpu_terminal_commit, args.gpu_media_qualification_candidate, args.gpu_unixnu64_checkpoint, args.gpu_unixnu64_media_candidate, args.gpu_resource_query_checkpoint, args.gpu_resource_observation_candidate)) != 1:
        parser.error("Select one isolated firmware stage")
    if args.record_existing:
        parser.error("GPU preparation must build its own outputs")
    if args.out is not None:
        parser.error("GPU preparation uses its profile's fixed archive directory")
    from zorn_gpu_firmware import build
    build(ROOT, args.uefi, 'gpu-resource-observation-candidate' if args.gpu_resource_observation_candidate else 'gpu-resource-query-checkpoint-20261101' if args.gpu_resource_query_checkpoint else 'gpu-unixnu64-media-candidate' if args.gpu_unixnu64_media_candidate else 'gpu-unixnu64-closed-firmware' if args.gpu_unixnu64_checkpoint else 'gpu-media-qualification-candidate' if args.gpu_media_qualification_candidate else 'gpu-terminal-commit-integration' if args.gpu_terminal_commit else ('gpu-terminal-collector' if args.gpu_terminal_collector else ('gpu-canonical-checkpoint' if args.gpu_checkpoint_prepare else 'gpu-canonical-firmware')))
    raise SystemExit(0)
out = (args.out or ROOT / "out/zorn").resolve()
touch_report = out / "touch/power-host-check.json"
subprocess.run([sys.executable, str(ROOT / "uefi-zorn/scripts/check-zorn-touch-power.py"),
                "--uefi", args.uefi, "--out", touch_report], check=True)
if not args.record_existing:
    sys.path.insert(0, str(ROOT / 'UniXNU-zorn/scripts'))
    from zorn_legacy_device import prepare as prepare_legacy_device
    device = prepare_legacy_device(ROOT / 'UniXNU-zorn', ROOT / 'out/zorn/legacy-device')
    subprocess.run([ROOT / "UniXNU/unixnu", "build", "firmware", "-D", device,
                    "--uefi", args.uefi], cwd=ROOT / "UniXNU", check=True)
build = args.uefi / "Build/zornPkg/DEBUG_CLANGPDB"
fd = build / "FV/SILICIUM_UEFI.fd"
modules = [p for p in build.rglob("ZornBootMemoryDxe.efi") if p.parent.name == "OUTPUT"]
if len(modules) != 1 or fd.stat().st_size != 0x300000:
    raise SystemExit("Expected one compiled zorn module and a 3 MiB FD")
module = modules[0]
sources = [ROOT / "uefi-zorn/Platforms/Xiaomi/zornPkg" / p for p in
           ["Drivers/ZornBootMemoryDxe/ZornBootMemoryDxe.c", "Drivers/ZornBootMemoryDxe/ZornTouchPower.h", "Drivers/ZornBootMemoryDxe/ZornBootMemoryDxe.inf", "zorn.dsc", "zorn.fdf"]]
memory_map = ROOT / "uefi-zorn/Platforms/Xiaomi/zornPkg/Library/MemoryMapLib/MemoryMapLib.c"
if module.stat().st_mtime < max(p.stat().st_mtime for p in sources) or fd.stat().st_mtime < max(module.stat().st_mtime, memory_map.stat().st_mtime):
    raise SystemExit("Firmware outputs predate sources; rebuild first")
sources.append(memory_map)
pe = module.read_bytes()
peoff = int.from_bytes(pe[0x3c:0x40], "little")
if pe[:2] != b"MZ" or pe[peoff:peoff + 4] != b"PE\0\0" or int.from_bytes(pe[peoff + 4:peoff + 6], "little") != 0xaa64:
    raise SystemExit("Expected an actual AArch64 PE firmware module")
digest = hashlib.sha256(fd.read_bytes()).hexdigest()
archive = out / ("SILICIUM_UEFI-" + digest[:8] + ".fd")
shutil.copyfile(fd, archive)
record = {"fd": str(fd), "sha256": digest, "archive": str(archive),
          "touch_power_supported": True,
          "touch_power_audit": json.loads(touch_report.read_text()),
          "module_sha256": hashlib.sha256(pe).hexdigest(), "early_watchdog_supported": True,
          "source_sha256": {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},
          "hardware_tested": False}
(out / "firmware.inputs.json").write_text(json.dumps(record, indent=2) + "\n")
print(json.dumps(record, indent=2))
