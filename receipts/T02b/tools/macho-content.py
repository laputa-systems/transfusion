#!/usr/bin/env python3
"""B1 Mach-O content comparison helper (uncommitted workdir tool).

Reports, for each thin Mach-O file:
  - raw sha256
  - buildlib normalized sha256 (LC_UUID payload and LC_CODE_SIGNATURE tail zeroed)
  - "content" sha256: additionally zeroes the code-signature size fields that only
    reflect the ad-hoc signature identifier (__LINKEDIT filesize, LC_CODE_SIGNATURE
    dataoff/datasize), so images whose compiled bytes are identical compare equal
    even when macOS codesign embedded a different identifier string.
  - location of any bytes that still differ between consecutive files after the
    content zeroing.
"""
import hashlib
import struct
import sys

LC_SEGMENT_64 = 0x19
LC_UUID = 0x1B
LC_CODE_SIGNATURE = 0x1D


def parse(data):
    magic = struct.unpack_from("<I", data, 0)[0]
    assert magic == 0xFEEDFACF, hex(magic)
    ncmds = struct.unpack_from("<I", data, 16)[0]
    off = 32
    uuids = []
    datasize_fields = []
    sig_tail = None
    for _ in range(ncmds):
        cmd, cmdsize = struct.unpack_from("<II", data, off)
        if cmd == LC_UUID:
            uuids.append((off + 8, 16))
        elif cmd == LC_CODE_SIGNATURE:
            dataoff, datasize = struct.unpack_from("<II", data, off + 8)
            datasize_fields.append(off + 12)  # datasize field
            sig_tail = (dataoff, datasize)
        elif cmd == LC_SEGMENT_64:
            segname = data[off + 8:off + 24].rstrip(b"\0")
            if segname == b"__LINKEDIT":
                # segment_command_64: fileoff at +40, filesize at +48
                datasize_fields.append(off + 48)
        off += cmdsize
    return uuids, datasize_fields, sig_tail


def normalize(data, extra_sizes):
    ranges = []
    uuids, size_fields, sig_tail = parse(data)
    ranges.extend(uuids)
    if sig_tail:
        ranges.append(sig_tail)
    if extra_sizes:
        ranges.extend((f, 4) for f in size_fields)
    out = bytearray(data)
    for start, length in ranges:
        out[start:start + length] = b"\0" * length
    return bytes(out)


def main(paths):
    for path in paths:
        data = open(path, "rb").read()
        norm = normalize(data, extra_sizes=False)
        content = normalize(data, extra_sizes=True)
        print(f"path: {path}")
        print(f"size: {len(data)}")
        print(f"raw_sha256: {hashlib.sha256(data).hexdigest()}")
        print(f"normalized_sha256: {hashlib.sha256(norm).hexdigest()}")
        print(f"content_sha256: {hashlib.sha256(content).hexdigest()}")
    # byte-level diff of content-normalized images
    blobs = [normalize(open(p, "rb").read(), extra_sizes=True) for p in paths]
    base_path, base = paths[0], blobs[0]
    for path, blob in zip(paths[1:], blobs[1:]):
        if len(blob) != len(base):
            print(f"diff {base_path} vs {path}: length {len(base)} vs {len(blob)}")
            continue
        diffs = [i for i, (a, b) in enumerate(zip(base, blob)) if a != b]
        if not diffs:
            print(f"diff {base_path} vs {path}: identical content bytes "
                  f"({len(base)} bytes, signature uuid/tail and size fields zeroed)")
        else:
            print(f"diff {base_path} vs {path}: {len(diffs)} differing bytes; "
                  f"first offsets {[hex(i) for i in diffs[:16]]}")


if __name__ == "__main__":
    main(sys.argv[1:])
