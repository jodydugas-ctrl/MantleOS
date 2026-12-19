"""Pure, in-process MantleOS 3.7 policy. No Heart install, MIND or host effects.
The native policy is a finite refinement of the existing command guard; it
never grants host authority or replaces payload/state/effect validation.
"""
from .compiled_route import evaluate_anchor, POLICY_SPEC

_ACTIONS = frozenset(POLICY_SPEC['domains'][0]) - {'unsupported'}


def route_action(action):
    # Classification only: clean/no is a hypothetical case, not an observation.
    # Actual discard authorization is evaluated separately after payload checks.
    token = action if type(action) is str and action in _ACTIONS else 'unsupported'
    return evaluate_anchor(token, 'clean', 'no')


def replacement_allowed(action, dirty, discard):
    if action not in ('new', 'open') or type(dirty) is not bool or type(discard) is not bool:
        raise ValueError('Expected New/Open and observed Boolean dirty/discard')
    return evaluate_anchor(action, 'dirty' if dirty else 'clean', 'yes' if discard else 'no') == 'files'
