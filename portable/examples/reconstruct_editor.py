"""Qualification-only headless reconstruction, not the production owner or UI.

Inputs are trusted declarations and an explicitly bound host.
Source files are read only to load declarations.
"""
from dataclasses import dataclass
from functools import partial
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
from types import SimpleNamespace
from elements.binding import compile_bundle
from elements.plan import Operation, execute_plan


@dataclass(frozen=True)
class DocumentSnapshot:
    text: str
    revision: int
    dirty: bool


@dataclass(frozen=True)
class Range:
    start: int
    end: int


@dataclass(frozen=True)
class ReplaceResult:
    snapshot: DocumentSnapshot
    count: int


def require(condition):
    if not condition:
        raise ValueError('condition refused')


def digest(data):
    return sha256(data).hexdigest()


class VirtualHost:
    """Explicit regular-file byte map and clipboard; no OS I/O."""
    def __init__(self, files=None, directories=('/',), clipboard=''):
        self.files = dict(files or {})
        self.directories = set(directories)
        self.clipboard = clipboard
        self.calls = []

    def path(self, name):
        require(type(name) is str and name.startswith('/') and '\0' not in name)
        path = str(PurePosixPath(name))
        require('..' not in PurePosixPath(path).parts and path not in self.directories)
        return path

    def kind(self, path):
        return "regular" if path in self.files else "other" if path in self.directories else "missing"

    def parent_exists(self, path):
        return str(PurePosixPath(path).parent) in self.directories

    def readback(self, path, size):
        return self.read(path)[:size+1]

    def read(self, path):
        require(path in self.files)
        self.calls.append(('read', path))
        return self.files[path]

    def write(self, path, data):
        require(str(PurePosixPath(path).parent) in self.directories)
        self.files[path] = data
        self.calls.append(('write', path))
        return path

    def copy(self, text):
        self.clipboard = text
        self.calls.append(('clipboard-write', text))

    def paste(self):
        self.calls.append(('clipboard-read',))
        return self.clipboard


@dataclass(frozen=True, eq=False)
class Binding:
    """Trusted identity reference, never a name supplied by a command."""
    role: str
    document: object
    history: object = None


class ReconstructedEditor:
    """Serialized fixture. Hosts bind optional owners before dispatch."""
    def __init__(self, declarations, bindings, policies, parse_anchor, host, limit=100, *,
                 history=True, roles=('files', 'clipboard', 'search')):
        require(type(limit) is int and limit > 0 and type(history) is bool)
        self.document = object()
        self.history = Binding('history', self.document) if history else None
        self.owners = {role: Binding(role, self.document, self.history) for role in roles}
        require(set(self.owners) <= {'files', 'clipboard', 'search'})
        def load(name, field):
            return json.loads((declarations / name).read_text())[field]
        self.commands = load('EditorCommands.json', 'commands')
        self.file_plans = load('FilePlans.json', 'plans')
        self.state_plans = load('StatePlans.json', 'plans')
        # Only trusted compiler output is executed, never arbitrary plan text.
        ns = {}
        names = ('ConfirmDocument ConfirmHandoff ConfirmSelectedMatch ConfirmWrite DeleteDocument '
                 'EditDocument FindLiteral InsertDocument ProjectDocument RecordHistory RedoHistory '
                 'ReplaceDocument ReplaceLiteral ResetHistory SelectAll SelectRange UndoHistory').split()
        code = compile_bundle([(bindings / (name + '.anchor')).read_text() for name in names])
        self.binding_sha256 = digest(code.encode())
        exec(code, ns)
        self.b = SimpleNamespace(**{k[6:]: v for k,v in ns.items() if k.startswith('apply_')})
        self.route, self.write_policy = [parse_anchor((policies / name).read_text()) for name in
                                          ('NotepadCommandRoute.anchor', 'FileWritePolicy.anchor')]
        self.host, self.limit = host, limit
        self.text = self.baseline = ''
        self.revision = self.expected = 0
        self.undo = self.redo = ()
        self.path = self.hash = None

    def snapshot(self):
        t,r,d = self.b.ProjectDocument(self.text,self.baseline,self.revision,0)
        return DocumentSnapshot(t,r,bool(d))

    def state(self):
        return (self.snapshot(), self.baseline, self.undo, self.redo, self.expected, self.path, self.hash)

    def current(self):
        if self.history is not None:
            require(type(self.history) is Binding and self.history.role == 'history')
            require(self.history.document is self.document and self.expected == self.revision)

    def apply(self, proposal, clean=False):
        def project(p, baseline):
            t,r,d = self.b.ProjectDocument(p[0],baseline,p[1],0)
            return DocumentSnapshot(t,r,bool(d))
        def record(before, after):
            self.current()
            if self.history is None:
                return None
            return self.b.RecordHistory(before.text,after.text,self.undo,self.redo,self.limit,self.expected,before.revision,after.revision)
        def commit(after, baseline, journal):
            self.text,self.revision,self.baseline = after.text,after.revision,baseline
            if journal is not None:
                self.undo,self.redo,self.expected = journal
            return after
        ops = {'snapshot':Operation(self.snapshot), 'text':Operation(lambda p:p[0]),
               'project':Operation(project),'commit':Operation(commit,('commit',))}
        values = {'proposal':proposal}
        if clean:
            ops['reset'] = Operation(lambda after:self.b.ResetHistory(after.revision))
        else:
            values['baseline'] = self.baseline
            ops['record'] = Operation(record)
        return execute_plan(self.state_plans['clean' if clean else 'edit'],values,ops,{'commit'},(DocumentSnapshot,))

    def restore(self, redo):
        self.current()
        def transfer(current):
            fn = self.b.RedoHistory if redo else self.b.UndoHistory
            return fn(*( (self.redo,self.undo) if redo else (self.undo,self.redo)),self.limit,current.text,self.expected,current.revision)
        def commit(proposal):
            remaining,moved,t,r = proposal
            self.text,self.revision,self.expected = t,r,r
            self.undo,self.redo = (moved,remaining) if redo else (remaining,moved)
            return self.snapshot()
        return execute_plan(self.state_plans['restore'],{}, {'snapshot':Operation(self.snapshot),
            'transfer':Operation(transfer),'commit':Operation(commit,('commit',))},{'commit'},(DocumentSnapshot,))

    def association(self):
        return (self.path or '',self.hash or '')

    def context(self, before):
        return (*self.association(),str(before.dirty))

    def handoff(self, proposed, before, captured, current):
        self.current()
        return self.b.ConfirmHandoff(proposed,before.revision,self.revision,captured,current)

    def file(self, name, **values):
        self.current()
        def load(text):
            return self.apply(self.b.ReplaceDocument(self.text,text,self.revision),True)
        def associate(saved,path,hash):
            self.path,self.hash = path,hash
            return saved
        def authorize(path,overwrite,captured):
            kind = self.host.kind(path)
            decision,_ = self.write_policy.evaluate(kind,'yes' if overwrite else 'no','yes' if path == captured[0] and captured[1] else 'no')
            if decision == 'digest':
                require(digest(self.host.read(path)) == captured[1])
            else:
                if decision != 'allow':
                    raise ValueError(decision)
            require(self.host.parent_exists(path))
            return path
        def acknowledge(before):
            self.baseline = self.b.ConfirmDocument(self.text,before.revision,self.revision)
            return self.snapshot()
        spec = self.file_plans[name]
        ops = {'snapshot':Operation(self.snapshot),'context':Operation(self.context),
               'read':Operation(self.host.read,('file-read',),'file-read-returned'),
               'decode':Operation(lambda data:data.decode('utf-8')),'digest':Operation(digest),
               'confirm-open':Operation(lambda t,b,c:self.handoff(t,b,c,self.context(self.snapshot()))),
               'load-clean':Operation(load,('document-clean','history-reset')),
               'associate':Operation(associate,('file-association-clear' if name=='new' else 'file-association',)),
               'association':Operation(self.association),'encode':Operation(lambda b:b.text.encode('utf-8')),
               'authorize-write':Operation(authorize),'replace':Operation(self.host.write,('file-write',),'file-replace-returned'),
               'readback':Operation(lambda p,d:digest(self.host.readback(p,len(d)))),
               'confirm-write':Operation(lambda p,d,o,c:self.b.ConfirmWrite(p,digest(d),o,c,self.association())),
               'acknowledge':Operation(acknowledge,('document-baseline',)),
               'associate-pair':Operation(lambda saved,pair:associate(saved,*pair),('file-association',))}
        grants={'new':{'document-clean','history-reset','file-association-clear'},
                'open':{'file-read','document-clean','history-reset','file-association'},
                'write':{'file-write','document-baseline','file-association'}}[name]
        require(set(spec['grants'])==grants)
        return execute_plan(spec['plan'],values,ops,grants,(DocumentSnapshot,))

    def dispatch(self, action, payload=None):
        require(type(action) is str and action in self.commands)
        c = self.commands[action]
        route,_ = self.route.evaluate(action,'clean','no')
        require(route==c['route'])
        schema=c['payload']
        def check(value,kind):
            require(type(value) is {'Text':str,'Path':str,'Index':int,'Bool':bool}[kind] and (kind!='Index' or value>=0))
        if schema is None: require(payload is None)
        elif type(schema) is str: check(payload,schema)
        else:
            require(type(payload) is dict and payload.keys()==schema.keys())
            for k,v in schema.items(): check(payload[k],v)
        require(self.document is not None)
        require(self.history is None or (type(self.history) is Binding and self.history.role == 'history'))
        mode = c['history']
        require(mode in ('unused', 'optional', 'required'))
        if mode == 'required' or route != 'document':
            require(self.history is not None)
        if mode != 'unused' or route != 'document':
            self.current()
        if route in ('files', 'clipboard', 'search'):
            binding = self.owners.get(route)
            require(type(binding) is Binding and binding.role == route)
            require(binding.document is self.document and binding.history is self.history)
        def edit(fn,*args):
            return self.apply(fn(self.text,*args,self.revision))
        def selection(before,start,end,nonempty=False):
            self.b.SelectRange(before.text,start,end)
            require(not nonempty or start!=end)
            return Range(start,end)
        def selected(before,q,start,end,case):
            require(start<end)
            t=self.b.SelectRange(before.text,start,end)
            a,b=self.b.FindLiteral(t,q,0,int(case),0,0)
            try: self.b.ConfirmSelectedMatch(t,a,b)
            except ValueError: return False
            return True
        def find(before,q,start,case,wrap,back):
            a,b=self.b.FindLiteral(before.text,q,start,int(case),int(wrap),int(back))
            return Range(a,b) if a!=b else None
        def save():
            require(self.path is not None)
            return self.file('write',path=self.path,overwrite=True)
        def paste():
            t=self.host.paste()
            require(type(t) is str)
            return t
        def clip_handoff(t,b):
            now=self.snapshot()
            return self.handoff(t,b,(b.text,str(b.dirty)),(now.text,str(now.dirty)))
        def optional(fn): return Operation(partial(edit,fn),('document','history-if-bound'))
        def required(fn): return Operation(partial(edit,fn),('document','history'))
        groups = {
            'document':{'replace-optional':optional(self.b.ReplaceDocument),'insert-optional':optional(self.b.InsertDocument),'delete-optional':optional(self.b.DeleteDocument)},
            'history':{'undo':Operation(partial(self.restore,False),('document','history')),'redo':Operation(partial(self.restore,True),('document','history'))},
            'files':{'discard':Operation(lambda b,d:require(self.route.evaluate(action,'dirty' if b.dirty else 'clean','yes' if d else 'no')[0]=='files')),
                'path':Operation(self.host.path),'new':Operation(lambda:self.file('new',empty='',none=None),('document-clean','history-reset','file-association-clear')),
                'open':Operation(lambda p:self.file('open',path=p),('document-clean','history-reset','file-association','file-read'),'file-read-returned'),
                'save':Operation(save,('document-baseline','file-association','file-write'),'file-replace-returned'),
                'save-as':Operation(lambda p,o:self.file('write',path=p,overwrite=o),('document-baseline','file-association','file-write'),'file-replace-returned')},
            'clipboard':{'range':Operation(selection),'nonempty-range':Operation(partial(selection,nonempty=True)),
                'select-all':Operation(lambda b:Range(*self.b.SelectAll(b.text))),
                'clipboard-read':Operation(paste,('clipboard-read',),'clipboard-read-returned'),
                'clipboard-write':Operation(lambda b,r:self.host.copy(self.b.SelectRange(b.text,r.start,r.end)),('clipboard-write',),'clipboard-write-returned'),
                'handoff':Operation(clip_handoff),'delete-required':required(self.b.DeleteDocument),'replace-range':required(self.b.EditDocument)},
            'search':{'find':Operation(find),'selected-match':Operation(selected),'require-match':Operation(require),
                'replace-all':Operation(lambda b,q,r,c:self.b.ReplaceLiteral(b.text,q,r,int(c))),
                'first':Operation(lambda p:p[0]),'second':Operation(lambda p:p[1]),'replace-range':required(self.b.EditDocument),
                'replace-required':required(self.b.ReplaceDocument),'replace-result':Operation(ReplaceResult)}}
        ops={'snapshot':Operation(self.snapshot),'history-current':Operation(self.current),**groups[route]}
        values={'empty':'','one':1,'payload':payload}
        if type(payload) is dict: values.update(payload)
        grants=set(c['commit'])|({c['effect']} if c['effect'] else set())
        types={'DocumentSnapshot':(DocumentSnapshot,),'SelectionRange':(Range,),'MatchRange|null':(Range,type(None)),'ReplaceResult':(ReplaceResult,)}
        return execute_plan(c['plan'],values,ops,grants,types[c['result']])
