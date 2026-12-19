"""Independent falsifiers and two compositions of the splice/1 data Element."""
from itertools import product
from pathlib import Path
import random
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from elements.sequence import splice


def reference(s, i, j, r):
    # Enumerate surviving positions; no slicing/concatenation oracle.
    out = []
    for k in range(len(s) + 1):
        if k == i:
            out.extend(r)
        if k < len(s) and not i <= k < j:
            out.append(s[k])
    return ''.join(out) if type(s) is str else tuple(out)


class TestSequenceElement(unittest.TestCase):
    def check_relation(self, s, i, j, r):
        actual = splice(s, i, j, r)
        self.assertEqual(actual, reference(s, i, j, r))
        self.assertIs(type(actual), type(s))
        self.assertEqual(actual[:i], s[:i])
        self.assertEqual(actual[i+len(r):], s[j:])
        self.assertEqual(len(actual), len(s)-(j-i)+len(r))
        self.assertEqual(actual == s, r == s[i:j])
        self.assertEqual(splice(actual, i, i+len(r), s[i:j]), s)

    def test_exhaustive_small_text_and_tokens(self):
        for make in (''.join, tuple):
            cases = 0
            for n in range(5):
                for seq in product('ab', repeat=n):
                    s = make(seq)
                    for i in range(n+1):
                        for j in range(i, n+1):
                            for m in range(3):
                                for r in product('ab', repeat=m):
                                    self.check_relation(s, i, j, make(r))
                                    cases += 1
            self.assertEqual(cases, 2457)

    def test_random_compositions(self):
        rng = random.Random(38)
        for make in (''.join, tuple):
            for _ in range(250):
                s = make(rng.choices(['a','b','📝','\u0301','\n'], k=rng.randrange(256)))
                for _ in range(4):
                    i, j = sorted(rng.choices(range(len(s)+1), k=2))
                    r = make(rng.choices(['x','β','✅','\u0301'], k=rng.randrange(20)))
                    self.check_relation(s, i, j, r)
                    s = splice(s, i, j, r)

    def test_type_and_range_falsifiers(self):
        class Fancy(str):
            pass
        for args in (([],0,0,[]),('a',0,1,('b',)),(('a',),0,1,'b'),
                     (('a',),0,1,(1,)),(([],),0,1,()),('a',True,1,''),
                     ('a',0,False,''),('a',0.0,1,''),(Fancy('a'),0,1,'b'),
                     ('a',0,1,Fancy('b'))):
            with self.subTest(args=args), self.assertRaises(TypeError):
                splice(*args)
        for i,j in ((-1,0),(0,2),(1,0),(2,2),(0,-1)):
            with self.subTest(i=i,j=j), self.assertRaises(ValueError):
                splice('a',i,j,'')

    def test_unicode_and_boundaries(self):
        self.assertEqual(splice('a📝e\u0301b',1,2,'✅'),'a✅e\u0301b')
        self.assertEqual(splice('a📝e\u0301b',3,4,''),'a📝eb')
        self.assertEqual(splice('',0,0,'draft'),'draft')
        self.assertEqual(splice('draft',0,5,''),'')
        self.assertEqual(splice('a',1,1,'b'),'ab')
        self.assertEqual(splice('abc',1,1,''),'abc')

    def test_distinct_work_queue_composition(self):
        queue = ('collect','review','publish')
        updated = splice(queue,1,2,('test','review'))
        self.assertEqual(updated, ('collect','test','review','publish'))
        self.assertEqual(splice(updated,0,1,()), ('test','review','publish'))
        self.assertEqual(queue, ('collect','review','publish'))
        self.assertEqual(splice(updated,1,3,('review',)), queue)

    def test_large_text_and_caller_resource_refusal(self):
        s = 'a'*100_000
        self.check_relation(s,1,99_999,'📝'*100)
        # Example caller checks its own allocation limit; not a new Element gate.
        def bounded(s,i,j,r):
            if len(s)-(j-i)+len(r)>8:
                raise MemoryError('caller allocation limit')
            return splice(s,i,j,r)
        original = '12345678'
        with self.assertRaises(MemoryError):
            bounded(original,0,0,'9')
        self.assertEqual(original,'12345678')
        self.assertEqual(bounded(original,0,1,'9'),'92345678')


if __name__ == '__main__':
    unittest.main()
