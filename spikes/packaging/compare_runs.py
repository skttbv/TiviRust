#!/usr/bin/env python3
"""Compare two packaging-spike build output directories byte for byte.

Usage:
    python3 spikes/packaging/compare_runs.py DIR_A DIR_B

Each directory is a build output directory produced by build.sh (for example
local/wave2-ffi/artifacts/packaging/run1). The script compares, for both ABIs:

* the signed APK: size, SHA-256, `cmp`-style differing byte positions and
  whether every difference falls inside the APK Signing Block (v2), plus
  per-ZIP-entry uncompressed SHA-256, CRC, compressed size, order and ZIP
  timestamps;
* the unsigned APK (AGP output before external signing): size, SHA-256 and
  per-entry content.

Only the Python standard library is used. No network. Exit code 0 means the
report was produced (not that the builds match); read the printed verdict.
"""

from __future__ import annotations

import hashlib
import struct
import sys
import zipfile
from pathlib import Path

ABIS = ("arm64-v8a", "armeabi-v7a")
APK_NAME = "tivirust-packaging-spike-{abi}.apk"
UNSIGNED_NAME = "unsigned/tivirust-packaging-spike-{abi}-unsigned.apk"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def signing_block_range(data: bytes) -> tuple[int, int] | None:
    """Return (start, end) of the APK Signing Block, or None if absent."""
    eocd = data.rfind(b"PK\x05\x06")
    if eocd < 0 or eocd + 22 > len(data):
        return None
    cd_size, cd_offset = struct.unpack_from("<II", data, eocd + 12)
    if cd_offset < 24 or cd_offset > len(data):
        return None
    if data[cd_offset - 16 : cd_offset] != b"APK Sig Block 42":
        return None
    size = struct.unpack_from("<Q", data, cd_offset - 24)[0]
    start = cd_offset - size - 8
    if start < 0 or cd_offset - cd_size < start:
        return None
    return start, cd_offset


def zip_summary(path: Path) -> list[dict]:
    with zipfile.ZipFile(path) as archive:
        rows = []
        for info in archive.infolist():
            rows.append(
                {
                    "name": info.filename,
                    "date_time": info.date_time,
                    "crc": info.CRC,
                    "compress_size": info.compress_size,
                    "file_size": info.file_size,
                    "compress_type": info.compress_type,
                    "content_sha256": sha256_bytes(archive.read(info)),
                }
            )
        return rows


def compare_zip(label: str, path_a: Path, path_b: Path) -> bool:
    rows_a = zip_summary(path_a)
    rows_b = zip_summary(path_b)
    names_a = [row["name"] for row in rows_a]
    names_b = [row["name"] for row in rows_b]
    same_order = names_a == names_b
    by_name_a = {row["name"]: row for row in rows_a}
    by_name_b = {row["name"]: row for row in rows_b}
    content_diffs = [name for name in names_a if by_name_a[name]["content_sha256"] != by_name_b.get(name, {}).get("content_sha256")]
    metadata_diffs = [
        name
        for name in names_a
        if name in by_name_b
        and (
            by_name_a[name]["crc"],
            by_name_a[name]["compress_size"],
            by_name_a[name]["file_size"],
            by_name_a[name]["compress_type"],
            by_name_a[name]["date_time"],
        )
        != (
            by_name_b[name]["crc"],
            by_name_b[name]["compress_size"],
            by_name_b[name]["file_size"],
            by_name_b[name]["compress_type"],
            by_name_b[name]["date_time"],
        )
    ]
    same = same_order and not content_diffs and not metadata_diffs
    print(f"  {label}: entries={len(rows_a)}/{len(rows_b)} same_order={same_order} "
          f"content_diffs={len(content_diffs)} metadata_diffs={len(metadata_diffs)} "
          f"=> {'IDENTICAL ENTRY CONTENT' if same else 'DIFFERENT'}")
    print(f"    timestamps: {sorted({row['date_time'] for row in rows_a})} / "
          f"{sorted({row['date_time'] for row in rows_b})}")
    for name in content_diffs[:10]:
        print(f"    content diff: {name}")
    for name in metadata_diffs[:10]:
        print(f"    metadata diff: {name}")
    return same


def compare_file(label: str, path_a: Path, path_b: Path) -> None:
    if not path_a.is_file() or not path_b.is_file():
        print(f"  {label}: MISSING ({path_a.exists()=}, {path_b.exists()=})")
        return
    data_a, data_b = path_a.read_bytes(), path_b.read_bytes()
    digest_a, digest_b = sha256_bytes(data_a), sha256_bytes(data_b)
    print(f"  {label}: bytes {len(data_a)} / {len(data_b)}; sha256 {digest_a} / {digest_b}; "
          f"byte-identical={data_a == data_b}")
    if data_a == data_b:
        return
    count = min(len(data_a), len(data_b))
    diffs = [index for index in range(count) if data_a[index] != data_b[index]]
    if diffs:
        print(f"    differing bytes: {len(diffs)}; first={diffs[0]}; last={diffs[-1]}")
        block_a = signing_block_range(data_a)
        block_b = signing_block_range(data_b)
        print(f"    APK Signing Block: {block_a} / {block_b}")
        if block_a and block_b:
            inside = all(block_a[0] <= i < block_a[1] and block_b[0] <= i < block_b[1] for i in diffs)
            same_prefix = data_a[: block_a[0]] == data_b[: block_b[0]]
            same_central = data_a[block_a[1] :] == data_b[block_b[1] :]
            print(f"    all diffs inside signing block={inside}; "
                  f"prefix identical={same_prefix}; central directory+EOCD identical={same_central}")


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print(__doc__.strip().splitlines()[2], file=sys.stderr)
        return 2
    dir_a, dir_b = Path(argv[1]), Path(argv[2])
    print(f"compare_runs: A={dir_a} B={dir_b}")
    for abi in ABIS:
        print(f"\n== {abi} ==")
        apk_a, apk_b = dir_a / APK_NAME.format(abi=abi), dir_b / APK_NAME.format(abi=abi)
        compare_file("signed APK", apk_a, apk_b)
        if apk_a.is_file() and apk_b.is_file():
            compare_zip("signed APK entries", apk_a, apk_b)
        unsigned_a = dir_a / UNSIGNED_NAME.format(abi=abi)
        unsigned_b = dir_b / UNSIGNED_NAME.format(abi=abi)
        compare_file("unsigned APK (before external apksigner)", unsigned_a, unsigned_b)
        if unsigned_a.is_file() and unsigned_b.is_file():
            compare_zip("unsigned APK entries", unsigned_a, unsigned_b)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
