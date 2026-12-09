#!/usr/bin/env python3
"""Makes Chromium's jdk 3pp scripts build on a linux-aarch64 host.

Usage: patch_for_aarch64.py <dir holding build/3pp_common and third_party/jdk/3pp>

Exact string replacements, each asserted, so a change upstream fails the
build here instead of silently producing an x86-only or mismatched binary.
"""

import pathlib
import sys

root = pathlib.Path(sys.argv[1])

EDITS = {
    # Chromium only packages linux-amd64 and mac-arm64; add Temurin's
    # linux-aarch64 tarball (3pp.py's linux branch handles the rest).
    'third_party/jdk/3pp/3pp.py': [(
        "        return r'jdk_x64_linux_.*\\.tar\\.gz$'\n",
        "        return r'jdk_x64_linux_.*\\.tar\\.gz$'\n"
        "    if platform == 'linux-aarch64':\n"
        "        return r'jdk_aarch64_linux_.*\\.tar\\.gz$'\n",
    )],
    # graalvm.py always adds -march=x86-64-v2 -H:CPUFeatures=AVX,...; on
    # aarch64 keep native-image's default -march (runs on any Apple Silicon).
    'build/3pp_common/graalvm.py': [(
        "            if not any(\n"
        "                a.startswith('-march=') for a in extra_native_image_args\n",
        "            if os.uname().machine == 'x86_64' and not any(\n"
        "                a.startswith('-march=') for a in extra_native_image_args\n",
    )],
}

for rel, edits in EDITS.items():
    path = root / rel
    text = path.read_text(encoding='utf-8')
    for old, new in edits:
        if text.count(old) != 1:
            sys.exit(f'{rel}: expected exactly one match for:\n{old}')
        text = text.replace(old, new)
    path.write_text(text, encoding='utf-8')
    print(f'patched {rel}')
