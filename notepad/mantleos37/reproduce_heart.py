"""Reproduce local 3.7 admission and offline policy evaluation in a temporary NEST."""
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil, subprocess, sys, json
from compiled_route import evaluate_anchor
ROOT=Path(__file__).resolve().parent.parent
M=ROOT/'mantleos37'

def main():
    with TemporaryDirectory(prefix='notepad37-probe-') as tmp:
        nest=Path(tmp); (nest/'mantleos37').mkdir()
        for name in ('guard','document','history','files','clipboard','search','input'):
            shutil.copy2(ROOT/f'notepad_{name}.py',nest)
        shutil.copy2(ROOT/'EditorCommands.json',nest); shutil.copy2(ROOT/'FilePlans.json',nest); shutil.copy2(ROOT/'StatePlans.json',nest)
        for name in ('compiled_route.py','route_adapter.py','NotepadCommandRoute.anchor','reference-route.anchor','TheCompiler.py','FileWritePolicy.anchor'):
            shutil.copy2(M/name,nest/'mantleos37')
        shutil.copytree(ROOT/'elements',nest/'elements',ignore=shutil.ignore_patterns('__pycache__')); shutil.copy2(M/'Heart.py',nest); shutil.copy2(M/'host_probe.py',nest/'notepad_probe.py')
        (nest/'pyproject.toml').write_text('[project]\nname = "anchor-notepad-probe"\nversion = "0.1.0"\n[project.scripts]\nnotepad-probe = "notepad_probe:main"\n')
        base=[sys.executable,'-I',str(nest/'Heart.py'),'--nest',str(nest)]
        def run(*args):
            p=subprocess.run(base+list(args),cwd=nest,check=True,capture_output=True,text=True,timeout=60)
            return json.loads(p.stdout)
        installed=run('install')
        admitted=run('anchor-admit','--capability','notepad_command_route','--anchor-file','mantleos37/NotepadCommandRoute.anchor','--reference','mantleos37/reference-route.anchor','--strict-semantics','--auto-minimize','--falsifier','Notepad real guard refuses unknown actions and protects dirty documents','--falsifier-cmd=--verify-native-route','--expect-substr','NOTEPAD_NATIVE_ROUTE_PASS')
        offline=run('mind-state','--offline')
        results=[run('organ-eval','--capability','notepad_command_route','--args','new','dirty',choice) for choice in ('no','yes')]
        assert installed['ok'] and admitted['admitted'] and admitted['falsifier_verified'] and not offline['mind_online']
        assert [r['output'] for r in results]==['reject_discard','files'] and all(not r['mind_online'] and r['tokens_used']==0 for r in results)
        trace=json.loads((M/'evidence/observed-policy-trace.json').read_text())
        for step in trace: step['output']=evaluate_anchor(*step['inputs'])
        (nest/'trace.json').write_text(json.dumps(trace))
        valid=run('trace-validate','--capability','notepad_command_route','--trace-file','trace.json')
        assert valid['verdict']=='valid' and valid['source']=='admitted' and valid['steps_checked']==72
        trace[0]['output']='wrong'; (nest/'trace.json').write_text(json.dumps(trace))
        bad=subprocess.run(base+['trace-validate','--capability','notepad_command_route','--trace-file','trace.json'],cwd=nest,capture_output=True,text=True,timeout=60)
        drift=json.loads(bad.stdout)
        assert bad.returncode==1 and drift['verdict']=='drift_detected' and drift['first_mismatch']['tick']==1
        print(json.dumps({'trace':valid,'negative':drift,'admitted':True,'falsifier_verified':True,'MIND':'offline','results':results,'scope':'FINITE_POLICY_ONLY'},indent=2))
if __name__=='__main__':main()
