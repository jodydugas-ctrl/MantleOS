"""Reproduce the published Notepad archive from its exact hashed member list."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent
MANIFEST = 'PACKAGE-SHA256-MANIFEST.json'


def repack(destination):
    manifest = (ROOT / MANIFEST).read_bytes()
    rows = json.loads(manifest)['files']
    data = {MANIFEST: manifest}
    for row in rows:
        name = row['path']
        path = ROOT / name
        if name in data or path.resolve().relative_to(ROOT).as_posix() != name:
            raise ValueError('invalid or duplicate member')
        raw = path.read_bytes()
        if len(raw) != row['bytes'] or sha256(raw).hexdigest() != row['sha256']:
            raise ValueError('member changed: ' + name)
        data[name] = raw
    with ZipFile(destination, 'x') as archive:
        for name, raw in sorted(data.items()):
            info = ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, raw, compress_type=ZIP_DEFLATED)


if __name__ == '__main__':
    repack(sys.argv[1])
