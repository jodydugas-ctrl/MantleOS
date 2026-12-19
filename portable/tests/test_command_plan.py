"""Generic plan execution without editor-specific types or methods."""
import unittest
from elements.plan import Operation, PlanRejected, execute_plan


class CommandPlanTests(unittest.TestCase):
    def test_workflow_plan(self):
        # Different host: submit an ordered work queue only after a check.
        calls = []
        def submit(queue):
            calls.append(queue)
            return len(queue)
        ops = {'append': Operation(lambda queue, item: queue + (item,)),
               'submit': Operation(submit, ('queue-submit',), 'queue-returned')}
        plan = {'steps': [['new', 'append', 'queue', 'item'], ['count', 'submit', 'new']], 'return': 'count'}
        for length in range(6):
            for item in ('a', '', '📝'):
                queue = ('pending',) * length
                self.assertEqual(execute_plan(plan, {'queue': queue, 'item': item}, ops, {'queue-submit'}, (int,)), length+1)
                self.assertEqual(calls[-1], queue + (item,))

    def test_all_structure_checked_before_effect(self):
        calls = []
        ops = {'write': Operation(calls.append, ('write',), 'write-returned'),
               'identity': Operation(lambda x:x)}
        good = ['written', 'write', 'x']
        for steps, result, grants in [
            ([good, ['late','unknown','x']], 'x', {'write'}),
            ([good, ['late','identity','missing']], 'x', {'write'}),
            ([good, ['late','identity']], 'x', {'write'}),
            ([good, ['x','identity','x']], 'x', {'write'}),
            ([good, ['again','write','x']], 'x', {'write'}),
            ([good], 'missing', {'write'}),
            ([good], 'x', set()),
            ([], 'x', {'write'}),
            ([good, [0,'identity','x']], 'x', {'write'}),
        ]:
            with self.assertRaises(PlanRejected) as caught:
                execute_plan({'steps':steps,'return':result}, {'x':'payload'}, ops, grants, (str,))
            self.assertEqual(caught.exception.observed_effects, ())
            self.assertEqual(calls, [])

    def test_observations_survive_later_refusal(self):
        def fail(value):
            raise ValueError('stale')
        ops = {'write': Operation(lambda x: x, ('write',), 'write-returned'),
               'check': Operation(fail)}
        plan = {'steps': [['written','write','x'], ['checked','check','written']], 'return':'checked'}
        with self.assertRaisesRegex(PlanRejected,'stale') as caught:
            execute_plan(plan, {'x':'payload'}, ops, {'write'}, (str,))
        self.assertEqual(caught.exception.observed_effects, ('write-returned',))
        plan = {'steps': [['written','write','x']], 'return':'written'}
        with self.assertRaisesRegex(PlanRejected,'result disagrees') as caught:
            execute_plan(plan, {'x':'payload'}, ops, {'write'}, (int,))
        self.assertEqual(caught.exception.observed_effects, ('write-returned',))

    def test_nested_refusal_observations_are_preserved(self):
        def fail():
            raise PlanRejected('nested refusal', ('nested-returned',))
        ops = {'write': Operation(lambda: None, ('write',), 'write-returned'),
               'nested': Operation(fail)}
        with self.assertRaises(PlanRejected) as caught:
            execute_plan({'steps': [['written','write'],['out','nested']], 'return':'out'}, {}, ops, {'write'}, (str,))
        self.assertEqual(caught.exception.observed_effects, ('write-returned','nested-returned'))
