# Anchor ConfirmDocument SHA-256: 58f697632b4434d2f7356921f5027e26d3c86d78a8da3ddd5eea7b073adb30ca
# Anchor ConfirmHandoff SHA-256: f4a484d672d5fdf0b173676949378e56d720b3eb150752817aa19e9316e5c494
# Anchor ConfirmSelectedMatch SHA-256: 7df75b2415619681a30e95d7b802b5f205cd9eae2d11ead2a2a6c866f0f5c2f7
# Anchor ConfirmWrite SHA-256: 54f1f4cdbfd55bddeb1e85b2611a3a8d3644f878cf3dd7ec621a2c73e0c9eac2
# Anchor DeleteDocument SHA-256: 002f6b91a1a0611ab61ee05daf612cf7ad75f1281e41a5d60b9fee4f03498859
# Anchor EditDocument SHA-256: 62a8599383ba03548ecf62ed1afa0df06e091864dd450b1c6afe606d27f4ec77
# Anchor FindLiteral SHA-256: 31da1c4773a68c598744264ad60a0bcd5d0668d5017d41f16b0bc7a3666c80f6
# Anchor InsertDocument SHA-256: 6acd28169d8931291bbcd7942646b42f6a8e5c2f5967212b7e4632e2a8a2ee6e
# Anchor ProjectDocument SHA-256: 7f30db3ea223825667aa991a864ba0f1e26c6ca8bcfa3b9afa65ecb1146786f7
# Anchor RecordHistory SHA-256: 56576626c1d53d0fa20142fb2b9aceaf08876586ac5ef30c8c289a3b6ec813fa
# Anchor RedoHistory SHA-256: 22f15d9c194659f5ccb382021b88565e889df577e6dcb63aa5125dcec908e8a4
# Anchor ReplaceDocument SHA-256: 8f649a15b04f31a9db74da4c82fe2649048fcbb38d2ac672fa223520b750a7b8
# Anchor ReplaceLiteral SHA-256: b3f5bbbb6a72e80f07b1e030c83e5ff31ee8df943a6f67c6203023cb58acc6a2
# Anchor ResetHistory SHA-256: a68b1edd5a0a5420fb872bfe21c7a3f1dc33ae8f97dca35668e55bf89a91e31b
# Anchor SelectAll SHA-256: 8c71234e2ff05706896ff8c27ef04d80b2a69493037779e04f6c20d309b3a157
# Anchor SelectRange SHA-256: c9fdb2299eaee5bcbc424ca821fdd102149060086691a9e0c7e95b7a00a24523
# Anchor UndoHistory SHA-256: 1d8bf968f64f0c6ade77e07b9c56c34261e5517b44d6d7d90eab74fa2cb16811
# Element SHA-256: 4b82c7addb58047f1538330eda9710b091ef4bc3dd98136a2eb88a85c4dce734
def match(s, expected, observed):
    if type(s) not in (str, tuple) or type(expected) not in (int, str, tuple) or type(observed) is not type(expected):
        raise TypeError("sequence and matching observation types required")
    if any(type(x) is not str for v in (s, expected, observed) if type(v) is tuple for x in v):
        raise TypeError("tokens must be strings")
    if (type(expected) is int and min(expected, observed) < 0) or expected != observed:
        raise ValueError("invalid or mismatched observation")
    return s


def extent(s):
    if type(s) not in (str, tuple) or (type(s) is tuple and any(type(x) is not str for x in s)):
        raise TypeError("text or string tokens required")
    return len(s)


def splice(s, i, j, r):
    if type(s) not in (str, tuple) or type(r) is not type(s):
        raise TypeError("matching text or token tuples required")
    if type(s) is tuple and any(type(x) is not str for v in (s, r) for x in v):
        raise TypeError("tokens must be strings")
    if type(i) is not int or type(j) is not int:
        raise TypeError("integer indices required")
    if not 0 <= i <= j <= len(s):
        raise ValueError("invalid range")
    return s[:i] + r + s[j:]


def revision(s, t, r):
    if type(s) not in (str, tuple) or type(t) is not type(s) or type(r) is not int:
        raise TypeError("matching sequences and integer revision required")
    if type(s) is tuple and any(type(x) is not str for v in (s, t) for x in v):
        raise TypeError("tokens must be strings")
    if r < 0:
        raise ValueError("negative revision")
    return r + (s != t)


def literal_find(s, q, start, case, wrap, backwards):
    import re
    if type(s) is not str or type(q) is not str or any(type(x) is not int for x in (start, case, wrap, backwards)):
        raise TypeError("text and integer search ports required")
    if not q or not 0 <= start <= len(s) or any(x not in (0, 1) for x in (case, wrap, backwards)):
        raise ValueError("invalid search ports")
    first = last = chosen = None
    for hit in re.finditer(re.escape(q), s, 0 if case else re.IGNORECASE):
        r = hit.span()
        if first is None:
            first = r
        last = r
        if backwards:
            if r[1] <= start:
                chosen = r
            elif chosen is not None or not wrap:
                break
        elif r[0] >= start:
            return r
    return chosen or ((last if backwards else first) if wrap else None) or (0, 0)


def journal_record(before, after, undo, redo, limit):
    if any(type(s) is not str for s in (before, after)) or type(limit) is not int:
        raise TypeError("text and integer capacity required")
    if any(type(v) is not tuple or any(type(e) is not tuple or len(e) != 2 or any(type(x) is not str for x in e) for e in v) for v in (undo, redo)):
        raise TypeError("ordered text pairs required")
    if limit < 1 or len(undo) + len(redo) > limit:
        raise ValueError("invalid journal capacity")
    if before == after:
        return undo, redo
    return (undo + ((before, after),))[-limit:], ()


def journal_transfer(source, destination, limit):
    if type(limit) is not int or any(type(v) is not tuple or any(type(e) is not tuple or len(e) != 2 or any(type(x) is not str for x in e) for e in v) for v in (source, destination)):
        raise TypeError("ordered text pairs and integer capacity required")
    if limit < 1 or len(source) + len(destination) > limit or not source:
        raise ValueError("invalid or empty journal")
    before, after = source[-1]
    return source[:-1], destination + (source[-1],), before, after


def literal_replace(s, q, r, case):
    import re
    if any(type(x) is not str for x in (s, q, r)) or type(case) is not int:
        raise TypeError("text and integer replacement ports required")
    if not q or case not in (0, 1):
        raise ValueError("invalid replacement ports")
    return re.subn(re.escape(q), lambda _: r, s, flags=0 if case else re.IGNORECASE)


def span(s, i, j):
    if type(s) not in (str, tuple) or (type(s) is tuple and any(type(x) is not str for x in s)):
        raise TypeError("text or string tokens required")
    if type(i) is not int or type(j) is not int:
        raise TypeError("integer indices required")
    if not 0 <= i <= j <= len(s):
        raise ValueError("invalid range")
    return s[i:j]


def apply_ConfirmDocument(v0, v1, v2):
    if type(v0) is not str or type(v1) is not int or type(v2) is not int:
        raise TypeError("binding port type mismatch")
    v3 = match(v0, v1, v2)
    return v3


def apply_ConfirmHandoff(v0, v1, v2, v3, v4):
    if type(v0) is not str or type(v1) is not int or type(v2) is not int or type(v3) is not tuple or type(v4) is not tuple:
        raise TypeError("binding port type mismatch")
    v5 = match(v0, v1, v2)
    v6 = match(v5, v3, v4)
    return v6


def apply_ConfirmSelectedMatch(v0, v1, v2):
    if type(v0) is not str or type(v1) is not int or type(v2) is not int:
        raise TypeError("binding port type mismatch")
    v3 = 0
    v4 = extent(v0)
    v5 = match(v0, v1, v3)
    v6 = match(v5, v2, v4)
    return v6


def apply_ConfirmWrite(v0, v1, v2, v3, v4):
    if type(v0) is not str or type(v1) is not str or type(v2) is not str or type(v3) is not tuple or type(v4) is not tuple:
        raise TypeError("binding port type mismatch")
    v5 = match(v1, v1, v2)
    v6 = match(v0, v3, v4)
    return v6, v5


def apply_DeleteDocument(v0, v1, v2, v3):
    if type(v0) is not str or type(v1) is not int or type(v2) is not int or type(v3) is not int:
        raise TypeError("binding port type mismatch")
    v4 = ''
    v5 = splice(v0, v1, v2, v4)
    v6 = revision(v0, v5, v3)
    return v5, v6


def apply_EditDocument(v0, v1, v2, v3, v4):
    if type(v0) is not str or type(v1) is not int or type(v2) is not int or type(v3) is not str or type(v4) is not int:
        raise TypeError("binding port type mismatch")
    v5 = splice(v0, v1, v2, v3)
    v6 = revision(v0, v5, v4)
    return v5, v6


def apply_FindLiteral(v0, v1, v2, v3, v4, v5):
    if type(v0) is not str or type(v1) is not str or type(v2) is not int or type(v3) is not int or type(v4) is not int or type(v5) is not int:
        raise TypeError("binding port type mismatch")
    v6, v7 = literal_find(v0, v1, v2, v3, v4, v5)
    return v6, v7


def apply_InsertDocument(v0, v1, v2, v3):
    if type(v0) is not str or type(v1) is not int or type(v2) is not str or type(v3) is not int:
        raise TypeError("binding port type mismatch")
    v4 = splice(v0, v1, v1, v2)
    v5 = revision(v0, v4, v3)
    return v4, v5


def apply_ProjectDocument(v0, v1, v2, v3):
    if type(v0) is not str or type(v1) is not str or type(v2) is not int or type(v3) is not int:
        raise TypeError("binding port type mismatch")
    if v2 < 0:
        raise ValueError("negative Index")
    v4 = revision(v1, v0, v3)
    return v0, v2, v4


def apply_RecordHistory(v0, v1, v2, v3, v4, v5, v6, v7):
    if type(v0) is not str or type(v1) is not str or type(v2) is not tuple or type(v3) is not tuple or type(v4) is not int or type(v5) is not int or type(v6) is not int or type(v7) is not int:
        raise TypeError("binding port type mismatch")
    v8 = match(v0, v5, v6)
    v9 = revision(v8, v1, v6)
    v10 = match(v1, v9, v7)
    v11, v12 = journal_record(v8, v10, v2, v3, v4)
    return v11, v12, v9


def apply_RedoHistory(v0, v1, v2, v3, v4, v5):
    if type(v0) is not tuple or type(v1) is not tuple or type(v2) is not int or type(v3) is not str or type(v4) is not int or type(v5) is not int:
        raise TypeError("binding port type mismatch")
    v6, v7, v8, v9 = journal_transfer(v0, v1, v2)
    v10 = match(v9, v4, v5)
    v11 = match(v10, v8, v3)
    v12 = revision(v3, v11, v5)
    return v6, v7, v11, v12


def apply_ReplaceDocument(v0, v1, v2):
    if type(v0) is not str or type(v1) is not str or type(v2) is not int:
        raise TypeError("binding port type mismatch")
    v3 = revision(v0, v1, v2)
    return v1, v3


def apply_ReplaceLiteral(v0, v1, v2, v3):
    if type(v0) is not str or type(v1) is not str or type(v2) is not str or type(v3) is not int:
        raise TypeError("binding port type mismatch")
    v4, v5 = literal_replace(v0, v1, v2, v3)
    return v4, v5


def apply_ResetHistory(v0):
    if type(v0) is not int:
        raise TypeError("binding port type mismatch")
    if v0 < 0:
        raise ValueError("negative Index")
    v1 = ()
    v2 = ()
    return v1, v2, v0


def apply_SelectAll(v0):
    if type(v0) is not str:
        raise TypeError("binding port type mismatch")
    v1 = 0
    v2 = extent(v0)
    return v1, v2


def apply_SelectRange(v0, v1, v2):
    if type(v0) is not str or type(v1) is not int or type(v2) is not int:
        raise TypeError("binding port type mismatch")
    v3 = span(v0, v1, v2)
    return v3


def apply_UndoHistory(v0, v1, v2, v3, v4, v5):
    if type(v0) is not tuple or type(v1) is not tuple or type(v2) is not int or type(v3) is not str or type(v4) is not int or type(v5) is not int:
        raise TypeError("binding port type mismatch")
    v6, v7, v8, v9 = journal_transfer(v0, v1, v2)
    v10 = match(v8, v4, v5)
    v11 = match(v10, v9, v3)
    v12 = revision(v3, v11, v5)
    return v6, v7, v11, v12
