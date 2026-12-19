#!/usr/bin/env python3
"""Stage an isolated DarwinBootPkg with a contiguous 12 GiB ceiling for zorn."""
import argparse
import hashlib
from pathlib import Path
import shutil


ORIGINAL = '    Status = AllocateWindow (&Kernel, WindowSize, &Address);'
ADAPTIVE = """    // Only the K80 12 GiB request is a ceiling. Never span reserved RAM.
    if (WindowSize == 0x300000000ULL) {
      for (;;) {
        Status = AllocateWindow (&Kernel, WindowSize, &Address);
        if (((Status != EFI_OUT_OF_RESOURCES) && (Status != EFI_NOT_FOUND)) ||
            (WindowSize == 0x200000000ULL)) {
          break;
        }
        WindowSize -= SIZE_256MB;
      }
    } else {
      Status = AllocateWindow (&Kernel, WindowSize, &Address);
    }"""


def stage(source, out):
    driver = Path('Driver/DarwinBoot.c')
    text = (source / driver).read_text()
    if (hashlib.sha256(text.encode()).hexdigest() !=
            'c69b5d21d7e0d837b1a74bd9c22ac71d473d4edf66b2e2cdb28a7784dc5a8ceb' or
            hashlib.sha256((source / 'Driver/WindowSize.h').read_bytes()).hexdigest() !=
            'da8adaa7b22d06d8957f8fce0d9fd09d76b2705a5a3066a1165c557debf1c8c6'):
        raise ValueError('Expected the audited DarwinBoot 28bf7ae window allocator')
    if out.resolve().is_relative_to(source.resolve()):
        raise ValueError('Stage outside the DarwinBoot source tree')
    destination = out / 'DarwinBootPkg'
    shutil.copytree(source, destination)
    (destination / driver).write_text(text.replace(ORIGINAL, ADAPTIVE))
    print(destination)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', required=True, type=Path, help='original DarwinBootPkg directory')
    parser.add_argument('--out', required=True, type=Path, help='new package search root')
    args = parser.parse_args()
    stage(args.source, args.out)
