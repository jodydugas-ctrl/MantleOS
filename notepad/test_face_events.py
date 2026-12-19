"""Test native event interpretation without conferring command authority."""
import json
from threading import Thread
from urllib.request import Request, urlopen
from unittest.mock import patch
import unittest
from mantleos37.face_events import RULE, command_for
from logical_shell import LocalHost, Handler
from notepad_surface import TkNotepadWindow

class NativeEventTests(unittest.TestCase):
    def test_native_event_aliases_and_invalid_values(self):
        expected = dict(zip(
            'undo redo cut copy paste selectall z y shift-z c x v a control-insert shift-insert shift-delete virtual-copy virtual-cut virtual-paste unsupported'.split(),
            'undo redo cut copy paste select-all undo redo redo copy cut paste select-all copy paste cut copy cut paste reject'.split()))
        self.assertEqual(set(RULE.inputs['event']),set(expected))
        for event,action in expected.items():self.assertEqual(command_for(event),action)
        for event in (None,True,{},[],1,'save','open','EDIT','__dict__'):
            self.assertEqual(command_for(event),'reject')
        self.assertTrue(set(TkNotepadWindow.ROUTED_EVENTS.values())<=set(expected))

    def test_http_event_guard_and_state(self):
        server=LocalHost(('127.0.0.1',0),Handler)
        thread=Thread(target=server.serve_forever,daemon=True);thread.start()
        base=f'http://127.0.0.1:{server.server_port}'
        def call(path,body):
            with urlopen(Request(base+path,data=json.dumps(body).encode(),headers={'Content-Type':'application/json'}),timeout=3) as r:return json.load(r)
        def event(token,payload=None):return call('/api/event',{'event':token,'payload':payload})
        try:
            call('/api/command',{'action':'edit','payload':'new draft'})
            self.assertEqual(event('z')['state']['text'],'Hello, Anchor!')
            self.assertEqual(event('shift-z')['state']['text'],'new draft')
            before=server.machine.logical_state()
            for token,payload in [('save',None),([],None),('cut',{'start':0,'end':999}),('undo',{'bad':1})]:
                self.assertEqual(event(token,payload)['outcome'],'REJECTED_BY_GATE')
                self.assertEqual(server.machine.logical_state(),before)
            self.assertEqual(event('selectall')['result']['selection'],[0,9])
            self.assertEqual(event('virtual-copy',{'start':0,'end':3})['outcome'],'PREDICTED_FROM_ANCHORS')
            self.assertEqual(event('x',{'start':0,'end':3})['state']['text'],' draft')
            self.assertEqual(event('v',{'start':0,'end':0})['state']['text'],'new draft')
        finally:server.shutdown();server.server_close();thread.join(timeout=3)

    def test_tk_menu_and_virtual_event_use_same_relation(self):
        import tkinter as tk
        root=tk.Tk()
        try:
            window=TkNotepadWindow(root=root)
            root.update()
            window.surface.text_changed('abc');window.surface.display(window._paint)
            with patch('notepad_surface.command_for',wraps=command_for) as route:
                window.edit_menu.invoke('Undo');root.update()
                self.assertEqual(window.surface.document.snapshot().text,'')
                route.assert_called_with('undo')
                window.edit_menu.invoke('Redo');root.update()
                self.assertEqual(window.surface.document.snapshot().text,'abc')
                route.assert_called_with('redo')
                window.edit_menu.invoke('Select All');root.update()
                window.text.event_generate('<<Copy>>');root.update()
                route.assert_called_with('virtual-copy')
                self.assertEqual(root.clipboard_get(),'abc')
                self.assertEqual(window.surface.document.snapshot().text,'abc')
                before=window.surface.document.snapshot();window._face_action('__dict__')
                self.assertEqual(window.surface.document.snapshot(),before)
        finally:root.destroy()
