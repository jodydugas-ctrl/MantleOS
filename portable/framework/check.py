"""Offline reference checks. No network, credentials or installed project."""
from collections import Counter, deque
from functools import wraps
from itertools import product
from operator import add, mul
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sqlite3
import sys
import subprocess
from hashlib import sha256

if not __debug__:
    raise RuntimeError("Enable assertions before running these checks.")
source = Path(__file__).with_name("MantleOS_Blueprint.md").read_text(encoding="utf8")

def table(name, columns):
    marker = f"<!-- anchor {name} -->\n"
    assert source.count(marker) == 1
    lines = source.split(marker)[1].lstrip().split("\n\n", 1)[0].splitlines()
    def fields(line):
        assert line.startswith("|") and line.endswith("|")
        return tuple(part.strip() for part in line[1:-1].split("|"))
    assert fields(lines[0]) == tuple(columns.split())
    return [fields(line) for line in lines[2:]]

def check(rows, domains, outputs, expected):
    for row in rows:
        assert len(row) == len(domains) + 1 and row[-1] in outputs
        assert all(v == "*" or v in d for v, d in zip(row, domains))
    results = {}
    for point in product(*domains):
        hits = [row[-1] for row in rows if all(
            value in ("*", item) for value, item in zip(row, point))]
        assert hits == [expected(*point)], (point, hits)
        results[point] = hits[0]
    return results

def route(gate, work, one, two):
    if gate != "allow":
        return gate.upper()
    if work == "reflex":
        return "LOCAL"
    ready, answer = (one, "BODY_CALL") if work == "judge" else (two, "MIND_CALL")
    return answer if ready == "ready" else "HOLD"

actions = dict(verified="reuse", unavailable="defer", broken="repair",
               unknown="inspect", absent="propose")
def fit(finding, needed):
    if finding == "denied":
        return "refuse"
    return actions[finding] if needed == "yes" else "stop"

def contracts():
    ready = ("ready", "down")
    for name, header, domains, answers, reference in [
        ("fit", "finding needed result",
         [(*actions, "denied"), ("yes", "no")],
         "reuse refuse defer repair inspect propose stop", fit),
        ("route", "gate work one two result",
         [("deny", "hold", "allow"), ("reflex", "judge", "create"), ready, ready],
         "DENY HOLD LOCAL BODY_CALL MIND_CALL", route)]:
        rows = table(name, header)
        def verify(candidate):
            return check(candidate, domains, answers.split(), reference)
        results = verify(rows)
        print(name, len(results))
        wrong = "stop" if name == "fit" else "LOCAL"
        for bad in [rows[1:], rows + rows[:1], [rows[0] + ("extra",)] + rows[1:],
                    [(*rows[0][:-1], wrong)] + rows[1:]]:
            try:
                verify(bad)
            except AssertionError:
                continue
            raise AssertionError("undetected broken table")

class TextHost:
    """One opaque command and a text Face. The actual display receiver is a file."""
    def __init__(self, path, name):
        self.face = path
        self.commands = {name: add}
        self.frame = 0

    def invoke(self, name, a, b, display_error=0, refresh=True):
        self.frame += 1
        result = self.commands[name](a, b)
        if refresh:
            self.face.write_text(json.dumps([self.frame, result + display_error]),
                                 encoding="utf8")
        return result

def attach(registry, sink):
    # Only for the fixture's two-integer synchronous registration contract.
    original = registry.copy()
    def tap(site, function):
        @wraps(function)
        def observed(a, b):
            value = function(a, b)
            try:
                sink((site, a, b, value))
            except OSError:
                faults.append(site)
            return value
        return observed
    faults = []
    for site, function in original.items():
        registry[site] = tap(site, function)
    return original, faults

def compare_effect(expected, epoch, sample):
    if expected is None:
        return "no nerve"
    if sample is None:
        return "unknown"
    revision, received = sample
    if revision != epoch:
        return "stale"
    return "agree" if received == expected else "conflict"

def compare_face(path, frame, observed):
    try:
        sample = json.loads(path.read_text(encoding="utf8"))
    except (OSError, ValueError):
        return "unknown"
    if (type(sample) is not list or len(sample) != 2
            or any(type(v) is not int for v in sample)):
        return "unknown"
    return compare_effect(observed, frame, sample)

def freshness_trial(directory):
    # Both comparisons receive the same valid Face samples from one run.
    host = TextHost(directory / "trial.txt", "op")
    trace = []
    attach(host.commands, trace.append)
    cases = [(2, 3, True, 0, "agree"), (1, 4, False, 0, "stale"),
             (1, 4, True, 1, "conflict"), (1, 4, True, 0, "agree")]
    failures = []
    for step, (a, b, refresh, error, required) in enumerate(cases, 1):
        host.invoke("op", a, b, display_error=error, refresh=refresh)
        assert len(trace) == step and trace[-1] == ("op", a, b, 5)
        internal = trace[-1][-1]
        frame, shown = json.loads(host.face.read_text(encoding="utf8"))
        assert (frame, shown) == [(1, 5), (1, 5), (3, 6), (4, 5)][step - 1]
        assert compare_face(host.face, host.frame, internal) == required
        value_only = "agree" if shown == internal else "conflict"
        if value_only != required:
            failures.append((step, required, value_only))
    assert failures == [(2, "stale", "agree")]
    print("Face: 4/4 with freshness, 3/4 without. Reject removal.")

def save_experiment(directory):
    # New path per action supplies an independent receipt identity.
    for version, text in enumerate(["", "café 🌙", "preserve this draft"], 1):
        path = directory / f"draft-{version}.txt"
        expected = text.encode("utf8")
        def receive():
            try:
                return path.name, path.read_bytes()
            except OSError:
                return None

        assert compare_effect(expected, path.name, receive()) == "unknown"
        path.write_text(text, encoding="utf8", newline="")
        assert compare_effect(expected, path.name, receive()) == "agree"
        assert compare_effect(expected, "later.txt", receive()) == "stale"
        path.write_bytes(expected + b"?")
        assert compare_effect(expected, path.name, receive()) == "conflict"
    print("Save: empty, Unicode and draft checked")

def host_experiment(directory, name):
    host = TextHost(directory / "face.txt", name)
    assert host.invoke(name, 2, 3) == 5
    log = []
    baseline, faults = attach(host.commands, log.append)
    assert list(baseline) == [name] and not log
    pressure = 0
    for beat in range(2):
        for _ in range(2):
            host.invoke(name, 2, 2)
        pressure += 2  # Fresh uses, more than once this beat.
    assert pressure == 4 and len(log) == 4 and not faults
    # Scripted rivals. No claim of live model inference.
    rivals = {"sum": add, "product": mul}
    assert all(f(a, b) == y for _, a, b, y in log for f in rivals.values())
    forecasts = {k: f(2, 3) for k, f in rivals.items()}
    assert forecasts == {"sum": 5, "product": 6}
    host.invoke(name, 2, 3)
    internal = log[-1][-1]
    assert compare_face(host.face, host.frame, internal) == "agree"
    survivors = [k for k, v in forecasts.items() if v == internal]
    assert survivors == ["sum"]
    # Verify a fresh finite table against an independent counting procedure.
    candidate = {}
    for x, y in product(range(4), repeat=2):
        actual = host.invoke(name, x, y)
        expected = len([0] * x + [0] * y)
        assert actual == expected == rivals[survivors[0]](x, y)
        candidate[x, y] = actual
    # Recompose the learned relation as a five-seat capacity check.
    def fits(pair):
        if any(type(n) is not int for n in pair) or pair not in candidate:
            return "hold"
        return "fits" if candidate[pair] <= 5 else "full"

    assert fits((2, 3)) == "fits" and fits((3, 3)) == "full"
    assert fits((4, 0)) == fits((True, 0)) == "hold"
    host.invoke(name, 2, 3, display_error=1)
    assert compare_face(host.face, host.frame, log[-1][-1]) == "conflict"
    host.invoke(name, 2, 3)
    host.invoke(name, 2, 3, refresh=False)
    assert compare_face(host.face, host.frame, log[-1][-1]) == "stale"
    host.face.unlink()
    assert compare_face(host.face, host.frame, log[-1][-1]) == "unknown"
    host.commands.update(baseline)

    def damaged_sensor(_):
        raise OSError("test observer failure")
    original, failures = attach(host.commands, damaged_sensor)
    assert host.invoke(name, 2, 3) == 5 and failures == [name]
    assert compare_face(host.face, host.frame, None) == "no nerve"
    assert json.loads(host.face.read_text(encoding="utf8")) == [host.frame, 5]
    host.commands.update(original)
    host.commands[name] = mul  # Deliberately break the host's promised behavior.
    attach(host.commands, log.append)
    host.invoke(name, 2, 3)
    assert compare_face(host.face, host.frame, log[-1][-1]) == "agree"
    assert log[-1][-1] != candidate[2, 3]
    host.commands.update(baseline)
    size = len(log)
    assert host.invoke(name, 2, 3) == 5 and len(log) == size
    print(name, "observed, challenged, restored")

def cadence():
    def play(bits, mode):
        p = r = 0
        for x in bits:
            u = x * (1-p)
            y = u * (1-r) if mode == 3 else u
            p, r = (x if mode == 1 else y), x * (1-u)
            yield str(y)
    for mode, prefix in enumerate(("100000", "101010", "100100"), 1):
        assert "".join(play([1]*6 + [0, 1], mode)) == prefix + "01"
    assert "".join(play([1, 0, 1, 0, 0], 3)) == "10100"

def signature(m, gates, wires, out):
    states = list(product((0, 1), repeat=m))
    transitions = {}
    for state in states:
        for bit in (0, 1):
            values = [bit, *state]
            for i, j in gates:
                values.append(values[i] * (1 - values[j]))
            successor = tuple(values[i] for i in wires)
            transitions[state, bit] = values[out], successor

    groups = dict.fromkeys(states, 0)
    while True:
        labels, revised = {}, {}
        for state in states:
            edges = (transitions[state, bit] for bit in (0, 1))
            row = tuple((output, groups[target]) for output, target in edges)
            revised[state] = labels.setdefault(row, len(labels))
        if groups == revised:
            break
        groups = revised

    queue = deque([states[0]])
    seen = {groups[states[0]]: 0}
    rows = []
    while queue:
        state = queue.popleft()
        row = ""
        for bit in (0, 1):
            output, target = transitions[state, bit]
            group = groups[target]
            if group not in seen:
                seen[group] = len(seen)
                queue.append(target)
            row += f"{output}{seen[group]}"
        rows.append(row)
    return ".".join(rows)

def family(m, k):
    taps = range(1 + m + k)
    inputs = [product(range(1 + m + j), repeat=2) for j in range(k)]
    for gates in product(*inputs):
        for wires in product(taps, repeat=m):
            for out in taps:
                yield signature(m, gates, wires, out), out == m + k

def catalogue():
    best, targets = {}, Counter()
    count = 0
    for m, k in product(range(3), repeat=2):
        for key, last in family(m, k):
            count += 1
            if (m, k) == (2, 2) and last:
                targets[key] += 1
            best[key] = min(best.get(key, m + k), m + k)
    assert (count, sum(targets.values()), len(targets)) == (19234, 3600, 48)
    assert sum(best[t] < 4 for t in targets) == 18
    inbox = signature(2, ((1, 0), (2, 0)), (0, 3), 4)
    assert inbox == "0001.0201.1001" and targets[inbox] == 6 and best[inbox] == 4
    print(count, sum(targets.values()), len(targets))

def compare_histories():
    # Explore all reachable pairs of a history and a three-state implementation.
    todo = deque([("", 0)])
    visited = set()
    empty = [("quiet", 0), ("quiet", 2), ("notice", 0)]
    while todo:
        history, state = todo.popleft()
        if (history, state) in visited:
            continue
        visited.add((history, state))
        for bit in "01?-":
            recent = {"?": "", "-": history}.get(bit, (history + bit)[-2:])
            signal = "notice" if history + bit == "100" else "quiet"
            expected = "hold" if bit == "?" else signal
            actual, successor = {
                "?": ("hold", 0), "-": ("quiet", state),
                "1": ("quiet", 1), "0": empty[state],
            }[bit]
            assert actual == expected, (history, state, bit)
            todo.append((recent, successor))
    assert len(visited) == 7
    print("reachable pairs", len(visited), "edges checked", 4 * len(visited))

def metabolism():
    def compare(direct, body, follow_up, escalations):
        return 10 * direct, sum(body + (follow_up if i < escalations else 0)
                                for i in range(10))

    assert compare(1000, 120, 1100, 2) == (10000, 3400)
    assert compare(1000, 120, 1100, 8) == (10000, 10000)
    assert compare(1000, 120, 1100, 9) == (10000, 11100)
    assert compare(80, 120, 1100, 0) == (800, 1200)

    # Compare with the best available path over the same remaining workload.
    def costs(uses, refresh=0):
        return 120 * uses, 80 * uses, 400 + 40 * uses + refresh

    for n, refresh, amounts, wins in [
        (8, 0, (960, 640, 720), False),
        (10, 0, (1200, 800, 800), False),
        (11, 0, (1320, 880, 840), True),
        (11, 80, (1320, 880, 920), False),
    ]:
        original, best, proposed = costs(n, refresh)
        assert (original, best, proposed) == amounts
        assert (proposed < min(original, best)) == wins
    print("Lifetime cost: 4/4 synthetic comparisons")

    # Serial Heart, single grant, unique invocation IDs, no replenishment.
    grant, protected = 500, 100
    pending, charged = {}, {}

    def free():
        return grant - sum(charged.values()) - sum(pending.values())

    def admit(key, cap, recovery=False):
        if key in pending or key in charged or cap <= 0:
            return False
        if cap > free() - (0 if recovery else protected):
            return False
        pending[key] = cap
        return True

    def settle(key, used):
        if key in charged:
            assert charged[key] == used
            return
        assert 0 <= used <= pending[key]
        charged[key] = used
        del pending[key]

    assert admit("batch", 300)
    assert not admit("batch", 300)
    assert not admit("memory", 150)  # Waiting for the batch receipt.
    settle("batch", 230)
    settle("batch", 230)             # Duplicate receipt.
    assert free() == 270 and admit("memory", 170)
    assert not admit("next-beat", 1) # No automatic grant on wake.
    assert admit("recovery", 100, recovery=True)
    assert free() == 0 and charged == {"batch": 230}
    assert pending == {"memory": 170, "recovery": 100}


# Continuous VCW checks
def pack(obj):
    return json.dumps(obj, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def events():
    yield "self", "reader", "Verify archive imports"
    yield "duty", "d1", "Check North before publication"
    yield "evidence", "doc-17", "North survey imported as spruce.txt"
    yield "evidence", "doc-27", "North survey imported as pine.txt"
    yield "secret", "doc-17", "PRIVATE_FIXTURE"
    for i in range(6, 1_000_001):
        if i == 900_123:
            yield "fault", "scanner", "unreadable page"
        else:
            yield "reflex", "scanner", "page read"


def append(db, rows):
    with db:
        db.executemany("INSERT INTO history(kind,subject,detail) VALUES(?,?,?)", rows)


def head(db):
    return db.execute("SELECT coalesce(max(id),0) FROM history").fetchone()[0]


def index(db):
    # Rebuildable access paths. The authoritative journal stays untouched.
    db.executescript("""
        DROP INDEX IF EXISTS by_kind;
        DROP INDEX IF EXISTS by_object;
        CREATE INDEX by_kind ON history(kind,id);
        CREATE INDEX by_object ON history(subject,kind,id);
    """)


def rows(db, kind, cut, since=0):
    return db.execute("""SELECT id,subject,detail FROM history
                         WHERE kind=? AND id>? AND id<=? ORDER BY id""",
                      (kind, since, cut))


def lookup(db, words, cut):
    # Search only the fixture's shareable observations and follow stable IDs.
    # A later correction supersedes the earlier version in the current view.
    terms = set(words.casefold().split())
    ids = sorted({key for _, key, text in rows(db, "evidence", cut)
                  if terms.issubset(text.casefold().split())})
    if len(ids) != 1:
        return {"status": "ambiguous" if ids else "unknown", "matches": len(ids)}
    matches = db.execute("""SELECT id,subject,detail FROM history
                            WHERE subject=? AND kind='evidence' AND id<=?
                            ORDER BY id DESC LIMIT 2""", (ids[0], cut)).fetchall()
    return {"status": "found", "current": matches[0], "prior": matches[1:]}


def wake(db, previous, cut, question, budget=1024):
    # The test has only immutable consecutive IDs, one writer and a trusted
    # local controller. Synthetic records have small bounded field sizes.
    assert 0 <= previous < cut <= head(db)
    duties = {}
    for seq, key, detail in rows(db, "duty", cut):
        if detail == "closed":
            duties.pop(key, None)
        else:
            duties[key] = (seq, detail)
    counts = dict(db.execute("""SELECT kind,count(*) FROM history
                                WHERE id>? AND id<=? AND kind!='secret'
                                GROUP BY kind ORDER BY kind""", (previous, cut)))
    mandatory = {
        "self": list(rows(db, "self", cut))[-1],
        "through": cut, "since": previous, "activity": counts,
        "open": duties,
        "faults": list(rows(db, "fault", cut, previous)),
        "question": question,
    }
    packet = {**mandatory, "recall": lookup(db, question, cut)}
    if len(pack(packet)) <= budget:
        return "ready", pack(packet)
    packet["recall"] = {"status": "page required"}
    if len(pack(packet)) <= budget:
        return "partial", pack(packet)
    # The caller keeps the prior cursor and pages the same snapshot.
    return "hold", None


def contact(payload, allowed):
    # No provider secrets are in this synthetic model input. No response yet.
    if allowed and payload is not None:
        return bytes(payload)
    return None


def order_test():
    # Distinct local histories can become indistinguishable to a raw-input observer.
    payloads, ordered = [], []
    for actions in (("open", "close"), ("close", "open")):
        db = sqlite3.connect(":memory:")
        db.execute("CREATE TABLE history(id INTEGER PRIMARY KEY, kind, subject, detail)")
        append(db, [("self", "reader", "Verify archive imports")])
        append(db, (("reflex", "drawer", action) for action in actions))
        payloads.append(contact(wake(db, 1, 3, "drawer")[1], True))
        assert tuple(row[2] for row in rows(db, "reflex", 3)) == actions
        # Exact transitions are included only in the permitted order-sensitive view.
        body = json.loads(payloads[-1])
        body["transitions"] = list(rows(db, "reflex", 3))
        ordered.append(contact(pack(body), True))
        db.close()
    assert ordered[0] != ordered[1]
    assert payloads[0] and payloads[0] == payloads[1]
    print("Blind spot reproduced | opposite action order, identical count-only view")


def duty_page(db, cut, cursor, budget):
    # Fixture uses one update per duty per sequence. The cursor belongs to this cut.
    page = {"through": cut, "items": []}
    if len(pack(page)) > budget:
        raise ValueError("Page envelope exceeds budget")
    candidates = db.execute("""
        SELECT id,subject,detail FROM history h
        WHERE kind='duty' AND id>? AND id<=? AND detail<>'closed'
        AND NOT EXISTS (
            SELECT 1 FROM history n WHERE n.kind='duty' AND n.subject=h.subject
            AND n.id>h.id AND n.id<=?
        ) ORDER BY id""", (cursor, cut, cut))
    for item in candidates:
        page["items"].append(item)
        if len(pack(page)) > budget:
            page["items"].pop()
            if not page["items"]:
                raise ValueError("One required item exceeds budget")
            break
    return pack(page)


def continuity_test(path):
    db = sqlite3.connect(path)
    db.execute("""CREATE TABLE history(
        id INTEGER PRIMARY KEY, kind TEXT, subject TEXT, detail TEXT)""")
    append(db, events())
    assert head(db) == 1_000_000
    index(db)
    question = "north spruce.txt"
    early = wake(db, 0, 100, question)[1]
    before = wake(db, 750_000, 1_000_000, question)[1]
    report = json.loads(before)
    assert report["activity"] == {"fault": 1, "reflex": 249_999}
    assert report["faults"][0][0] == 900_123
    assert report["open"]["d1"][0] == 2
    assert report["recall"]["current"][0] == 3
    assert b"PRIVATE_FIXTURE" not in before
    assert contact(before, True) == before and contact(before, False) is None
    assert lookup(db, "north survey", head(db))["status"] == "ambiguous"
    assert lookup(db, "evergreen woodland", head(db))["status"] == "unknown"
    print("100 records / 1,000,000 records, packet bytes:", len(early), len(before))
    print("Burst:", report["activity"], "fault at", report["faults"][0][0])
    print("Old duty and source:", report["open"]["d1"][0], report["recall"]["current"][0])
    db.close()

    db = sqlite3.connect(path)
    index(db)
    assert wake(db, 750_000, 1_000_000, question)[1] == before
    append(db, [("evidence", "doc-17", "Corrected name cedar.txt"),
                ("duty", "d1", "closed")])
    current = head(db)
    now = json.loads(wake(db, 1_000_000, current, question)[1])
    assert now["open"] == {}
    assert now["recall"]["current"][0] == 1_000_001
    assert now["recall"]["prior"][0][0] == 3
    assert wake(db, 750_000, 1_000_000, question)[1] == before
    assert wake(db, 750_000, 1_000_000, question, len(before)-1)[0] == "partial"
    append(db, (("duty", f"task{i}", "Review before publication") for i in range(100)))
    cut = head(db)
    assert wake(db, current, cut, question) == ("hold", None)
    cursor, received = 0, []
    while True:
        data = duty_page(db, cut, cursor, 256)
        assert len(data) <= 256
        items = json.loads(data)["items"]
        if not items:
            break
        if cursor == 0:
            append(db, [("duty", "later", "New arrival")])
        received.extend(item[1] for item in items)
        assert items[-1][0] > cursor
        cursor = items[-1][0]
    assert received == [f"task{i}" for i in range(100)]
    assert json.loads(duty_page(db, head(db), cursor, 256))["items"][0][1] == "later"
    assert wake(db, current, head(db), question) == ("hold", None)
    print("Pinned view: 100 duties read, no duties closed, one new arrival pending")
    print("PASS | reopen, rebuild, correction, old view, sharing, ambiguity, overflow")
    db.close()


# Heart, first activation and one-sided observation. All inputs are fictional.
BRAIN = b'{"BODY":"judge","MIND":"create","format":1}'
BRAIN_PIN = "815b813c28bf3854403024affffe67d4eee26479326c422e2c343f3227d78840"


def reconstruct(blob):
    if sha256(blob).hexdigest() != BRAIN_PIN:
        raise ValueError("unknown Brain blueprint")
    spec = json.loads(blob)
    return {role: route("allow", spec[role], "ready", "ready")
            for role in ("BODY", "MIND")}


def require_rejection(work):
    try:
        work()
    except ValueError:
        return
    raise AssertionError("an invalid transition passed")


def establish(db, organism, primer, qualified, interrupted=False):
    # One identity per test store. Simulated key service returns a handle only.
    prior = db.execute("SELECT owner,primer FROM birth").fetchone()
    if prior:
        if prior != (organism, primer):
            raise ValueError("fixed identity or PRIMER changed")
        return
    if not qualified or not primer:
        raise ValueError("unqualified activation")
    with db:
        db.execute("INSERT INTO birth VALUES(1,?,?,?)",
                   (organism, primer, "mock-only-handle/" + organism))
        if interrupted:
            raise ValueError("simulated interruption before publication")


def record(db):
    return db.execute("SELECT owner,primer FROM birth WHERE singleton=1").fetchone()


def request(brain, role, data, identity=None, developmental=False):
    if brain.get(role) != role + "_CALL":
        raise ValueError("unavailable route")
    if developmental:
        if identity is not None:
            raise ValueError("active entity cannot drop its PRIMER")
        first = ["BUILD", "Propose a bounded development check"]
    else:
        if not identity or not identity[1]:
            raise ValueError("personal request without PRIMER")
        first = ["PRIMER", identity[1]]
    return pack([first, ["role", role], ["data", data]])


def started(path, owner, primer):
    brain = reconstruct(BRAIN)
    db = sqlite3.connect(path)
    db.execute("""CREATE TABLE birth(
        singleton INTEGER PRIMARY KEY CHECK(singleton=1),
        owner TEXT, primer TEXT, handle TEXT)""")
    assert not record(db)
    # Developmental MIND fixture proposes a test. The BODY checks a native result.
    setup = request(brain, "MIND", "Which capability needs a check?", developmental=True)
    assert json.loads(setup)[0][0] == "BUILD" and b"PRIMER" not in setup
    proposal = {"test": "echo", "sample": "pine"}
    qualified = (proposal["test"] == "echo" and
                 proposal["sample"].encode().decode() == "pine")
    require_rejection(lambda: establish(db, owner, primer, False))
    require_rejection(lambda: establish(db, owner, primer, qualified, True))
    assert record(db) is None
    require_rejection(lambda: request(brain, "MIND", "early", record(db)))
    establish(db, owner, primer, qualified)
    db.close()
    db = sqlite3.connect(path)
    establish(db, owner, primer, qualified)
    require_rejection(lambda: establish(db, owner, primer + " changed", True))
    identity = record(db)
    assert identity == (owner, primer)
    assert db.execute("SELECT count(*) FROM birth").fetchone() == (1,)
    require_rejection(lambda: request(brain, "BODY", "skip", identity, True))
    db.close()
    return brain, identity


def local_worker(test):
    # No receiver, remote query, transport wait or acknowledgment in this process.
    mode, persist = test
    with TemporaryDirectory(dir=".") as folder:
        brain, identity = started(Path(folder) / "local.db", "app", "Check the source")
        pending = deque()
        lost = 0
        results = []
        examples = [("MIND", "How should I import pine.txt?"),
                    ("BODY", "Is an encoding error likely in pine.txt?"),
                    ("MIND", "Where should I archive the corrected pine.txt?")]
        for number, (role, data) in enumerate(examples, 1):
            raw = request(brain, role, data, identity)
            assert json.loads(raw) == [["PRIMER", identity[1]], ["role", role], ["data", data]]
            assert b"mock-only-handle" not in raw
            grant = mode != "off" and (mode != "revoked" or number == 1)
            copy = contact(raw, grant)
            if copy is not None:
                if mode == "full":
                    lost += 1
                else:
                    pending.append([identity[0], number, role, copy.decode()])
            # Fixed provider stub. No persona rewrite or second model round.
            reply = {"call": number, "result": "private fixture response"}
            results.append([sha256(raw).hexdigest(), reply])
        if mode == "revoked":
            assert len(pending) == 1
        allowed_at_release = (mode == "on")
        offered = len(pending)
        released = [item for item in pending if contact(item[3].encode(), allowed_at_release)]
        # Hidden local consequence after the final request. No further model calls.
        target = Path(folder) / "pine.txt"
        if persist:
            target.write_bytes(b"corrected")
        stored = target.is_file() and target.read_bytes() == b"corrected"
        return {"trace": results, "copies": released, "lost": lost,
                "offered": offered, "local_file": stored}


def receive(inbox, item):
    owner, seq, role, text = item
    if (owner != "app" or type(seq) is not int or seq <= 0 or
            role not in ("BODY", "MIND")):
        raise ValueError("unexpected source or role")
    key = owner, seq
    if key in inbox and inbox[key] != item:
        raise ValueError("same identity, different packet")
    inbox.setdefault(key, item)


def observer_worker(delivery):
    # Separate process, store and persona. All participating processes have exited.
    with TemporaryDirectory(dir=".") as folder:
        brain, identity = started(Path(folder) / "net.db", "net", "Separate fact from guess")
        inbox = {}
        for item in delivery:
            receive(inbox, item)
        if inbox:
            assert len(inbox) == 2 and ("app", 2) not in inbox
            require_rejection(lambda: receive(inbox, ["app", 1, "MIND", "altered"]))
        # The whole foreign input is data, including the other entity's PRIMER.
        observations = [inbox[k] for k in sorted(inbox)]
        own = request(brain, "MIND", observations, identity)
        first, role, data = json.loads(own)
        assert first == ["PRIMER", identity[1]] and data == ["data", observations]
        assert "private fixture response" not in own.decode()
        return {"own_call": role[1], "observed": len(observations),
                "input_digest": sha256(own).hexdigest(),
                "mentions": sum("pine.txt" in item[3] for item in observations)}


def child(job, payload):
    result = subprocess.run([sys.executable, "-I", str(Path(__file__).resolve()), job],
                            input=pack(payload), capture_output=True, timeout=30)
    if result.returncode:
        raise RuntimeError(result.stderr.decode())
    return json.loads(result.stdout)


def independent_checks():
    require_rejection(lambda: reconstruct(BRAIN.replace(b"judge", b"reflex")))
    assert reconstruct(BRAIN) == {"BODY": "BODY_CALL", "MIND": "MIND_CALL"}
    # Each sender finishes while the receiver is absent. The harness alone
    # transports copies. Local traces stay here and never enter NetAI.
    off, on, full, revoked = [child("sender", [mode, True])
                              for mode in ("off", "on", "full", "revoked")]
    assert off["trace"] == on["trace"] == full["trace"] == revoked["trace"]
    assert all(test["local_file"] for test in (off, on, full, revoked))
    assert len(on["trace"]) == len(on["copies"]) == 3
    for (digest, _), (_, _, _, raw) in zip(on["trace"], on["copies"]):
        assert sha256(raw.encode()).hexdigest() == digest
    assert not (off["copies"] or full["copies"] or revoked["copies"])
    assert full["lost"] == 3
    assert revoked["offered"] == 1 and len(revoked["copies"]) == 0
    missing = child("sender", ["on", False])
    assert not missing["local_file"] and missing["copies"] == on["copies"]
    empty = child("observer", [])
    assert (empty["own_call"], empty["observed"], empty["mentions"]) == ("MIND", 0, 0)
    views = []
    for case in [on, missing]:
        a, _, c = case["copies"]
        seen = child("observer", [c, a, a])
        assert (seen["own_call"], seen["observed"], seen["mentions"]) == ("MIND", 2, 2)
        views.append(seen["input_digest"])
    assert views[0] == views[1] and views[0] != empty["input_digest"]
    print("Different file outcomes, identical observer inputs. Receipt required for certainty.")
    print("Activation: pinned Brain, development, interruption and fixed PRIMER passed")
    print("Four sender modes: identical 3-call traces. Authorized copies: 3/3")
    print("Observer: independent wake with 0 inputs and with 2 distinct delayed inputs")


def projection_check(path):
    # A synthetic receiver; no real key, grant service, remote effect or transport.
    identity = ("parent", "Observe before claiming")
    brain = reconstruct(BRAIN)
    for projection in ("p1", "p2"):
        packet = json.loads(request(brain, "MIND", projection, identity))
        assert packet[0] == ["PRIMER", identity[1]]
        assert sum(item[0] == "PRIMER" for item in packet) == 1
    db = sqlite3.connect(path)
    db.execute("CREATE TABLE received (stream TEXT, seq INTEGER, payload TEXT, PRIMARY KEY(stream, seq))")
    def accept(stream, seq, payload, grant):
        if not grant:
            return "denied"
        prior = db.execute("SELECT payload FROM received WHERE stream=? AND seq=?", (stream, seq)).fetchone()
        if prior is not None:
            return "duplicate" if prior[0] == payload else "conflict"
        with db:
            db.execute("INSERT INTO received VALUES (?,?,?)", (stream, seq, payload))
        return "accepted"
    def contiguous(stream):
        rows = db.execute("SELECT seq FROM received WHERE stream=? ORDER BY seq", (stream,))
        cursor = 0
        for (seq,) in rows:
            if seq != cursor + 1:
                break
            cursor = seq
        return cursor
    assert accept("p1", 2, "effect attempted", True) == "accepted"
    assert contiguous("p1") == 0
    assert accept("p1", 1, "observation", True) == "accepted"
    # Commit happened, but sender did not receive its acknowledgment.
    db.close()
    db = sqlite3.connect(path)
    assert accept("p1", 1, "observation", True) == "duplicate"
    assert contiguous("p1") == 2
    assert accept("p1", 1, "changed observation", True) == "conflict"
    assert accept("p2", 1, "independent observation", True) == "accepted"
    assert accept("p2", 2, "expired", False) == "denied"
    assert contiguous("p2") == 1
    assert db.execute("SELECT count(*) FROM received").fetchone() == (3,)
    assert db.execute("SELECT payload FROM received WHERE stream='p1' AND seq=2").fetchone() == ("effect attempted",)
    # Acknowledgment of this observation is not a verified effect receipt.
    assert db.execute("SELECT count(*) FROM received WHERE payload='effect verified'").fetchone() == (0,)
    db.close()
    print("Engram fixture: shared PRIMER, durable deduplication, gaps, conflict, expired grant; effect unverified")


if __name__ == "__main__":
    if len(sys.argv) == 2:
        worker = {"sender": local_worker, "observer": observer_worker}[sys.argv[1]]
        sys.stdout.buffer.write(pack(worker(json.load(sys.stdin))))
        raise SystemExit(0)
    contracts()
    metabolism()
    with TemporaryDirectory(dir=".") as tmp:
        freshness_trial(Path(tmp))
        save_experiment(Path(tmp))
        for opaque in ["fn_482", "z17"]:
            host_experiment(Path(tmp), opaque)
    cadence()
    catalogue()
    compare_histories()
    order_test()
    with TemporaryDirectory(dir=".") as directory:
        continuity_test(Path(directory) / "fixture.db")
    independent_checks()
    with TemporaryDirectory(dir=".") as directory:
        projection_check(Path(directory) / "projection.db")
    print("PASS · offline scope only")
