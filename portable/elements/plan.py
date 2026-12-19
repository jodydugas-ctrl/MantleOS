"""Execute trusted, straight-line command declarations over explicitly bound capabilities."""
from dataclasses import dataclass
from inspect import signature as callable_signature


class PlanRejected(ValueError):
    def __init__(self, message, observed_effects=()):
        super().__init__(message)
        self.observed_effects = tuple(observed_effects)


@dataclass(frozen=True)
class Operation:
    call: object
    grants: tuple = ()
    receipt: str = ''


def execute_plan(plan, values, operations, grants, result_types):
    """Preflight all references, arities and grants; never resolve code from data.

    Capabilities are trusted; grants constrain declared calls, not arbitrary
    Python behavior. No concurrency, rollback or proof of external effects.
    """
    names, used, steps = set(values), set(), []
    if type(plan) is not dict or set(plan) != {'steps', 'return'} or type(plan['steps']) is not list:
        raise PlanRejected('invalid plan')
    for row in plan['steps']:
        if (type(row) is not list or len(row) < 2 or any(type(v) is not str for v in row)):
            raise PlanRejected('invalid plan step')
        target, op, *args = row
        if not target.isidentifier() or target in names or op not in operations or not set(args) <= names:
            raise PlanRejected('invalid plan reference')
        capability = operations[op]
        try:
            callable_signature(capability.call).bind(*([None] * len(args)))
        except (TypeError, ValueError) as exc:
            raise PlanRejected('invalid plan arity') from exc
        required = set(capability.grants)
        if not required <= grants or required & used:
            raise PlanRejected('plan exceeds or repeats grant')
        used.update(required)
        names.add(target)
        steps.append((target, capability, tuple(args)))
    result = plan['return']
    if type(result) is not str or result not in names or used != grants:
        raise PlanRejected('invalid plan result or incomplete grants')
    state, observed = dict(values), []
    for target, capability, args in steps:
        try:
            state[target] = capability.call(*(state[a] for a in args))
        except (TypeError, ValueError) as exc:
            raise PlanRejected(str(exc), (*observed, *getattr(exc, 'observed_effects', ()))) from exc
        if capability.receipt:
            observed.append(capability.receipt)
    if type(state[result]) not in result_types:
        raise PlanRejected("plan result disagrees with declaration", observed)
    return state[result]
