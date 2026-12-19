from pathlib import Path
import unittest
from elements.binding import compile_bundle
from elements.document_bindings import apply_EditDocument as apply
from notepad_document import NeutralDocument, DocumentSnapshot


class NativeBindingTests(unittest.TestCase):
    def test_generated_document_binding_is_current(self):
        root = Path(__file__).resolve().parent / 'elements'
        self.assertEqual(compile_bundle([p.read_text() for p in root.glob('*.anchor')]), (root/'document_bindings.py').read_text())

    def test_document_owner_commits_native_value(self):
        document = NeutralDocument('a📝b')
        self.assertEqual(apply('a📝b',1,2,'✅',0),('a✅b',1))
        self.assertEqual(document.replace_range(1,2,'✅'),DocumentSnapshot('a✅b',1,True))
        before = document.snapshot()
        with self.assertRaises(ValueError):
            document.replace_range(2,1,'X')
        self.assertEqual(document.snapshot(),before)
        self.assertEqual(document.replace_range(1,2,'✅'),before)
        self.assertEqual(document.replace_range(1,2,'📝'),DocumentSnapshot('a📝b',2,False))

    def test_all_document_commit_paths_share_revision(self):
        d = NeutralDocument('a')
        self.assertEqual(d.replace_text('b'), DocumentSnapshot('b',1,True))
        self.assertEqual(d.load_clean_text('b'), DocumentSnapshot('b',1,False))
        self.assertEqual(d.load_clean_text('c'), DocumentSnapshot('c',2,False))
        self.assertEqual(d.delete_range(0,1), DocumentSnapshot('',3,True))
        self.assertEqual(d.insert_text(0,'c'), DocumentSnapshot('c',4,False))
        before = d.snapshot()
        with self.assertRaises(TypeError):
            d.load_clean_text(None)
        self.assertEqual(d.snapshot(),before)

    def test_native_freshness_and_baseline(self):
        from elements.document_bindings import apply_ConfirmDocument as confirm
        root = Path(__file__).resolve().parent / 'elements'
        self.assertEqual(compile_bundle([p.read_text() for p in root.glob('*.anchor')]), (root/'document_bindings.py').read_text())
        d = NeutralDocument('saved')
        d.replace_text('draft')
        before = d.snapshot()
        for stale in (0, 2, True, -1):
            with self.assertRaisesRegex(ValueError, 'document changed during save'):
                d.mark_saved(stale)
            self.assertEqual(d.snapshot(),before)
        self.assertEqual(confirm('draft',1,1),'draft')
        self.assertEqual(d.mark_saved(1),DocumentSnapshot('draft',1,False))
        self.assertEqual(d.mark_saved(1),d.snapshot())
        self.assertEqual(d.replace_text('saved'),DocumentSnapshot('saved',2,True))

    def test_generated_write_confirmation(self):
        from elements.document_bindings import apply_ConfirmWrite as confirm
        root = Path(__file__).resolve().parent / 'elements'
        self.assertEqual(compile_bundle([p.read_text() for p in root.glob('*.anchor')]), (root/'document_bindings.py').read_text())
        self.assertEqual(confirm('path','digest','digest',(),()),('path','digest'))
        with self.assertRaises(ValueError): confirm('path','digest','other',(),())
        with self.assertRaises(ValueError): confirm('path','digest','digest',(),('other','digest'))
