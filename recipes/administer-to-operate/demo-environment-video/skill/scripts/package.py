#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Sean Galliher. MIT; see LICENSE.
"""Delivery ZIP (stored, no compression) + byte-compare against the QA master.

Standalone MP4/JPG uploads can be altered on the way to the user (boxes added, edit lists, re-save),
so always ship a stored ZIP of the verified files and check that the ZIP's copy is byte-identical.

  python3 package.py zip --out "P/deliver/<Title> - Package.zip" "P/deliver/<Title> (1440p).mp4" \\
        "P/deliver/<Title> - Captions.srt" "P/deliver/<Title> - Thumbnail.jpg" "P/deliver/<Title> - Presenter Notes.md"
  python3 package.py zip --out X.zip --dir P/player          # whole folder, paths kept relative
  python3 package.py check X.zip --master "P/deliver/<Title> (1440p).mp4"   # sha256 of member == master
  python3 package.py sha FILE ...
"""
import argparse
import hashlib
import json
import os
import sys
import zipfile


def sha(path=None, data=None):
    h = hashlib.sha256()
    if data is not None:
        h.update(data)
        return h.hexdigest()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def cmd_zip(a):
    entries = []
    for f in a.files:
        entries.append((f, os.path.basename(f)))
    if a.dir:
        for root, _, files in os.walk(a.dir):
            for fn in sorted(files):
                full = os.path.join(root, fn)
                entries.append((full, os.path.relpath(full, a.dir).replace(os.sep, '/')))
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    tmp = a.out + '.part'
    with zipfile.ZipFile(tmp, 'w', compression=zipfile.ZIP_STORED, allowZip64=True) as z:
        for src, name in entries:
            z.write(src, name)
    os.replace(tmp, a.out)
    bad = []
    with zipfile.ZipFile(a.out) as z:
        for src, name in entries:
            if sha(data=z.read(name)) != sha(src):
                bad.append(name)
    print(json.dumps({'zip': a.out, 'members': len(entries), 'bytes': os.path.getsize(a.out),
                      'byte_identical': not bad, 'mismatch': bad}, indent=1))
    return 1 if bad else 0


def cmd_check(a):
    want = sha(a.master)
    name = os.path.basename(a.member or a.master)
    with zipfile.ZipFile(a.zip) as z:
        info = z.getinfo(name)
        got = sha(data=z.read(name))
        stored = info.compress_type == zipfile.ZIP_STORED
    ok = got == want
    print(json.dumps({'member': name, 'stored': stored, 'sha256_zip': got, 'sha256_master': want,
                      'status': 'PASS' if ok else 'FAIL'}, indent=1))
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    z = sub.add_parser('zip')
    z.add_argument('--out', required=True)
    z.add_argument('--dir', default='')
    z.add_argument('files', nargs='*')
    c = sub.add_parser('check')
    c.add_argument('zip')
    c.add_argument('--master', required=True)
    c.add_argument('--member', default='')
    s = sub.add_parser('sha')
    s.add_argument('files', nargs='+')
    a = ap.parse_args()
    if a.cmd == 'zip':
        return cmd_zip(a)
    if a.cmd == 'check':
        return cmd_check(a)
    for f in a.files:
        print(sha(f), os.path.getsize(f), f)
    return 0


if __name__ == '__main__':
    sys.exit(main())
