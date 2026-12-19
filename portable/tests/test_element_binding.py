"""Independent checks of the experimental Anchor 2.1 pure binding compiler."""
from itertools import product
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from elements.binding import compile_binding
from genesis.anchor import parse

ROOT = Path(__file__).resolve().parents[1]
TEXT = (ROOT / 'examples/ReplaceRange.anchor').read_text()
QUEUE = (ROOT / 'examples/ReviseQueue.anchor').read_text()


def load(source):
    namespace = {}
    exec(compile(compile_binding(source), '<generated binding>', 'exec'), namespace)
    return namespace['apply']


def oracle(s, i, j, r):
    # Enumerate surviving positions rather than reuse the implementation's slices.
    out = [v for k, v in enumerate(s) if k < i]
    out.extend(r)
    out.extend(v for k, v in enumerate(s) if k >= j)
    return ''.join(out) if type(s) is str else tuple(out)


class BindingTests(unittest.TestCase):
    def test_text_exhaustive(self):
        apply = load(TEXT)
        cases = 0
        for n in range(5):
            for s in map(''.join, product('ab', repeat=n)):
                for i in range(n+1):
                    for j in range(i,n+1):
                        for m in range(3):
                            for r in map(''.join, product('ab', repeat=m)):
                                self.assertEqual(apply(s,i,j,r), oracle(s,i,j,r))
                                cases += 1
        self.assertEqual(cases,2457)
        self.assertEqual(apply('A📝e\u0301B',1,2,'✅'), 'A✅e\u0301B')

    def test_queue_composition(self):
        apply = load(QUEUE)
        q = ('collect','review','publish')
        self.assertEqual(apply(q,1,2,('test','review'),0,1,()), ('test','review','publish'))
        self.assertEqual(q, ('collect','review','publish'))
        # Exhaust all range pairs on small queues; the second range is relative to the intermediate result.
        cases = 0
        for n in range(4):
            for q in product('ab',repeat=n):
                for i in range(n+1):
                    for j in range(i,n+1):
                        mid = oracle(q,i,j,('x',))
                        for k in range(len(mid)+1):
                            for l in range(k,len(mid)+1):
                                self.assertEqual(apply(q,i,j,('x',),k,l,()), oracle(mid,k,l,()))
                                cases += 1
        self.assertGreater(cases, 500)

    def test_compile_rejects_undeclared_or_wrong_type(self):
        for s in [TEXT.replace('splice/1','exec'), TEXT.replace('start Index','start Text'),
                  TEXT.replace('replacement Text','replacement Tokens'), TEXT.replace('document start','missing start'),
                  TEXT.replace('input start Index','input document Index'), TEXT.replace('let updated','let document'),
                  TEXT.replace('output updated','output document'), TEXT.replace('output updated','output missing'),
                  TEXT.replace('input document Text','input x Text\ninput document Text'),
                  TEXT.replace('output updated','let unused splice/1 updated start end replacement\noutput updated'),
                  TEXT.replace('let updated','let updated;evil'), TEXT.replace('ReplaceRange','A;evil'),
                  TEXT.replace('document start','updated start'), TEXT+'output updated\n', '', 'anchor x 2.0',
                  TEXT.replace('output updated','input other Text\noutput updated'), TEXT+'#' * 8193]:
            with self.subTest(s=s[:200]), self.assertRaises(ValueError):
                compile_binding(s)

    def test_port_type_and_range_rejections(self):
        apply = load(TEXT)
        for args in [(('a',),0,1,('b',)), ('a',True,1,'b'), ('a',0.0,1,'b'), ('a',0,1,('b',))]:
            with self.subTest(args=args), self.assertRaises(TypeError):
                apply(*args)
        for i,j in [(-1,0),(1,0),(0,2)]:
            with self.subTest(i=i,j=j), self.assertRaises(ValueError):
                apply('a',i,j,'')
        with self.assertRaises(TypeError):
            load(QUEUE)(('a',),0,1,(2,),0,0,())
        with self.assertRaises(ValueError):
            load(QUEUE)(('a',),0,1,(),0,1,())

    def test_finite_profile_is_not_extended(self):
        with self.assertRaises(ValueError):
            parse(TEXT)
        with self.assertRaises(ValueError):
            compile_binding((ROOT/'anchors/echo.anchor').read_text())

    def test_real_cli_standalone_and_refusal(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)/'compiled.py'
            cmd = [sys.executable, str(ROOT/'runtime/TheCompiler.py'), 'compile-element', '--anchor',
                   str(ROOT/'examples/ReplaceRange.anchor'), '--out-code', str(out)]
            subprocess.run(cmd, cwd=folder, check=True, capture_output=True)
            self.assertEqual(out.read_text(), compile_binding(TEXT))
            subprocess.run([sys.executable,'-c',"from compiled import apply; assert apply('abc',1,2,'X')=='aXc'"],
                           cwd=folder, check=True, capture_output=True)
            self.assertNotEqual(subprocess.run(cmd, cwd=folder, capture_output=True).returncode, 0)
            self.assertEqual(out.read_text(), compile_binding(TEXT))
            bad = Path(folder)/'bad.anchor'
            bad.write_text(TEXT.replace('splice/1','unknown'))
            cmd[4],cmd[6] = str(bad), str(Path(folder)/'bad.py')
            self.assertNotEqual(subprocess.run(cmd, cwd=folder, capture_output=True).returncode, 0)
            self.assertFalse((Path(folder)/'bad.py').exists())


class RevisionTests(unittest.TestCase):
    def test_text_state_transition(self):
        apply = load((ROOT/'examples/EditDocument.anchor').read_text())
        count = 0
        for n in range(5):
            for s in map(''.join, product('ab', repeat=n)):
                for i in range(n+1):
                    for j in range(i,n+1):
                        for m in range(3):
                            for r in map(''.join, product('ab', repeat=m)):
                                expected = oracle(s,i,j,r)
                                for rev in (0, 7, 10**30):
                                    self.assertEqual(apply(s,i,j,r,rev), (expected, rev if expected == s else rev+1))
                                    count += 1
        self.assertEqual(count,7371)
        self.assertEqual(apply('A📝e\u0301B',1,2,'✅',5),('A✅e\u0301B',6))

    def test_queue_state_transition(self):
        apply = load((ROOT/'examples/EditQueue.anchor').read_text())
        count = 0
        for n in range(4):
            for s in product('ab',repeat=n):
                for i in range(n+1):
                    for j in range(i,n+1):
                        for m in range(3):
                            for r in product('ab',repeat=m):
                                expected = oracle(s,i,j,r)
                                self.assertEqual(apply(s,i,j,r,11),(expected,11 if expected == s else 12))
                                count += 1
        self.assertEqual(count,777)
        # Two successive edits: revision counts changes, not commands.
        q, rev = apply(('review','publish'),0,1,('test',),0)
        self.assertEqual(apply(q,0,1,('test',),rev),(q,1))
        self.assertEqual(apply(q,0,1,('review',),rev),(('review','publish'),2))

    def test_revision_domain_and_refusal(self):
        from elements.sequence import revision
        for args in [('a','b',True),('a','b',1.0),('a',('b',),0),((1,),('b',),0),(1,2,0)]:
            with self.assertRaises(TypeError): revision(*args)
        with self.assertRaises(ValueError): revision('a','a',-1)
        apply = load((ROOT/'examples/EditDocument.anchor').read_text())
        for args, error in [(('a',0,1,'b',-1),ValueError),(('a',0,1,'b',True),TypeError),
                            (('a',1,0,'b',0),ValueError),(('a',0,1,('b',),0),TypeError)]:
            with self.assertRaises(error): apply(*args)

    def test_multi_output_static_and_order(self):
        src = (ROOT/'examples/EditDocument.anchor').read_text()
        for bad in ('output after after','output after missing','output after before before','output',
                    'output next next'):
            with self.assertRaises(ValueError): compile_binding(src.replace('output after next',bad))
        self.assertEqual(load(src.replace('output after next','output next after'))('a',0,1,'b',0),(1,'b'))
        # Both outputs are computed; their dependency closure is complete.
        self.assertEqual(load(src.replace('output after next','output next'))('a',0,1,'b',0),1)
        for bad in ('revision/1 before revision after','revision/1 before after','revision/1 before after after',
                    'revision/1 before after revision revision','arbitrary before after revision'):
            with self.assertRaises(ValueError): compile_binding(src.replace('revision/1 before after revision',bad))

    def test_standalone_transition_cli(self):
        src = ROOT/'examples/EditDocument.anchor'
        with tempfile.TemporaryDirectory() as folder:
            out=Path(folder)/'compiled.py'
            subprocess.run([sys.executable,'-I',str(ROOT/'runtime/TheCompiler.py'),'compile-element',
                            '--anchor',str(src),'--out-code',str(out)],check=True,capture_output=True,cwd=folder)
            self.assertEqual(out.read_text(),compile_binding(src.read_text()))
            subprocess.run([sys.executable,'-c',"from compiled import apply; assert apply('abc',1,2,'X',4)==('aXc',5)"],
                           check=True,capture_output=True,cwd=folder)


class FreshnessTests(unittest.TestCase):
    def test_freshness_domain_and_value_preservation(self):
        from elements.sequence import match
        confirm = load((ROOT/'examples/ConfirmDocument.anchor').read_text())
        for value in ('', 'a📝e\u0301', 'before', 'after'):
            for expected, observed in product((0, 1, 7, 10**30), repeat=2):
                if expected == observed:
                    self.assertEqual(confirm(value, expected, observed), value)
                else:
                    with self.assertRaises(ValueError): confirm(value, expected, observed)
        for args in [('a',True,1),('a',1,False),('a',1.0,1),('a',1,'1'),((1,),0,0),(None,0,0)]:
            with self.assertRaises(TypeError): match(*args)
        for expected, observed in [(-1,-1),(-1,0),(0,-1)]:
            with self.assertRaises(ValueError): match('a',expected,observed)
        self.assertEqual(match(('review','publish'),2,2),('review','publish'))
        with self.assertRaises(TypeError): confirm(('review',),2,2)

    def test_queue_guarded_composition(self):
        apply = load((ROOT/'examples/CommitQueue.anchor').read_text())
        accepted = refused = 0
        for n in range(4):
            for s in product('ab',repeat=n):
                for i in range(n+1):
                    for j in range(i,n+1):
                        for m in range(3):
                            for r in product('ab',repeat=m):
                                expected = oracle(s,i,j,r)
                                for captured, observed in product((0, 7, 10**30), repeat=2):
                                    if captured == observed:
                                        self.assertEqual(apply(s,captured,observed,i,j,r),
                                                         (expected,observed+int(expected!=s)))
                                        accepted += 1
                                    else:
                                        with self.assertRaises(ValueError): apply(s,captured,observed,i,j,r)
                                        refused += 1
        self.assertEqual((accepted,refused),(2331,4662))
        # A queue that returns to its original value still has a newer revision.
        q, r = apply(('a',),0,0,0,1,('b',))
        q, r = apply(q,r,r,0,1,('a',))
        with self.assertRaises(ValueError): apply(q,0,r,0,1,('c',))
        self.assertEqual((q,r),(('a',),2))

    def test_freshness_static_and_standalone(self):
        source = (ROOT/'examples/ConfirmDocument.anchor').read_text()
        for bad in ('match/1 saved observed','match/1 expected expected observed',
                    'match/1 saved expected saved','match/1 saved expected missing',
                    'match/1 saved expected observed observed'):
            with self.assertRaises(ValueError): compile_binding(source.replace('match/1 saved expected observed',bad))
        with self.assertRaises(ValueError): compile_binding(source.replace('input expected Index','input expected Tokens'))
        with self.assertRaises(ValueError): parse(source)
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder)/'confirm.py'
            subprocess.run([sys.executable,'-I',str(ROOT/'runtime/TheCompiler.py'),'compile-element',
                            '--anchor',str(ROOT/'examples/ConfirmDocument.anchor'),'--out-code',str(target)],
                           cwd=folder, check=True,capture_output=True)
            self.assertEqual(target.read_text(),compile_binding(source))
            subprocess.run([sys.executable,'-c',"from confirm import apply; assert apply('abc',4,4)=='abc'"],
                           cwd=folder,check=True,capture_output=True)
            self.assertNotEqual(subprocess.run([sys.executable,'-c',"from confirm import apply; apply('abc',4,5)"],
                                               cwd=folder,capture_output=True).returncode,0)


if __name__ == '__main__':
    unittest.main()


class ObservationTests(unittest.TestCase):
    def test_text_and_queue_observations(self):
        source = (ROOT/'examples/ConfirmWrite.anchor').read_text()
        cases = 0
        for kind in ('Text', 'Tokens'):
            confirm = load(source.replace('Text', kind))
            values = [v for n in range(5) for v in product(('a','📝'),repeat=n)]
            if kind == 'Text':
                values = list(map(''.join,values))
            for i, expected in enumerate(values):
                for j, observed in enumerate(values):
                    if i == j:
                        self.assertEqual(confirm(expected,expected,observed,(),()),(expected,expected))
                    else:
                        with self.assertRaises(ValueError): confirm(expected,expected,observed,(),())
                    cases += 1
        self.assertEqual(cases,1922)

    def test_match_rejects_untyped_unknown_or_invalid_values(self):
        from elements.sequence import match
        for args in [('a',None,None),('a',False,False),('a','1',1),('a',(),''),('a',(1,),(1,)),((1,),'x','x')]:
            with self.assertRaises(TypeError): match(*args)
        self.assertEqual(match('proposal',('ready',),('ready',)),'proposal')
        with self.assertRaises(ValueError): match('proposal',-1,-1)
        source = (ROOT/'examples/ConfirmWrite.anchor').read_text()
        with self.assertRaises(ValueError): compile_binding(source.replace('match/1','fresh/1'))
        with self.assertRaises(ValueError): compile_binding(source.replace('observed Text','observed Index'))
        with self.assertRaises(TypeError): load(source)('path','saved',None,(),())

    def test_joint_commit_plan(self):
        apply = load((ROOT/'examples/ConfirmWrite.anchor').read_text())
        sessions = (('', ''), ('A', 'one'), ('A', 'two'), ('B', 'one'))
        digests = ('one', 'two', 'three', '📝')
        accepted = rejected = 0
        for path, e, o, a, b in product(('A','B'), digests, digests, sessions, sessions):
            if e == o and a == b:
                self.assertEqual(apply(path,e,o,a,b),(path,e))
                accepted += 1
            else:
                with self.assertRaises(ValueError): apply(path,e,o,a,b)
                rejected += 1
        self.assertEqual((accepted,rejected),(32,480))
        # The same pure binding coordinates a publication destination and version
        # of a queue, without knowledge of a filesystem or application.
        self.assertEqual(apply('release','batch2','batch2',('pending','batch1'),
                               ('pending','batch1')),('release','batch2'))
        with self.assertRaises(ValueError):
            apply('release','batch2','batch2',('pending','batch1'),('review','batch1'))
        for bad in (None, ('A',1), ['A','one']):
            with self.assertRaises(TypeError): apply('A','one','one',sessions[1],bad)


class FaceProjectionTests(unittest.TestCase):
    def test_projection_uses_existing_relationship(self):
        for example, values in [('ProjectDocument', ('', 'a', '📝', 'e\u0301')),
                                ('ProjectQueue', ((), ('a',), ('📝',), ('a','b')))]:
            apply = load((ROOT/'examples'/f'{example}.anchor').read_text())
            for text, baseline, rev in product(values, values, (0,1,10**30)):
                self.assertEqual(apply(text,baseline,rev,0),(text,rev,int(text!=baseline)))
            with self.assertRaises(ValueError): apply(values[0],values[0],-1,0)
            with self.assertRaises(TypeError): apply(values[0],values[0],True,0)

    def test_identity_and_ordered_projection_domains(self):
        source = 'anchor View 2.1\ninput text Text\ninput revision Index\ninput items Tokens\noutput items text revision\n'
        apply = load(source)
        self.assertEqual(apply('📝',3,('a','b')),(('a','b'),'📝',3))
        for args, error in [(('x',-1,()),ValueError),(('x',True,()),TypeError),
                            (('x',0,(1,)),TypeError),(('x',0,[]),TypeError)]:
            with self.assertRaises(error): apply(*args)
        for bad in ('output text','output items text revision revision','output items missing revision'):
            with self.assertRaises(ValueError): compile_binding(source.replace('output items text revision',bad))
        with self.assertRaises(ValueError): parse(source)
        self.assertEqual(load('anchor Identity 2.1\ninput value Text\noutput value\n')('x'),'x')

    def test_projection_cli(self):
        with tempfile.TemporaryDirectory() as folder:
            out=Path(folder)/'view.py'
            src=ROOT/'examples/ProjectDocument.anchor'
            subprocess.run([sys.executable,'-I',str(ROOT/'runtime/TheCompiler.py'),'compile-element',
                            '--anchor',str(src),'--out-code',str(out)],cwd=folder,check=True,capture_output=True)
            self.assertEqual(out.read_text(),compile_binding(src.read_text()))
            subprocess.run([sys.executable,'-c',"from view import apply; assert apply('a','b',4,0)==('a',4,1)"],
                           cwd=folder,check=True,capture_output=True)


class CommandPayloadTests(unittest.TestCase):
    def test_native_payload_transitions(self):
        replace, insert, delete = [load((ROOT/'examples'/f'{name}Document.anchor').read_text())
                                   for name in ('Replace', 'Insert', 'Delete')]
        cases = 0
        for n in range(4):
            for s in map(''.join, product('a📝', repeat=n)):
                for rev in (0, 4, 10**30):
                    for r in ('', 'a', '📝', 'e\u0301'):
                        self.assertEqual(replace(s,r,rev),(r,rev+int(r!=s)))
                        cases += 1
                        for i in range(n+1):
                            t = oracle(s,i,i,r)
                            self.assertEqual(insert(s,i,r,rev),(t,rev+int(t!=s)))
                            cases += 1
                    for i in range(n+1):
                        for j in range(i,n+1):
                            t = oracle(s,i,j,'')
                            self.assertEqual(delete(s,i,j,rev),(t,rev+int(t!=s)))
                            cases += 1
        self.assertEqual(cases, 1101)
        # No user replacement port exists on Delete.
        with self.assertRaises(TypeError): delete('abc',0,1,'x',0)
        for args, error in [(('a',True,'x',0),TypeError),(('a',2,'x',0),ValueError),
                            (('a',-1,'x',0),ValueError),(('a',0,1,0),TypeError)]:
            with self.assertRaises(error): insert(*args)
        with self.assertRaises(ValueError): delete('abc',2,1,0)

    def test_typed_zero_and_independent_queue(self):
        src = (ROOT/'examples/DeleteDocument.anchor').read_text()
        queue = load(src.replace('Text','Tokens'))
        count = 0
        for n in range(5):
            for s in product(('review','publish'),repeat=n):
                for i in range(n+1):
                    for j in range(i,n+1):
                        t = oracle(s,i,j,())
                        self.assertEqual(queue(s,i,j,2),(t,2+int(t!=s)))
                        count += 1
        self.assertEqual(count,351)
        for kind, value in [('Text',''),('Tokens',()),('Index',0)]:
            self.assertEqual(load(f'anchor Zero 2.1\nzero z {kind}\noutput z\n')(),value)
        for bad in ('zero empty Unknown','zero empty Text extra','zero start Text',
                    'zero empty Text\nzero unused Text','zero empty Text\ninput extra Text'):
            with self.assertRaises(ValueError): compile_binding(src.replace('zero empty Text',bad))
        with self.assertRaises(TypeError): queue(('a',1),0,1,2)

    def test_payload_standalone_compilation(self):
        with tempfile.TemporaryDirectory() as folder:
            for name in ('ReplaceDocument','InsertDocument','DeleteDocument'):
                src = ROOT/'examples'/f'{name}.anchor'
                out = Path(folder)/f'{name}.py'
                subprocess.run([sys.executable,'-I',str(ROOT/'runtime/TheCompiler.py'),
                                'compile-element','--anchor',str(src),'--out-code',str(out)],
                               check=True,capture_output=True,cwd=folder)
                self.assertEqual(out.read_text(),compile_binding(src.read_text()))
            subprocess.run([sys.executable,'-c',"from DeleteDocument import apply; assert apply('a📝b',1,2,4)==('ab',5)"],
                           check=True,capture_output=True,cwd=folder)


class BundleTests(unittest.TestCase):
    def test_standalone_bundle_equivalence_and_economy(self):
        from elements.binding import compile_bundle
        import ast
        names = ('ConfirmDocument','ConfirmWrite','DeleteDocument','EditDocument',
                 'InsertDocument','ProjectDocument','ReplaceDocument')
        sources = [(ROOT/'examples'/f'{name}.anchor').read_text() for name in names]
        code = compile_bundle(sources)
        self.assertEqual(code, compile_bundle(sources[::-1]))
        self.assertLess(len(code),sum(len(compile_binding(s)) for s in sources))
        tree = ast.parse(code)
        self.assertEqual({n.name for n in tree.body}, {'splice','revision','match'} | {'apply_'+n for n in names})
        self.assertEqual(len(tree.body),10)
        ns = {}; exec(compile(tree,'<bundle>','exec'),ns)
        checks = 0
        for n in range(4):
            for s in map(''.join, product('a📝', repeat=n)):
                for r in ('','b','📝'):
                    for rev in (0,9):
                        self.assertEqual(ns['apply_ReplaceDocument'](s,r,rev),(r,rev+(s!=r)))
                        self.assertEqual(ns['apply_ProjectDocument'](s,r,rev,0),(s,rev,int(s!=r)))
                        checks += 2
                        for i in range(n+1):
                            t=oracle(s,i,i,r)
                            self.assertEqual(ns['apply_InsertDocument'](s,i,r,rev),(t,rev+(s!=t)))
                            checks += 1
                            for j in range(i,n+1):
                                t=oracle(s,i,j,r); d=oracle(s,i,j,'')
                                self.assertEqual(ns['apply_EditDocument'](s,i,j,r,rev),(t,rev+(s!=t)))
                                self.assertEqual(ns['apply_DeleteDocument'](s,i,j,rev),(d,rev+(s!=d)))
                                checks += 2
        self.assertEqual(checks,1806)
        self.assertEqual(ns['apply_ConfirmDocument']('x',1,1),'x')
        self.assertEqual(ns['apply_ConfirmWrite']('p','d','d',(),()),('p','d'))
        for fn,args,error in [('ConfirmDocument',('x',1,2),ValueError),
                              ('ConfirmWrite',('p','d','e',(),()),ValueError),
                              ('DeleteDocument',('a',0,1,'x',0),TypeError),
                              ('InsertDocument',('a',True,'x',0),TypeError),
                              ('EditDocument',('a',2,1,'x',0),ValueError),
                              ('ProjectDocument',('a','b',-1,0),ValueError)]:
            with self.assertRaises(error): ns['apply_'+fn](*args)

    def test_bundle_refuses_duplicate_invalid_and_excess_sources(self):
        from elements.binding import compile_bundle
        for sources in ([],[TEXT,TEXT], [TEXT,'anchor bad 2.0'],[TEXT]*65,
                        [TEXT,TEXT.replace('ReplaceRange','ReplaceRange;bad')]):
            with self.assertRaises(ValueError): compile_bundle(sources)
        # Mixed sequence types share one Element body, not one type policy.
        code=compile_bundle([TEXT,QUEUE]); ns={};exec(code,ns)
        self.assertEqual(ns['apply_ReplaceRange']('ab',0,1,'x'),'xb')
        self.assertEqual(ns['apply_ReviseQueue'](('a','b'),0,1,('x',),1,2,()),('x',))
        with self.assertRaises(TypeError): ns['apply_ReplaceRange'](('a',),0,1,('b',))

    def test_bundle_cli_is_standalone_and_refuses_overwrite(self):
        from elements.binding import compile_bundle
        paths=[ROOT/'examples'/f'{name}.anchor' for name in ('InsertDocument','DeleteDocument')]
        with tempfile.TemporaryDirectory() as folder:
            out=Path(folder)/'bundle.py'
            cmd=[sys.executable,'-I',str(ROOT/'runtime/TheCompiler.py'),'compile-element',
                 '--anchor',*map(str,paths),'--out-code',str(out)]
            subprocess.run(cmd,check=True,capture_output=True,cwd=folder)
            self.assertEqual(out.read_text(),compile_bundle([p.read_text() for p in paths]))
            subprocess.run([sys.executable,'-I','-c',
                            "import runpy; m=runpy.run_path('bundle.py'); assert m['apply_DeleteDocument']('ab',0,1,0)==('b',1); assert m['apply_InsertDocument']('ab',0,'x',0)==('xab',1)"],
                           check=True,capture_output=True,cwd=folder)
            before=out.read_bytes()
            self.assertNotEqual(subprocess.run(cmd,capture_output=True,cwd=folder).returncode,0)
            self.assertEqual(out.read_bytes(),before)


class HandoffTests(unittest.TestCase):
    def test_joint_observation_handoff_text_and_queue(self):
        source = (ROOT/'examples/ConfirmHandoff.anchor').read_text()
        checks = 0
        for kind, values in [('Text', ('', 'draft 📝')), ('Tokens', ((), ('review','publish')))]:
            apply = load(source.replace('input proposed Text', f'input proposed {kind}'))
            for proposed, expected, observed, captured, current in product(
                    values, (0,1,9), (0,1,9), ((), ('a',), ('a','b')), ((), ('a',), ('a','b'))):
                if expected == observed and captured == current:
                    self.assertEqual(apply(proposed,expected,observed,captured,current), proposed)
                else:
                    with self.assertRaises(ValueError):
                        apply(proposed,expected,observed,captured,current)
                checks += 1
            for args, error in [((values[0],True,1,(),()),TypeError),
                                ((values[0],-1,-1,(),()),ValueError),
                                ((values[0],0,0,(1,),(1,)),TypeError)]:
                with self.assertRaises(error): apply(*args)
        self.assertEqual(checks,324)


class SelectionTests(unittest.TestCase):
    def test_selection_and_extent_exhaustive(self):
        checks = 0
        for kind in ('Text', 'Tokens'):
            select = load((ROOT/'examples/SelectRange.anchor').read_text().replace('text Text',f'text {kind}'))
            all_range = load((ROOT/'examples/SelectAll.anchor').read_text().replace('text Text',f'text {kind}'))
            for n in range(6):
                for tokens in product(('a','📝'), repeat=n):
                    value = ''.join(tokens) if kind == 'Text' else tokens
                    self.assertEqual(all_range(value), (0, n))
                    for i in range(n+1):
                        for j in range(i,n+1):
                            chosen = [x for k,x in enumerate(value) if i <= k < j]
                            self.assertEqual(select(value,i,j), ''.join(chosen) if kind == 'Text' else tuple(chosen))
                            checks += 1
        self.assertEqual(checks, 2046)

    def test_selection_refuses_invalid_ports_and_ranges(self):
        src=(ROOT/'examples/SelectRange.anchor').read_text()
        select=load(src)
        for args,error in [(('abc',True,2),TypeError),(('abc',-1,1),ValueError),
                           (('abc',2,1),ValueError),(('abc',0,4),ValueError),
                           ((1,),TypeError)]:
            with self.assertRaises(error): select(*args)
        with self.assertRaises(TypeError): load(src.replace('text Text','text Tokens'))(('a',1),0,1)
        with self.assertRaises(TypeError): load((ROOT/'examples/SelectAll.anchor').read_text().replace('text Text','text Tokens'))((1,))
        for bad in (src.replace('start Index','start Text'),src.replace('span/1','extent/1')):
            with self.assertRaises(ValueError):compile_binding(bad)


class LiteralTests(unittest.TestCase):
    FIND = (ROOT/'examples/FindLiteral.anchor').read_text()
    REPLACE = (ROOT/'examples/ReplaceLiteral.anchor').read_text()

    @staticmethod
    def matches(s, q, case):
        # Independent position-by-position oracle, no finditer/subn.
        import re
        hits, i = [], 0
        while i + len(q) <= len(s):
            if re.fullmatch(re.escape(q), s[i:i+len(q)], 0 if case else re.IGNORECASE):
                hits.append((i, i+len(q)))
                i += len(q)
            else:
                i += 1
        return hits

    def test_find_exhaustive(self):
        find = load(self.FIND)
        cases = 0
        for n in range(5):
            for s in map(''.join, product('aB', repeat=n)):
                for q in ('a','b','aa','ab','ba','bb'):
                    for case, wrap, backwards in product((0,1), repeat=3):
                        hits = self.matches(s,q,case)
                        for start in range(n+1):
                            eligible = [r for r in hits if r[1] <= start] if backwards else [r for r in hits if r[0] >= start]
                            candidates = eligible or (hits if wrap else [])
                            expected = candidates[-1 if backwards else 0] if candidates else (0,0)
                            self.assertEqual(find(s,q,start,case,wrap,backwards), expected)
                            cases += 1
        self.assertEqual(cases,6192)

    def test_replace_exhaustive(self):
        replace = load(self.REPLACE)
        cases = 0
        for n in range(5):
            for s in map(''.join, product('aB', repeat=n)):
                for q,r,case in product(('a','b','aa','ab','ba','bb'), ('','a','\\1','📝'), (0,1)):
                    hits = self.matches(s,q,case)
                    starts = {i for i,j in hits}
                    removed = {k for i,j in hits for k in range(i,j)}
                    expected = ''.join(r if k in starts else '' if k in removed else c for k,c in enumerate(s))
                    self.assertEqual(replace(s,q,r,case), (expected,len(hits)))
                    cases += 1
        self.assertEqual(cases,1488)

    def test_unicode_literal_and_no_overlap(self):
        find, replace = load(self.FIND), load(self.REPLACE)
        self.assertEqual(find('aaa','aa',1,1,0,0),(0,0))
        self.assertEqual(find('aaa','aa',1,1,1,0),(0,2))
        self.assertEqual(find('📝e\u0301Kſİıß','k',0,0,0,0),(3,4))
        self.assertEqual(find('📝e\u0301Kſİıß','ss',0,0,0,0),(0,0))
        self.assertEqual(find('e\u0301','é',0,0,0,0),(0,0))
        self.assertEqual(replace('KKk','k','k',0),('kkk',3))
        self.assertEqual(replace('ſSİıi','s','x',0),('xxİıi',2))
        self.assertEqual(replace('İıiI','i','x',0),('xxxx',4))
        self.assertEqual(replace('a.b a+b','a.b',r'\1',1),(r'\1 a+b',1))
        self.assertEqual(replace('aaa','aa','b',1),('ba',1))
        self.assertEqual(replace('aa','a','a',1),('aa',2))
        # Separate application: locate and redact a literal log marker.
        log='level=INFO token=[private]\nlevel=INFO token=[private]'
        self.assertEqual(find(log,'[private]',0,1,0,0),(17,26))
        self.assertEqual(replace(log,'[private]','[redacted]',1),(log.replace('[private]','[redacted]'),2))

    def test_refusal_and_result_arity(self):
        find, replace = load(self.FIND), load(self.REPLACE)
        for args, error in [(('a','',0,1,1,0),ValueError),(('a','a',2,1,0,0),ValueError),
                            (('a','a',-1,1,0,0),ValueError),(('a','a',0,2,0,0),ValueError),
                            (('a','a',0,True,0,0),TypeError),(('a',(),0,1,0,0),TypeError)]:
            with self.assertRaises(error): find(*args)
        for args, error in [(('a','','',1),ValueError),(('a','a','x',-1),ValueError),
                            (('a','a',(),1),TypeError),(('a','a','x',True),TypeError)]:
            with self.assertRaises(error): replace(*args)
        for name in ('first','first,first','first,last,extra','first,,last','first,start','first,1bad'):
            with self.assertRaises(ValueError): compile_binding(self.FIND.replace('first,last',name))
        with self.assertRaises(ValueError): compile_binding(self.FIND.replace('input case Index','input case Text'))
        with self.assertRaises(ValueError): compile_binding(TEXT.replace('let updated','let updated,extra'))

    def test_multi_result_composition(self):
        src = self.REPLACE.replace('let updated,count','input revision Index\nlet updated,count').replace('output updated count','let next revision/1 text updated revision\noutput updated count next')
        apply = load(src)
        self.assertEqual(apply('aaa','a','b',1,4),('bbb',3,5))
        self.assertEqual(apply('aaa','a','a',1,4),('aaa',3,4))
        from elements.binding import compile_bundle
        ns = {}
        exec(compile_bundle([self.FIND,self.REPLACE,src.replace('ReplaceLiteral','ReviseLiteral')]), ns)
        self.assertEqual(ns['apply_ReviseLiteral']('aaa','a','b',1,4),('bbb',3,5))


class JournalTests(unittest.TestCase):
    def test_bounded_journeys(self):
        from elements.binding import compile_bundle
        ns = {}
        exec(compile_bundle([(ROOT/'examples'/f'{name}History.anchor').read_text() for name in ('Record','Undo','Redo','Reset')]), ns)
        record, undo, redo, reset = (ns[f'apply_{name}History'] for name in ('Record','Undo','Redo','Reset'))
        steps = 0
        for limit in (1,2,3):
            for journey in product(('a','📝','undo','redo','reset'), repeat=4):
                text, rev, u, r = '', 0, (), ()
                # Independent mutable-list reference journal.
                ref, rr, ru, rd = '', 0, [], []
                for action in journey:
                    if action == 'reset':
                        u,r,rev = reset(rev)
                        ru.clear(); rd.clear()
                    elif action in ('undo','redo'):
                        src,dst = (u,r) if action=='undo' else (r,u)
                        rs,rt = (ru,rd) if action=='undo' else (rd,ru)
                        fn = undo if action=='undo' else redo
                        if not rs:
                            with self.assertRaises(ValueError): fn(src,dst,limit,text,rev,rev)
                        else:
                            a,b = rs.pop(); rt.append((a,b)); ref = a if action=='undo' else b; rr += 1
                            src,dst,text,rev = fn(src,dst,limit,text,rev,rev)
                            u,r = (src,dst) if action=='undo' else (dst,src)
                    else:
                        if action != ref:
                            ru.append((ref,action)); rd.clear(); rr += 1
                            if len(ru)>limit: del ru[0]
                            ref = action
                        u,r,rev = record(text,action,u,r,limit,rev,rev,rev+int(text!=action))
                        text = action
                    self.assertEqual((text,rev,u,r),(ref,rr,tuple(ru),tuple(rd)))
                    steps += 1
        self.assertEqual(steps,7500)

    def test_journal_refusals_and_types(self):
        record,undo,redo,reset = (load((ROOT/'examples'/f'{name}History.anchor').read_text()) for name in ('Record','Undo','Redo','Reset'))
        pair = (('a','b'),)
        for args in [('a','b',(),(),1,0,0,0),('a','b',(),(),1,1,0,1),('a','a',(),pair,1,0,0,1),('a','b',pair,pair,1,0,0,1),('a','b',(),(),0,0,0,1)]:
            with self.assertRaises(ValueError): record(*args)
        for fn,text in [(undo,'b'),(redo,'a')]:
            for args in [(pair,(),1,text,1,2),(pair,(),1,'wrong',1,1),((),(),1,text,1,1),(pair,pair,1,text,1,1)]:
                with self.assertRaises(ValueError): fn(*args)
            for malformed in ((('a',1),),(('a',),),('ab',),(['a','b'],)):
                with self.assertRaises(TypeError): fn(malformed,(),1,text,1,1)
        with self.assertRaises(ValueError): reset(-1)
        with self.assertRaises(TypeError): reset(True)
        direct=load('anchor PairProjection 2.1\ninput history Pairs\noutput history\n')
        self.assertEqual(direct(pair),pair)
        with self.assertRaises(TypeError): direct(('ab',))
        for src in ('anchor Bad 2.1\ninput a Pairs\nlet b extent/1 a\noutput b\n', 'anchor Bad 2.1\ninput a Text\ninput b Pairs\nlet c match/1 a b b\noutput c\n'):
            with self.assertRaises(ValueError): compile_binding(src)

    def test_non_editor_reversible_journal(self):
        # Reversible workflow status changes, independent of any editor owner.
        record, undo, redo = (load((ROOT/'examples'/f'{name}History.anchor').read_text()) for name in ('Record','Undo','Redo'))
        u,r,rev=record('queued','review',(),(),2,40,40,41)
        u,r,rev=record('review','published',u,r,2,rev,rev,rev+1)
        u,r,status,rev=undo(u,r,2,'published',rev,rev)
        self.assertEqual((status,rev),('review',43))
        self.assertEqual(record(status,status,u,r,2,rev,rev,rev),(u,r,rev))
        r,u,status,rev=redo(r,u,2,status,rev,rev)
        self.assertEqual((status,rev,u,r),('published',44,(('queued','review'),('review','published')),()))


class SelectedMatchTests(unittest.TestCase):
    def test_full_span_agreement_composition(self):
        apply = load((ROOT/'examples/ConfirmSelectedMatch.anchor').read_text())
        for s in ('a','📝','a.b','e\u0301','abcde'):
            for start,end in product(range(len(s)+2),repeat=2):
                if (start,end)==(0,len(s)):
                    self.assertEqual(apply(s,start,end),s)
                else:
                    with self.assertRaises(ValueError): apply(s,start,end)
        for args in [('a',True,1),('a',0,False),('a',-1,1),('a',0,-1)]:
            with self.assertRaises((TypeError,ValueError)): apply(*args)
