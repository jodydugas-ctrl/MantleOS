"""Independent expectations for the finite Face event refinement."""
import unittest
from pathlib import Path
from runtime.TheCompiler import parse_anchor, audit_anchor_semantics

EXPECTED = dict(zip(
    'undo redo cut copy paste selectall z y shift-z c x v a control-insert shift-insert shift-delete virtual-copy virtual-cut virtual-paste unsupported'.split(),
    'undo redo cut copy paste select-all undo redo redo copy cut paste select-all copy paste cut copy cut paste reject'.split()))

class FaceEvents(unittest.TestCase):
    def test_total_finite_contract(self):
        rule = parse_anchor((Path(__file__).resolve().parents[1]/'examples/EditorEvents.anchor').read_text())
        self.assertEqual(set(rule.inputs['event']), set(EXPECTED))
        self.assertEqual(len(rule.table),20)
        self.assertTrue(audit_anchor_semantics(rule)['semantically_sound'])
        for event, action in EXPECTED.items():
            self.assertEqual(rule.evaluate(event),(action,'idle'))

    def test_compiled_contract_matches_every_independent_expected_command(self):
        import json, runpy, subprocess, sys
        from tempfile import TemporaryDirectory
        root=Path(__file__).resolve().parents[1]
        with TemporaryDirectory() as tmp:
            target=Path(tmp)/'events.py'
            receipt=subprocess.run([sys.executable,str(root/'runtime/TheCompiler.py'),'compile','--anchor',str(root/'examples/EditorEvents.anchor'),'--capability','editor_events','--out-code',str(target),'--out-engram',str(Path(tmp)/'events.json')],check=True,capture_output=True,text=True,timeout=60)
            self.assertTrue(json.loads(receipt.stdout)['compiled'])
            evaluate=runpy.run_path(str(target))['evaluate_anchor']
            for event,action in EXPECTED.items():self.assertEqual(evaluate(event),action)
