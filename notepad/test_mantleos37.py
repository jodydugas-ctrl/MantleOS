"""MantleOS 3.7 finite policy conformance; domain oracle independent of compiled table."""
import itertools
import json
import unittest
from pathlib import Path
from unittest.mock import patch
from mantleos37 import Heart
from mantleos37.compiled_route import evaluate_anchor, ANCHOR_SOURCE
from mantleos37.route_adapter import route_action, replacement_allowed
from notepad_guard import WhiteHoleCommandGuard, CommandRejected
from notepad_document import NeutralDocument
from notepad_history import NeutralEditHistory
from notepad_files import NeutralFileSession
from notepad_input import BlackHoleEditorInput
from logical_engine import LogicalMachine

ROOT=Path(__file__).resolve().parent
RULE=ROOT/'mantleos37'/'NotepadCommandRoute.anchor'
REF=ROOT/'mantleos37'/'reference-route.anchor'
# Independently specified against the historical command groups; no table introspection.
EXPECTED={'read':'document','edit':'document','insert':'document','delete':'document',
'undo':'history','redo':'history','new':'files','open':'files','save':'files','save-as':'files',
'copy':'clipboard','cut':'clipboard','paste':'clipboard','select-all':'clipboard',
'find':'search','replace-one':'search','replace-all':'search','unsupported':'reject'}

class TestMantleOS37(unittest.TestCase):
    def test_all_72_native_policy_cases_match_independent_expectations(self):
        native=Heart.parse_anchor(RULE.read_text())
        self.assertEqual(len(native.table),72)
        for a,d,c in itertools.product(EXPECTED,('clean','dirty'),('no','yes')):
            want='reject_discard' if a in ('new','open') and d=='dirty' and c=='no' else EXPECTED[a]
            self.assertEqual(native.evaluate(a,d,c),(want,'idle'))
            self.assertEqual(evaluate_anchor(a,d,c),want)

    def test_one_reachable_state_and_reference_equivalence(self):
        native=Heart.parse_anchor(RULE.read_text())
        ref=Heart.parse_anchor(REF.read_text())
        self.assertTrue(Heart.compare_anchors(native,ref)['equivalent'])
        self.assertEqual(Heart.minimize_anchor(native)['minimal_states'],1)
        self.assertTrue(Heart.audit_anchor_semantics(native)['semantically_sound'])

    def test_compiled_organ_is_bound_to_exact_native_source(self):
        self.assertEqual(ANCHOR_SOURCE,RULE.read_text())
        self.assertEqual(set(EXPECTED)-{'unsupported'},WhiteHoleCommandGuard.supported_actions)
        self.assertEqual(set(EXPECTED)-{'unsupported'},set(LogicalMachine().clauses))

    def test_bad_native_rule_has_shortest_counterexample(self):
        source=RULE.read_text().replace('on * edit * * -> document idle','on * edit * * -> history idle')
        result=Heart.compare_anchors(Heart.parse_anchor(source),Heart.parse_anchor(REF.read_text()))
        self.assertFalse(result['equivalent'])
        self.assertIsNotNone(result['witness'])

    def test_unsupported_and_invalid_actions_fail_closed(self):
        for action in ('unsupported','invented','EDIT',None,True,[],{}):
            self.assertEqual(route_action(action),'reject')
            self.assertEqual(LogicalMachine().send(action)['outcome'],'REJECTED_BY_GATE')

    def test_discard_policy_preserves_actual_and_virtual_state(self):
        m=LogicalMachine('a');m.send('edit','b')
        before=m.logical_state()
        self.assertEqual(m.send('new',{'discard':False})['outcome'],'REJECTED_BY_GATE')
        self.assertEqual(before,m.logical_state())
        self.assertEqual(m.send('new',{'discard':True})['state']['text'],'')
        self.assertFalse(replacement_allowed('open',True,False))
        self.assertTrue(replacement_allowed('open',False,False))

    def test_no_route_is_equivalent_to_full_authorization(self):
        m=LogicalMachine('note')
        self.assertEqual(m.send('save')['outcome'],'REJECTED_BY_GATE')
        self.assertEqual(m.send('insert',{'offset':999,'text':'x'})['outcome'],'REJECTED_BY_GATE')
        self.assertEqual(m.send('copy',{'start':0,'end':0})['outcome'],'REJECTED_BY_GATE')
        self.assertEqual(m.text,'note')

    def test_actual_desktop_guard_uses_native_route(self):
        doc=NeutralDocument(); guard=WhiteHoleCommandGuard()
        # A fault injected into native eligibility must stop rather than silently fall back.
        with patch('notepad_guard.route_action',return_value='reject'):
            with self.assertRaises(CommandRejected):
                guard.execute(BlackHoleEditorInput.receive('edit','not committed'),doc)
        self.assertEqual(doc.snapshot().text,'')

    def test_shell_trace_labels_native_route_without_claiming_real_effect(self):
        m=LogicalMachine('abc');r=m.send('find',{'query':'b','start':0,'match_case':True,'wrap':False,'backwards':False})
        self.assertEqual(r['trace']['native_route'],'search')
        self.assertEqual(r['result']['selection'],[1,2])
        self.assertEqual(r['trace']['effect_scope'],'VIRTUAL_IN_MEMORY_ONLY')

    def test_local_trace_verifier_accepts_all_72_actual_compiled_outputs(self):
        import subprocess, sys
        report=json.loads(subprocess.check_output([sys.executable,str(ROOT/'mantleos37/reproduce_heart.py')],text=True,timeout=90))
        self.assertEqual((report['trace']['verdict'],report['trace']['steps_checked']),('valid',72))
        self.assertEqual(report['trace']['source'],'admitted')
        self.assertEqual(report['negative']['first_mismatch']['tick'],1)

    def test_local_trace_verifier_detects_drift_and_rejects_malformed_input(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            heart=Heart.Heart(Path(tmp))
            self.assertEqual(heart.validate_trace('parity',[{'inputs':['1'],'output':'wrong'}])['verdict'],'drift_detected')
            with self.assertRaises(Heart.MantleError):heart.validate_trace('parity',[])

if __name__=='__main__': unittest.main()
