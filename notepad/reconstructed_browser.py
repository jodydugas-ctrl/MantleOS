"""Virtual browser adapter over compiled bindings. The reference interpreter is never loaded."""
from pathlib import Path
import json
from hashlib import sha256
from reconstruct_editor import ReconstructedEditor, VirtualHost, Range, ReplaceResult
from mantleos37.TheCompiler import parse_anchor

ROOT=Path(__file__).resolve().parent
def data(name):
    return json.loads((ROOT/name).read_text(encoding="utf-8"))

FACE=data('BrowserFace.json')

def virtual_path(path):
    if type(path) is not str or len(path)<2 or not path.startswith('/') or '\0' in path or '..' in path.split('/'):
        raise ValueError('Virtual file path must be absolute without parent traversal')
    return path

class BrowserHost(VirtualHost):
    # Virtual paths are labels. No parent directories or OS access.
    path=staticmethod(virtual_path)
    def parent_exists(self,path): return True
    def write(self,path,content):
        self.files[path]=content
        self.calls.append(('write',path))
        return path

class BrowserMachine:
    def __init__(self,text=''):
        self.host=BrowserHost()
        self.files=self.host.files
        self.editor=ReconstructedEditor(ROOT,ROOT/'elements',ROOT/'mantleos37',parse_anchor,self.host)
        self.editor.text=self.editor.baseline=text
        self.contract=data('LOGICAL-CONTRACT.json')
        self.economy=data('GATE-ECONOMY.json')
        self.rules={r['action']:r for r in self.contract['gate_conditions'] if r['phase']=='RUNTIME'}
        self.gates={a:[g['id'] for g in self.economy['gate_families'] if a in g['actions']] for a in self.rules}
        if set(self.rules)!=set(self.editor.commands) or not all(self.gates.values()):
            raise ValueError('incomplete gate coverage')
        self.last_packet=None

    @property
    def baseline(self):return self.editor.baseline

    def state(self):
        e=self.editor
        return dict(text=e.text,revision=e.revision,dirty=e.snapshot().dirty,
                    undo_count=len(e.undo),redo_count=len(e.redo),path=e.path,
                    clipboard=self.host.clipboard,virtual_file_count=len(self.files))

    def logical_state(self):
        e=self.editor
        return dict(text=e.text,clean_baseline=e.baseline,revision=e.revision,
            undo_stack=list(map(list,e.undo)),redo_stack=list(map(list,e.redo)),
            history_expected_revision=e.expected,history_limit=e.limit,active_path=e.path,
            expected_digest=e.hash,virtual_clipboard=self.host.clipboard,
            virtual_files={p:dict(bytes_hex=b.hex(),sha256=sha256(b).hexdigest()) for p,b in self.files.items()},
            simulated_effect_failures=[])

    def send(self,action,payload=None):
        key=action if type(action) is str else None
        rule=self.rules.get(key)
        gates=self.gates.get(key,[])
        self.last_packet=dict(contract_schema=self.contract['schema'],gate_economy_schema=self.economy['schema'],
            known_state_before=self.logical_state(),stimulus=dict(action=action,payload=payload),
            action_clause=rule,gate_families=gates,host_profile=FACE['host_profile'])
        route=self.editor.route.evaluate(key if rule else 'unsupported','clean','no')[0]
        trace=dict(received_by='BH-EDITOR-INPUT',authorized_by='WH-COMMAND-GUARD',
                   action_clause=rule['gate_id'] if rule else None,gate_families=gates,
                   native_route=route,native_profile=FACE['native_profile'])
        try:
            result=self.editor.dispatch(action,payload)
        except ValueError as exc:
            trace['effect_scope']='NO_EXTERNAL_EFFECT'
            reason=FACE['errors'].get(str(exc),str(exc))
            if route=='files' and action in ('new','open') and self.editor.snapshot().dirty and isinstance(payload,dict) and payload.get('discard') is False:
                reason=FACE['errors']['discard']
            return dict(outcome='REJECTED_BY_GATE',reason=reason,trace=trace,state=self.state())
        trace.update(participants=rule['participants'],external_effects=rule['external_effects'],effect_scope='VIRTUAL_IN_MEMORY_ONLY')
        view={'kind':'snapshot'}
        if result is None:view={'kind':'none'}
        if isinstance(result,Range):
            view=dict(kind=FACE['range_results'][key],selection=[result.start,result.end])
        if isinstance(result,ReplaceResult):view=dict(kind='replace',count=result.count)
        return dict(outcome='PREDICTED_FROM_ANCHORS',result=view,state=self.state(),trace=trace)

    def reasoning_prompt(self):
        if self.last_packet is None:raise ValueError('Send an action first')
        parts=[FACE['prompt']]
        for title,key in FACE['sections']:
            value=self.contract[key] if key else self.last_packet
            parts.append(title+'\n'+json.dumps(value,ensure_ascii=False,indent=2))
        return '\n\n'.join(parts)+'\n'
