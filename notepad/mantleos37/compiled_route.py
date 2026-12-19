"""MantleOS Layer-0 BioSoftware Organ: notepad_command_route (Genesis Anchor 2.0 + Continuity)."""
from __future__ import annotations

from collections import deque
from itertools import product
import json
import sys

CAPABILITY = 'notepad_command_route'
ANCHOR_SOURCE = '# Native finite refinement of WH-COMMAND-GUARD; not a new design Anchor.\n# Routes are eligibility for further checks, not effect authorization.\nanchor NotepadCommandRoute 2.0\ninput action read edit insert delete undo redo new open save save-as copy cut paste select-all find replace-one replace-all unsupported\ninput dirty clean dirty\ninput discard no yes\nstates idle\noutputs document history files clipboard search reject reject_discard\non * read * * -> document idle\non * edit * * -> document idle\non * insert * * -> document idle\non * delete * * -> document idle\non * undo * * -> history idle\non * redo * * -> history idle\non * new clean * -> files idle\non * new dirty yes -> files idle\non * new dirty no -> reject_discard idle\non * open clean * -> files idle\non * open dirty yes -> files idle\non * open dirty no -> reject_discard idle\non * save * * -> files idle\non * save-as * * -> files idle\non * copy * * -> clipboard idle\non * cut * * -> clipboard idle\non * paste * * -> clipboard idle\non * select-all * * -> clipboard idle\non * find * * -> search idle\non * replace-one * * -> search idle\non * replace-all * * -> search idle\non * unsupported * * -> reject idle\nalways * unsupported * * -> reject idle\nalways * new dirty no -> reject_discard idle\nalways * open dirty no -> reject_discard idle\n'
BINARY_ANCHOR_SOURCE = 'anchor Inbox 2.0\n# Signal once on a trailing 100. A missing observation breaks continuity.\ninput x 0 1\nstates idle active gap\noutputs 0 1 hold\nbudget 2 2\npause - 0\nrestart ? hold\non * 1 -> 0 active\non idle 0 -> 0 idle\non active 0 -> 0 gap\non gap 0 -> 1 idle\nalways * 1 -> 0 active\n'
TRANSITION_TENSOR = {'profile': 'mantle-transition-v1', 'transition_sha256': 'dedf18760f174e0c3797c6fc9a79fa626cd729cb07a673778c8c7c56bae05c93', 'quotient_sha256': 'dedf18760f174e0c3797c6fc9a79fa626cd729cb07a673778c8c7c56bae05c93', 'quotient_states': 1, 'quotient_cardinalities': {'state': 1, 'output': 7, 'joint': 7}, 'shape': [1, 72, 7, 1], 'nonzero_entries': 72, 'cardinalities': {'state': 1, 'output': 7, 'joint': 7}}
POLICY_SPEC = json.loads('{"domains":[["read","edit","insert","delete","undo","redo","new","open","save","save-as","copy","cut","paste","select-all","find","replace-one","replace-all","unsupported"],["clean","dirty"],["no","yes"]],"fields":["action","dirty","discard"],"name":"NotepadCommandRoute","outputs":["document","history","files","clipboard","search","reject","reject_discard"],"rows":[["read","clean","no","document"],["read","clean","yes","document"],["read","dirty","no","document"],["read","dirty","yes","document"],["edit","clean","no","document"],["edit","clean","yes","document"],["edit","dirty","no","document"],["edit","dirty","yes","document"],["insert","clean","no","document"],["insert","clean","yes","document"],["insert","dirty","no","document"],["insert","dirty","yes","document"],["delete","clean","no","document"],["delete","clean","yes","document"],["delete","dirty","no","document"],["delete","dirty","yes","document"],["undo","clean","no","history"],["undo","clean","yes","history"],["undo","dirty","no","history"],["undo","dirty","yes","history"],["redo","clean","no","history"],["redo","clean","yes","history"],["redo","dirty","no","history"],["redo","dirty","yes","history"],["new","clean","no","files"],["new","clean","yes","files"],["new","dirty","no","reject_discard"],["new","dirty","yes","files"],["open","clean","no","files"],["open","clean","yes","files"],["open","dirty","no","reject_discard"],["open","dirty","yes","files"],["save","clean","no","files"],["save","clean","yes","files"],["save","dirty","no","files"],["save","dirty","yes","files"],["save-as","clean","no","files"],["save-as","clean","yes","files"],["save-as","dirty","no","files"],["save-as","dirty","yes","files"],["copy","clean","no","clipboard"],["copy","clean","yes","clipboard"],["copy","dirty","no","clipboard"],["copy","dirty","yes","clipboard"],["cut","clean","no","clipboard"],["cut","clean","yes","clipboard"],["cut","dirty","no","clipboard"],["cut","dirty","yes","clipboard"],["paste","clean","no","clipboard"],["paste","clean","yes","clipboard"],["paste","dirty","no","clipboard"],["paste","dirty","yes","clipboard"],["select-all","clean","no","clipboard"],["select-all","clean","yes","clipboard"],["select-all","dirty","no","clipboard"],["select-all","dirty","yes","clipboard"],["find","clean","no","search"],["find","clean","yes","search"],["find","dirty","no","search"],["find","dirty","yes","search"],["replace-one","clean","no","search"],["replace-one","clean","yes","search"],["replace-one","dirty","no","search"],["replace-one","dirty","yes","search"],["replace-all","clean","no","search"],["replace-all","clean","yes","search"],["replace-all","dirty","no","search"],["replace-all","dirty","yes","search"],["unsupported","clean","no","reject"],["unsupported","clean","yes","reject"],["unsupported","dirty","no","reject"],["unsupported","dirty","yes","reject"]]}')
ROWS = [[tuple(edge) for edge in st] for st in json.loads('[[[0,0],[0,1]],[[0,2],[0,1]],[[1,0],[0,1]]]')]
GATE_SPEC = json.loads('{"gates":[[1,0],[2,0]],"heart":false,"m":2,"out":4,"wires":[0,3]}')
SHIELD = 'observe'
CODEBOOK = tuple(json.loads('["000000","001111","110011"]'))
RADIUS = 1
RESET_PATHS = {int(k): v for k, v in json.loads('{"0":"","1":"1","2":"10"}').items()}
EXPECTED_SIGNATURE = '0001.0201.1001'


def gate_g(a: int, b: int) -> int:
    if a not in (0, 1) or b not in (0, 1):
        raise ValueError(f"Invalid bit inputs: ({a}, {b})")
    return a * (1 - b)


def evaluate_anchor(*args: str) -> str:
    domains = POLICY_SPEC["domains"]
    outputs = set(POLICY_SPEC["outputs"])
    if len(args) != len(domains):
        raise ValueError("BH->WH argument arity mismatch")
    for val, dom in zip(args, domains):
        if val not in dom:
            raise ValueError(f"BH->WH rejected value {val!r} outside domain {dom}")
    hits = [
        r[-1]
        for r in POLICY_SPEC["rows"]
        if all(pat in ("*", arg) for pat, arg in zip(r[:-1], args))
    ]
    if len(hits) != 1 or hits[0] not in outputs:
        raise ValueError(f"WH->BH invariant failure: {hits}")
    return hits[0]


class CompiledCircuit:
    def __init__(self) -> None:
        self.state = [0] * int(GATE_SPEC["m"])

    def step(self, bit: int, high: int = 1) -> int:
        y, next_state = self.step_with_state(tuple(self.state), bit, high)
        self.state = list(next_state)
        return y

    @staticmethod
    def step_with_state(state: tuple[int, ...], bit: int, high: int = 1) -> tuple[int, tuple[int, ...]]:
        if bit not in (0, 1) or high not in (0, 1):
            raise ValueError(f"Invalid inputs: bit={bit}, high={high}")
        values = [bit, *state]
        if GATE_SPEC.get("heart"):
            values.append(high)
        for i, j in GATE_SPEC["gates"]:
            values.append(gate_g(values[i], values[j]))
        out_val = values[int(GATE_SPEC["out"])]
        return out_val, tuple(values[idx] for idx in GATE_SPEC["wires"])





def self_test() -> dict:
    checked = 0
    for pt in product(*POLICY_SPEC["domains"]):
        assert evaluate_anchor(*pt) in POLICY_SPEC["outputs"]
        checked += 1
    try:
        evaluate_anchor(*(["__invalid__"] * len(POLICY_SPEC["domains"])))
        raise AssertionError("BH->WH failed to reject invalid value")
    except ValueError:
        pass
    q = deque([(0, (0,) * int(GATE_SPEC["m"]))])
    seen = {(0, (0,) * int(GATE_SPEC["m"]))}
    while q:
        st, mem = q.popleft()
        for b in (0, 1):
            exp_y, next_st = ROWS[st][b]
            act_y, next_mem = CompiledCircuit.step_with_state(mem, b, 1)
            assert act_y == exp_y
            if (next_st, next_mem) not in seen:
                seen.add((next_st, next_mem))
                q.append((next_st, next_mem))

    return {
        "transition_tensor": TRANSITION_TENSOR,
        "organ": CAPABILITY,
        "biosoftware": True,
        "shield": SHIELD,
        "anchor_points": checked,
        "bfs_pairs": len(seen),
        "circuit_signature": EXPECTED_SIGNATURE,
        "self_test": True,
    }


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "--eval":
        _ev_args = sys.argv[2:]
        _ev_out = evaluate_anchor(*_ev_args)
        print(json.dumps({"organ": CAPABILITY, "args": _ev_args, "output": _ev_out, "route": "LOCAL", "tokens_used": 0}, separators=(",", ":"), ensure_ascii=False))
    else:
        report = self_test()
        print(json.dumps(report, separators=(",", ":"), ensure_ascii=False))
