"""Independent finite-policy oracle, including all refusal priorities."""
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
import runpy
import subprocess
import sys
import unittest
from runtime.TheCompiler import parse_anchor, audit_anchor_semantics

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT/'examples/FileWritePolicy.anchor'


def expected(kind, overwrite, associated):
    if kind == 'link': return 'reject-link'
    if kind == 'other': return 'reject-type'
    if kind == 'regular':
        if overwrite == 'no': return 'reject-overwrite'
        return 'digest' if associated == 'yes' else 'allow'
    return 'reject-missing' if associated == 'yes' else 'allow'


class FileWritePolicyTests(unittest.TestCase):
    def test_native_and_compiled_all_observations(self):
        rule = parse_anchor(SOURCE.read_text())
        self.assertEqual(len(rule.table), 16)
        self.assertTrue(audit_anchor_semantics(rule)['semantically_sound'])
        with TemporaryDirectory() as tmp:
            target = Path(tmp)/'policy.py'
            subprocess.run([sys.executable, '-I', str(ROOT/'runtime/TheCompiler.py'), 'compile',
                '--anchor', str(SOURCE), '--capability', 'file_write_policy', '--out-code', str(target),
                '--out-engram', str(Path(tmp)/'policy.json')], check=True, capture_output=True, timeout=60)
            evaluate = runpy.run_path(str(target))['evaluate_anchor']
            for args in product(('missing','regular','link','other'), ('no','yes'), ('no','yes')):
                want = expected(*args)
                self.assertEqual(rule.evaluate(*args), (want, 'idle'))
                self.assertEqual(evaluate(*args), want)
