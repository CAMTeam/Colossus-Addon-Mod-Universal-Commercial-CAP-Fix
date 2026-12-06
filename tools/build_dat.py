#!/usr/bin/env python3
"""Assemble SimCity 4 .dat (DBPF) packages from the text sources in this repository.

Every entry is a file with a matching ``.TGI`` file (Type, Group, Instance on three lines):

* ``*.txt`` with an ``EQZT1###`` header -> binary exemplar / cohort (``EQZB1###`` / ``CQZB1###``);
  the ``ParentCohort`` key is read as Group, Instance, Type and written as Type, Group, Instance
* ``*.txt`` with type 0x2026960B        -> LTEXT (UTF-16)
* any other file                        -> copied as-is (e.g. ``.lua``)

Exemplars and cohorts are QFS-compressed and listed in a Directory (DIR) entry, as in the
released files. An optional ``DBPF.ini`` in a .dat source folder sets the dates written in
the DBPF header (``created`` / ``modified``, Unix time); with it the .dat is rebuilt byte
for byte. Without it the current time is used.

Usage
-----
    python tools/build_dat.py                         # build every .dat into ./build
    python tools/build_dat.py "0 Universal Fixes/CAM_Universal_CAP_Fix_Vanilla"
    python tools/build_dat.py SRC_DIR -o out/My.dat   # build one .dat to a given path

A .dat source folder is a folder whose subfolders (Exemplar, Cohort, LTEXT, ...) hold the
entries. It can sit at the repository root (``<Name>``) or inside a subfolder
(``<Folder>/<Name>``). With no ``-o`` it is written to ``build/CAM/<Name>.dat`` or
``build/CAM/<Folder>/<Name>.dat``, the same layout as the release archive, so the
``CAM`` folder can be copied straight into the Plugins folder.

Requires Python 3.8+ and no third-party modules.
"""
import argparse
import os
import re
import struct
import sys
import time

TYPE_LTEXT = 0x2026960B
TYPE_EXEMPLAR = 0x6534284A
TYPE_COHORT = 0x05342861
TYPE_DIR = 0xE86B1EEF
DIR_TGI = (TYPE_DIR, 0xE86B1EEF, 0x286B1F03)
QFS_MAX_OFFSET = 131072
QFS_TAIL = 8  # no match starts in the last QFS_TAIL bytes, like the tool that made the released files

# text type name -> (binary value type, struct format)
VALUE_TYPES = {
    "uint8": (0x01, "B"), "uint16": (0x02, "H"), "uint32": (0x03, "I"),
    "sint32": (0x07, "I"), "sint64": (0x08, "Q"), "float32": (0x09, "f"),
    "bool": (0x0B, "B"), "string": (0x0C, None),
}
MASKS = {"B": 0xFF, "H": 0xFFFF, "I": 0xFFFFFFFF, "Q": 0xFFFFFFFFFFFFFFFF}

PROP_RE = re.compile(r'^(0x[0-9A-Fa-f]{1,8})\s*:\s*\{"(.*?)"\}\s*=\s*(\w+)\s*:\s*(\d+)\s*:\s*\{(.*)\}\s*$')


class BuildError(Exception):
    pass


def parse_int(text):
    value = int(text.strip(), 0)
    return value


def encode_exemplar(text, where):
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    if not lines or lines[0][:4] not in ("EQZT", "CQZT"):
        raise BuildError(f"{where}: missing EQZT1### / CQZT1### header")
    kind = lines[0][0]  # 'E' exemplar, 'C' cohort
    parent = (0, 0, 0)  # Type, Group, Instance, the order of the binary format
    declared = None
    props = []
    for n, line in enumerate(lines[1:], start=2):
        if line.startswith("ParentCohort"):
            # Text exemplars list the parent cohort key as Group, Instance, Type
            # (a quirk of the Maxis format), not as Type, Group, Instance.
            values = [parse_int(x) for x in re.findall(r"0x[0-9A-Fa-f]+", line)]
            if len(values) != 3:
                raise BuildError(f"{where}:{n}: ParentCohort needs 3 values (Group, Instance, Type)")
            group, instance, type_id = values
            parent = (type_id, group, instance)
            continue
        if line.startswith("PropCount"):
            declared = parse_int(line.split("=", 1)[1])
            continue
        m = PROP_RE.match(line)
        if not m:
            raise BuildError(f"{where}:{n}: cannot parse line: {line}")
        pid, _name, tname, reps, body = m.groups()
        tkey = tname.lower()
        if tkey not in VALUE_TYPES:
            raise BuildError(f"{where}:{n}: unknown value type {tname}")
        vt, fmt = VALUE_TYPES[tkey]
        out = struct.pack("<I", parse_int(pid)) + struct.pack(">H", vt)
        reps = int(reps)
        if fmt is None:  # string: always stored as a list of characters
            s = body.strip()
            if len(s) < 2 or s[0] != '"' or s[-1] != '"':
                raise BuildError(f"{where}:{n}: string value must be quoted")
            raw = s[1:-1].encode("latin-1")
            out += b"\x80\x00\x00" + struct.pack("<I", len(raw)) + raw
        else:
            items = [v.strip() for v in body.split(",")] if body.strip() else []
            vals = []
            for v in items:
                if tkey == "float32":
                    vals.append(float(v))
                elif tkey == "bool":
                    vals.append(1 if v.lower() in ("true", "1", "0x01") else 0)
                else:
                    vals.append(parse_int(v) & MASKS[fmt])
            if reps == 0:
                if len(vals) != 1:
                    raise BuildError(f"{where}:{n}: Reps 0 requires exactly one value")
                out += b"\x00\x00\x00"
            else:
                if len(vals) != reps:
                    raise BuildError(f"{where}:{n}: Reps is {reps} but {len(vals)} values given")
                out += b"\x80\x00\x00" + struct.pack("<I", len(vals))
            out += struct.pack("<" + fmt * len(vals), *vals)
        props.append(out)
    if declared is not None and declared != len(props):
        raise BuildError(f"{where}: PropCount is {declared} but {len(props)} properties found")
    head = (kind + "QZB1###").encode("ascii")
    return head + struct.pack("<4I", *parent, len(props)) + b"".join(props)


def encode_ltext(text):
    if text.endswith("\n"):
        text = text[:-1]
    raw = text.encode("utf-16-le")
    return struct.pack("<H", len(raw) // 2) + b"\x00\x10" + raw


def qfs_compress(data):
    """Compress with QFS (RefPack), the compression of SC4 .dat entries.

    Greedy: at each position the longest match wins, the nearest one on a tie. This gives
    the same bytes as the released files.
    """
    n = len(data)
    out = bytearray()
    chains = {}  # 3-byte prefix -> positions, nearest last
    lit = 0      # start of the literals not yet written
    pos = 0

    def add(i):
        if i + 3 <= n:
            chains.setdefault(data[i:i + 3], []).append(i)

    def literals(upto):
        nonlocal lit
        while upto - lit > 3:
            k = min((upto - lit) // 4 * 4, 112)
            out.append(0xE0 + (k - 4) // 4)
            out.extend(data[lit:lit + k])
            lit += k

    while pos < n:
        best, boff = 0, 0
        if pos < n - QFS_TAIL:
            for cand in reversed(chains.get(data[pos:pos + 3], ())):
                off = pos - cand
                if off > QFS_MAX_OFFSET:
                    break
                length = 0
                while pos + length < n and length < 1028 and data[cand + length] == data[pos + length]:
                    length += 1
                if length > best:
                    best, boff = length, off
        if best < 3 or (boff > 1024 and best < 4) or (boff > 16384 and best < 5):
            add(pos)
            pos += 1
            continue
        literals(pos)
        plain, off = pos - lit, boff - 1
        if best <= 10 and boff <= 1024:
            out += bytes([((off >> 3) & 0x60) | ((best - 3) << 2) | plain, off & 0xFF])
        elif best <= 67 and boff <= 16384:
            out += bytes([0x80 | (best - 4), (plain << 6) | (off >> 8), off & 0xFF])
        else:
            out += bytes([0xC0 | ((off >> 12) & 0x10) | (((best - 5) >> 6) & 0x0C) | plain,
                          (off >> 8) & 0xFF, off & 0xFF, (best - 5) & 0xFF])
        out += data[lit:pos]
        for i in range(pos, pos + best):
            add(i)
        pos += best
        lit = pos
    literals(n)
    out.append(0xFC + (n - lit))
    out += data[lit:n]
    body = b"\x10\xfb" + struct.pack(">I", n)[1:] + bytes(out)
    # The size field holds the entry length + 4, as written by the tool that made the released
    # files; the game does not read it.
    return struct.pack("<I", len(body) + 8) + body


def read_header_dates(src):
    """Return (created, modified) from DBPF.ini in a .dat source folder, or None."""
    path = os.path.join(src, "DBPF.ini")
    if not os.path.isfile(path):
        return None
    values = {}
    for n, line in enumerate(open(path, encoding="ascii"), start=1):
        line = line.split(";", 1)[0].strip()
        if not line:
            continue
        key, sep, value = line.partition("=")
        if not sep or key.strip() not in ("created", "modified"):
            raise BuildError(f"{path}:{n}: expected created = <unix time> or modified = <unix time>")
        values[key.strip()] = int(value.strip(), 0)
    if set(values) != {"created", "modified"}:
        raise BuildError(f"{path}: needs both created and modified")
    return values["created"], values["modified"]


def read_tgi(path):
    parts = open(path, encoding="ascii").read().split()
    if len(parts) != 3:
        raise BuildError(f"{path}: expected 3 hex values (Type, Group, Instance)")
    return tuple(int(p, 16) for p in parts)


def collect_entries(src):
    entries = {}
    for root, dirs, files in os.walk(src):
        dirs.sort()
        for f in sorted(files):
            if not f.endswith(".TGI"):
                continue
            tgi_path = os.path.join(root, f)
            data_path = tgi_path[:-4]
            if not os.path.isfile(data_path):
                raise BuildError(f"{tgi_path}: no matching data file")
            tgi = read_tgi(tgi_path)
            if tgi in entries:
                raise BuildError(f"duplicate TGI {tgi_str(tgi)} in {data_path}")
            raw = open(data_path, "rb").read()
            if tgi == DIR_TGI:
                raise BuildError(f"{data_path}: the DIR entry is written by the build, remove it")
            if raw[:4] in (b"EQZT", b"CQZT"):
                data = encode_exemplar(raw.decode("utf-8"), data_path)
            elif tgi[0] == TYPE_LTEXT and data_path.endswith(".txt"):
                data = encode_ltext(raw.decode("utf-8"))
            else:
                data = raw
            entries[tgi] = data
    if not entries:
        raise BuildError(f"{src}: no entries found (no .TGI files)")
    return entries


def tgi_str(tgi):
    return "0x%08X-0x%08X-0x%08X" % tgi


def write_dbpf(entries, out_path, dates=None):
    """Write a DBPF 1.0 package with a 7.0 index (the SC4 format).

    Exemplars and cohorts are QFS-compressed when that makes them smaller; the DIR entry that
    lists the compressed entries comes first.
    """
    created, modified = dates or (int(time.time()),) * 2
    header_size = 96
    stored = []
    directory = bytearray()
    for tgi in sorted(entries):
        data = entries[tgi]
        if data[:8] in (b"EQZB1###", b"CQZB1###") and len(data) < (1 << 24):
            packed = qfs_compress(data)
            if len(packed) < len(data):
                directory += struct.pack("<4I", *tgi, len(data))
                data = packed
        stored.append((tgi, data))
    if directory:
        stored.insert(0, (DIR_TGI, bytes(directory)))
    body = bytearray()
    index = bytearray()
    for tgi, data in stored:
        index += struct.pack("<5I", *tgi, header_size + len(body), len(data))
        body += data
    index_offset = header_size + len(body)
    header = struct.pack(
        "<4s2I12x2I8I",
        b"DBPF", 1, 0,          # magic, major, minor
        created, modified,      # dates
        7, len(stored),         # index major version, entry count
        index_offset, len(index),
        0, 0, 0,                # holes: count, offset, size
        0,                      # index minor version
    )
    header += b"\x00" * (header_size - len(header))
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "wb") as fh:
        fh.write(header + body + index)


def is_dat_folder(path):
    """True if a direct subfolder of ``path`` contains .TGI files."""
    for sub in os.listdir(path):
        sp = os.path.join(path, sub)
        if os.path.isdir(sp) and any(f.endswith(".TGI") for f in os.listdir(sp)):
            return True
    return False


def find_dat_folders(repo):
    """Return (folder, name, path) for every .dat source folder; folder is "" at the root."""
    result = []
    for top in sorted(os.listdir(repo)):
        tdir = os.path.join(repo, top)
        if not os.path.isdir(tdir) or top.startswith(".") or top in ("tools", "build", "package"):
            continue
        if is_dat_folder(tdir):
            result.append(("", top, tdir))
            continue
        for name in sorted(os.listdir(tdir)):
            ndir = os.path.join(tdir, name)
            if os.path.isdir(ndir) and is_dat_folder(ndir):
                result.append((top, name, ndir))
    return result


def build(src, out_path):
    entries = collect_entries(src)
    write_dbpf(entries, out_path, read_header_dates(src))
    print(f"{out_path}  ({len(entries)} entries)")


def main():
    repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ap = argparse.ArgumentParser(description="Assemble SimCity 4 .dat files from text sources.")
    ap.add_argument("src", nargs="*", help=".dat source folder(s); default: all of them")
    ap.add_argument("-o", "--output", help="output .dat path (only with a single source folder)")
    ap.add_argument("-b", "--build-dir", default=os.path.join(repo, "build"),
                    help="output root when -o is not given (default: ./build)")
    args = ap.parse_args()

    if args.output and len(args.src) != 1:
        ap.error("-o/--output needs exactly one source folder")
    try:
        if args.output:
            build(args.src[0], args.output)
            return 0
        if args.src:
            targets = []
            for s in args.src:
                s = os.path.abspath(s)
                parent = os.path.dirname(s)
                folder = "" if os.path.samefile(parent, repo) else os.path.basename(parent)
                targets.append((folder, os.path.basename(s), s))
        else:
            targets = find_dat_folders(repo)
        for folder, name, src in targets:
            build(src, os.path.join(args.build_dir, "CAM", folder, name + ".dat"))
    except BuildError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
