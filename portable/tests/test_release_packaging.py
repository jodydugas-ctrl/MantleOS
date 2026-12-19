"""Same declared files produce identical portable archive bytes despite mtime drift."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from scripts import package_release as pack

class ReleasePackagingTests(unittest.TestCase):
    def test_reproducible_zip_and_manifest(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); dist=root/'dist'; path=root/'sample.txt'; path.write_bytes(b'Anchor\n')
            archive=dist/'MantleOS_Portable.zip'; sums=dist/'SHA256SUMS.txt'
            with patch.multiple(pack,ROOT=root,DIST=dist,ZIP_PATH=archive,SUMS_PATH=sums,INCLUDE_FILES=['sample.txt']):
                pack.main(); expected=archive.read_bytes(),sums.read_bytes()
                os.utime(path,(1700000000,1700000000)); path.chmod(0o755)
                pack.main(); self.assertEqual(expected,(archive.read_bytes(),sums.read_bytes()))
