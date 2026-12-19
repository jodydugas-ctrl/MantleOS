"""Produce proposed Gate-family projection from unchanged 19 condition clauses."""
from pathlib import Path
import json
root=Path(__file__).resolve().parent
original=json.loads((root/'LOGICAL-CONTRACT.json').read_text())
by_action={x['action']:x['gate_id'] for x in original['gate_conditions'] if x['phase']=='RUNTIME'}
def fam(identifier,purpose,actions,primary,participants,must_not):
    return {'id':identifier,'purpose':purpose,'actions':actions,'clauses':primary,
            'participants':participants,'must_not':must_not}
all_actions=list(original['conformance']['expected_actions'])
families=[
 fam('G-ADMISSION','Admit exactly declared commands and payloads, no mutation before authorization.',all_actions,
     [by_action[x] for x in ('read','select-all')],['BH-EDITOR-INPUT','WH-COMMAND-GUARD'],
     'Unknown/invalid inputs cannot change authoritative state or claim effects.'),
 fam('G-COMMIT','Only the authoritative document owner may commit text; preserve no-op and revision rules.',
     ['edit','insert','delete','cut','paste','replace-one','replace-all','undo','redo'],
     [by_action[x] for x in ('edit','insert','delete')],
     ['N-DOCUMENT','N-EDIT-HISTORY','WH-COMMAND-GUARD'],
     'One user command cannot create multiple document revisions except an explicitly multi-command stimulus sequence.'),
 fam('G-HISTORY','Undo/redo and editing history must remain bound to the document revision.',
     ['edit','insert','delete','undo','redo','cut','paste','replace-one','replace-all','new','open'],
     [by_action[x] for x in ('undo','redo')],
     ['N-EDIT-HISTORY','N-DOCUMENT','WH-COMMAND-GUARD'],
     'Do not replay stale history, retain redo after a new effective edit, or clear history when saving.'),
 fam('G-SESSION','User confirmation and baseline/file-session lifecycle are coherent.',
     ['new','open','save','save-as'], [by_action['new']],
     ['N-FILE-SESSION','N-DOCUMENT','N-EDIT-HISTORY','WH-COMMAND-GUARD'],
     'Do not discard dirty text without confirmation or treat a failed save as clean.'),
 fam('G-FILE-EFFECT','File path, conflict, read/decode, and verified virtual host operations.',
     ['open','save','save-as'], [by_action[x] for x in ('open','save','save-as')],
     ['N-FILE-SESSION','WH-COMMAND-GUARD'],
     'Never claim an external host read/write without observed success; virtual writes are not real saves.'),
 fam('G-CLIPBOARD-EFFECT','Atomic selection/clipboard read/write semantics and callback ordering.',
     ['copy','cut','paste'],[by_action[x] for x in ('copy','cut','paste')],
     ['N-CLIPBOARD-SELECTION','N-DOCUMENT','N-EDIT-HISTORY','WH-COMMAND-GUARD'],
     'Do not modify text when a required clipboard operation fails.'),
 fam('G-SEARCH','Literal selection, find and replace semantics including Unicode and one-undo replace-all.',
     ['find','replace-one','replace-all'],[by_action[x] for x in ('find','replace-one','replace-all')],
     ['N-SEARCH-REPLACE','N-DOCUMENT','N-EDIT-HISTORY','WH-COMMAND-GUARD'],
     'Do not mutate document state for a find or miscount replacements.'),
 fam('G-UI-PROJECTION','Presentation reflects document snapshots but owns no authoritative document text.',
     all_actions,['G-UI-01'],['N-EDITOR-SURFACE','BH-EDITOR-INPUT','WH-COMMAND-GUARD','N-DOCUMENT'],
     'Never treat a UI buffer or unsaved display draft as authoritative committed state.'),
 fam('G-BUILD-CONFORMANCE','Offline preservation and test evidence precede candidate readiness.',
     [],['G-BUILD-01'],[a['id'] for a in original['anchors']],
     'Structural validation or a skipped suite never by itself establishes full runtime correctness.'),
]
result={
 'schema':'notepad.gate-economy/1','status':'PROPOSED_PROJECT_PROJECTION_NOT_KPP_CANONICAL',
 'source_contract':'LOGICAL-CONTRACT.json','source_condition_count':len(original['gate_conditions']),
 'anchor_count':9,'gate_family_count':len(families),
 'economy_rule':'Use the fewest independently necessary AnchorApplications AND GateConditions to cover all required variables, states, transitions, consequences, effects, failures, observable outputs and preservation truths. Before creating an additional Anchor or Gate, reconfigure and test the complete existing set for coverage and conflicts; do not reduce count by hiding distinct truth inside untestable prose.',
 'immutable_source_rule_note':'This project extension does NOT rewrite the source-pinned N-RULE-ECONOMY singularity in KPP/MantleOS; replacing it requires a separately reviewed, versioned canonical source change.',
 'relationship':'Nine reusable gate families are proposed groupings of the 19 existing condition clauses; all original IDs remain traceable and all conditions remain binding. An action can involve multiple gate families. The nine family count is a candidate, not mathematical proof of minimality.',
 'gate_families':families}
(root/'GATE-ECONOMY.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('anchors',9,'families',len(families),'source clauses',len(original['gate_conditions']))
