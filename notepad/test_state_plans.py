"""Prepared owner plans: no mutation on structural refusal, no duplicate restore."""
from copy import deepcopy
import unittest
from unittest.mock import patch
from notepad_document import STATE_PLANS, NeutralDocument
from notepad_guard import WhiteHoleCommandGuard, CommandRejected
from notepad_history import NeutralEditHistory
from notepad_input import BlackHoleEditorInput


class StatePlanTests(unittest.TestCase):
    def setUp(self):
        self.doc = NeutralDocument('a')
        self.hist = NeutralEditHistory(self.doc, 2)
        self.guard = WhiteHoleCommandGuard()

    def act(self, action, payload=None):
        return self.guard.execute(BlackHoleEditorInput.receive(action, payload), self.doc, self.hist)

    def state(self):
        return self.doc.snapshot(), self.hist.snapshot(), tuple(self.hist._undo), tuple(self.hist._redo)

    def test_restore_reuses_native_proposal(self):
        self.act('edit', 'b')
        self.act('edit', 'c')
        with patch('notepad_document.replace_document', side_effect=AssertionError('duplicate replacement')) as duplicate:
            self.assertEqual(self.act('undo').text, 'b')
            self.assertEqual(self.act('undo').text, 'a')
            self.assertEqual(self.act('redo').text, 'b')
            duplicate.assert_not_called()
        self.assertEqual(self.doc.snapshot().revision, 5)
        self.assertEqual(self.hist.snapshot().expected_revision, 5)
        self.assertEqual(self.hist._undo, [('a', 'b')])
        self.assertEqual(self.hist._redo, [('b', 'c')])

    def test_invalid_late_step_refuses_before_owner_commit(self):
        self.act('edit', 'b')
        before = self.state()
        for name, call in [('edit', lambda: self.act('edit', 'c')),
                           ('clean', lambda: self.doc.load_clean_text('loaded', history=self.hist)),
                           ('restore', lambda: self.act('undo'))]:
            for fault in ('reference', 'arity', 'grant'):
                plan = deepcopy(STATE_PLANS[name])
                if fault == 'reference': plan['steps'].append(['late', 'missing'])
                elif fault == 'arity': plan['steps'][-1].append('out')
                else: plan['steps'].pop(); plan['return'] = plan['steps'][-1][0]
                with patch.dict(STATE_PLANS, {name: plan}):
                    with self.assertRaises(ValueError): call()
                self.assertEqual(self.state(), before)

    def test_declared_order_drives_preparation(self):
        self.act('edit', 'b')
        calls = []
        snapshot = self.doc.snapshot
        from notepad_document import project_document
        plan = deepcopy(STATE_PLANS['edit'])
        plan['steps'][0], plan['steps'][1] = plan['steps'][1], plan['steps'][0]
        with patch.dict(STATE_PLANS, edit=plan), patch.object(self.doc, 'snapshot', side_effect=lambda: (calls.append('snapshot'), snapshot())[1]), patch('notepad_document.project_document', side_effect=lambda *args: (calls.append('project'), project_document(*args))[1]):
            self.doc.replace_text('c', history=self.hist)
        self.assertEqual(calls[0], 'project')
        self.assertEqual(self.doc.snapshot().text, 'c')
        self.assertEqual(self.hist.snapshot().expected_revision, 2)
