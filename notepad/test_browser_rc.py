"""Cross-check the two virtual browser back ends, including pre-stimulus packets."""
import unittest
from logical_engine import LogicalMachine
from reconstructed_browser import BrowserMachine, FACE
from browser_host import asset

class BrowserParity(unittest.TestCase):
    def setUp(self):
        self.ref=LogicalMachine()
        self.alt=BrowserMachine()
        self.seen=set()

    def check(self,action,payload=None,ok=True):
        self.seen.add(action)
        a,b=[m.send(action,payload) for m in (self.ref,self.alt)]
        self.assertEqual(a['outcome'],'PREDICTED_FROM_ANCHORS' if ok else 'REJECTED_BY_GATE',action)
        if not ok:
            if action=='save-as' and not payload['overwrite']:
                self.assertEqual(a['reason'],b['reason'])
            self.assertTrue(a.pop('reason') and b.pop('reason'))
        self.assertEqual(a,b,action)
        self.assertEqual(self.ref.logical_state(),self.alt.logical_state(),action)
        self.assertEqual(self.ref.reasoning_prompt(),self.alt.reasoning_prompt(),action)

    def test_journey(self):
        send=self.check
        send('read')
        send('save',None,False)
        send('edit','A📝 Ab aB')
        send('insert',dict(offset=2,text='!'))
        send('delete',dict(start=2,end=3))
        send('copy',dict(start=1,end=2))
        send('cut',dict(start=1,end=2))
        send('paste',dict(start=1,end=1))
        send('undo')
        send('redo')
        send('select-all')
        q=dict(query='ab',match_case=False)
        send('find',dict(q,start=0,wrap=True,backwards=True))
        send('replace-one',dict(q,start=3,end=5,replacement='!'))
        send('replace-all',dict(q,replacement=r'\1'))
        path='/virtual/t.txt'
        send('save-as',dict(path=path,overwrite=False))
        send('edit','later')
        send('save')
        send('new',dict(discard=False))
        send('save-as',dict(path=path,overwrite=False),False)
        send('open',dict(path=path,discard=False))
        send('unsupported',None,False)
        self.assertEqual(self.seen,set(self.ref.clauses)|{'unsupported'})

    def test_denials(self):
        path='/virtual/t.txt'
        self.check('edit','dirty')
        for stimulus in [('open',dict(path=path,discard=False)),('new',dict(discard=False)),
                         ('insert',dict(offset=True,text='x')),('read',{}),('redo',None),
                         ('delete',dict(start=0,end=6)),('cut',dict(start=1,end=1)),
                         ('find',dict(query='',match_case=False,start=0,wrap=True,backwards=False))]:
            self.check(*stimulus,ok=False)
        for m in (self.ref,self.alt):m.files[path]=bytes([255])
        self.check('open',dict(path=path,discard=True),False)
        self.check('save-as',dict(path=path,overwrite=True))
        for m in (self.ref,self.alt):m.files[path]=b'changed'
        self.check('save',None,False)
        self.check('save-as',dict(path=path,overwrite=True),False)

    def test_rendered_controls(self):
        html=asset('shell.html').decode()
        self.assertEqual(set(FACE['labels']),set(FACE['controls']))
        self.assertNotIn('{{',html)
        for name in FACE['controls']:
            self.assertEqual(html.count(f'id="{name}"'),1)
