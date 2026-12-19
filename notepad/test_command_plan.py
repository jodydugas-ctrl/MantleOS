"""Actual Notepad command plans; deliberately corrupt trusted fixtures only."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from notepad_guard import COMMANDS, CommandRejected
from notepad_surface import NeutralEditorSurface


class ApplicationPlanTests(unittest.TestCase):
    def test_all_17_declarations_in_one_journey(self):
        s = NeutralEditorSurface(); s.enable_files(); s.enable_search()
        clipboard = ['X']
        s.enable_clipboard(lambda: clipboard[0], lambda value: clipboard.__setitem__(0,value))
        seen=set()
        def run(action, payload=None):
            seen.add(action)
            return s.dispatch(action,payload)
        with TemporaryDirectory() as folder:
            path = Path(folder)/'out.txt'
            self.assertEqual(run('read').text,'')
            self.assertEqual(run('edit','ab').text,'ab')
            self.assertEqual(run('insert',{'offset':2,'text':'c'}).text,'abc')
            self.assertEqual(run('delete',{'start':2,'end':3}).text,'ab')
            self.assertEqual(run('undo').text,'abc')
            self.assertEqual(run('redo').text,'ab')
            self.assertEqual(run('select-all').end,2)
            self.assertEqual(run('copy',{'start':0,'end':1}).text,'ab')
            self.assertEqual(clipboard[0],'a')
            self.assertEqual(run('cut',{'start':0,'end':1}).text,'b')
            self.assertEqual(run('paste',{'start':0,'end':0}).text,'ab')
            self.assertEqual(run('find',{'query':'b','start':0,'match_case':True,'wrap':False,'backwards':False}).start,1)
            self.assertEqual(run('replace-one',{'query':'b','start':1,'end':2,'replacement':'a','match_case':True}).snapshot.text,'aa')
            result = run('replace-all',{'query':'a','replacement':'z','match_case':True})
            self.assertEqual((result.snapshot.text,result.count),('zz',2))
            self.assertFalse(run('save-as',{'path':str(path),'overwrite':False}).dirty)
            self.assertEqual(path.read_text(),'zz')
            self.assertFalse(run('save').dirty)
            self.assertEqual(run('new',{'discard':False}).text,'')
            self.assertEqual(run('open',{'path':str(path),'discard':False}).text,'zz')
            self.assertEqual(seen,set(COMMANDS))

    def test_plan_not_hidden_command_branch(self):
        s=NeutralEditorSurface()
        # Replace the trusted declaration, not the code. The plan chooses
        # the declared empty value instead of the payload.
        s.dispatch('edit','draft')
        edited=deepcopy(COMMANDS['edit'])
        edited['plan']['steps'][-1][-1]='empty'
        with patch.dict(COMMANDS,edit=edited):
            self.assertEqual(s.dispatch('edit','not the replacement').text,'')
        self.assertEqual(s.dispatch('undo').text,'draft')

    def test_corrupt_plan_preflight_before_effect(self):
        s=NeutralEditorSurface(); writes=[]
        s.enable_clipboard(lambda:'x',writes.append); s.dispatch('edit','draft')
        before=s.document.snapshot(),s.history.snapshot()
        for row in (['late','save'],['late','handoff','empty','absent'],['late','delete-required','start','end'],['late','clipboard-write','before','range']):
            spec=deepcopy(COMMANDS['copy']); spec['plan']['steps'].append(row)
            with patch.dict(COMMANDS,copy=spec), self.assertRaises(CommandRejected) as caught:
                s.dispatch('copy',{'start':0,'end':1})
            self.assertEqual(caught.exception.observed_effects,())
            self.assertEqual(writes,[])
            self.assertEqual((s.document.snapshot(),s.history.snapshot()),before)
