#!/usr/bin/env python3
"""Build the plugin ZIP for hosted upload. The same files always give the same bytes.

Usage: python3 tools/build_zip.py [output.zip]
       python3 tools/build_zip.py --compare released.zip
"""
import sys
import zipfile
from pathlib import Path

PLUGIN = Path(__file__).resolve().parent.parent / "plugins/litigation-workbench"


def contents():
    paths = sorted(p for p in PLUGIN.rglob("*") if p.is_file() and p.name != ".DS_Store")
    return {p.relative_to(PLUGIN).as_posix(): p.read_bytes() for p in paths}


def build(output):
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in contents().items():
            info = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, data)


def compare(released):
    with zipfile.ZipFile(released) as archive:
        old = {n: archive.read(n) for n in archive.namelist() if not n.endswith("/")}
    new = contents()
    return sorted(n for n in old.keys() | new.keys() if old.get(n) != new.get(n))


if __name__ == "__main__":
    if sys.argv[1:2] == ["--compare"]:
        changed = compare(sys.argv[2])
        print("\n".join(f"differs: {n}" for n in changed) or "The ZIP matches the plugin directory.")
        sys.exit(bool(changed))
    target = Path(sys.argv[1] if len(sys.argv) > 1 else "litigation-workbench.zip")
    build(target)
    print(target)
