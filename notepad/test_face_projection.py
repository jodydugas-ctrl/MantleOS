"""Native Face projection is read-only; the virtual oracle remains independent."""
import json
from pathlib import Path
from threading import Thread
from urllib.request import Request, urlopen
import unittest
from elements.binding import compile_bundle
from elements.document_bindings import apply_ProjectDocument as apply
from logical_shell import LocalHost, Handler
from notepad_document import NeutralDocument, DocumentSnapshot


class FaceTests(unittest.TestCase):
    def test_compiled_projection_and_owner(self):
        root=Path(__file__).resolve().parent/'elements'
        self.assertEqual(compile_bundle([p.read_text() for p in root.glob('*.anchor')]), (root/'document_bindings.py').read_text())
        d=NeutralDocument('a📝')
        self.assertEqual(d.snapshot(),DocumentSnapshot('a📝',0,False))
        self.assertEqual(d.replace_text('b'),DocumentSnapshot('b',1,True))
        self.assertEqual(d.replace_text('a📝'),DocumentSnapshot('a📝',2,False))
        self.assertEqual(d.snapshot(),d.snapshot())
        self.assertEqual(apply('b','a📝',1,0),('b',1,1))

    def test_http_face_projects_without_mutating_oracle(self):
        server=LocalHost(('127.0.0.1',0),Handler)
        thread=Thread(target=server.serve_forever,daemon=True);thread.start()
        base=f'http://127.0.0.1:{server.server_port}'
        def call(path,payload=None):
            data=None if payload is None else json.dumps(payload).encode()
            with urlopen(Request(base+path,data=data,headers={'Content-Type':'application/json'}),timeout=3) as r:
                return json.load(r)
        try:
            for action,payload in [('edit','a📝'),('undo',None),('redo',None),('save-as',{'path':'/virtual/a.txt','overwrite':False}),('new',{'discard':False})]:
                reply=call('/api/command',{'action':action,'payload':payload})
                with server.lock:
                    before=server.machine.logical_state()
                    expected=server.machine.state()
                self.assertEqual(reply['state'],expected)
                self.assertEqual(call('/api/state')['state'],expected)
                with server.lock:self.assertEqual(server.machine.logical_state(),before)
                self.assertIs(type(reply['state']['dirty']),bool)
        finally:
            server.shutdown();server.server_close();thread.join(timeout=3)
