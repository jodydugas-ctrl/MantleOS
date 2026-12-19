// Browser transport and DOM bindings. The server authorizes every command.
const el = id => document.getElementById(id);
const editor = el('editor');
let state, draft = false, busy = false;
const success = 'PREDICTED_FROM_ANCHORS';
function status(message) { el('docstatus').textContent = message; }
async function api(route, body) {
  const options = body === undefined ? {} : {
    method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)
  };
  const response = await fetch('/api/'+route,options);
  const result = await response.json();
  if (!response.ok) throw new Error(result.error);
  return result;
}
function render(next) {
  state = next;
  draft = false;
  if (editor.value !== state.text) editor.value = state.text;
  el('filename').textContent = state.path || 'Untitled · virtual';
  el('dirty').textContent = state.dirty ? 'Unsaved' : 'Saved (virtual)';
  el('dirty').classList.toggle('unsaved',state.dirty);
  el('counts').textContent = 'Rev '+state.revision+' · '+state.undo_count+' undo / '+state.redo_count+' redo';
}
async function send(route,name,payload) {
  const reply = await api(route,{[route==='event'?'event':'action']:name,payload});
  if (reply.outcome===success || !draft) render(reply.state);
  const trace = el('trace');
  trace.classList.toggle('error',reply.outcome!==success);
  trace.textContent = 'STIMULUS: '+name+'\nOUTCOME: '+reply.outcome+'\n'+
    (reply.reason || JSON.stringify(reply.result))+'\n'+JSON.stringify(reply.trace,null,2)+
    '\nDOCUMENT: '+JSON.stringify(reply.state.text)+'\nREVISION: '+reply.state.revision+' · DIRTY: '+reply.state.dirty;
  status(reply.reason || reply.outcome);
  if (reply.result?.selection) {
    const chars = Array.from(editor.value);
    editor.focus();
    editor.setSelectionRange(...reply.result.selection.map(i=>chars.slice(0,i).join('').length));
  }
  return reply;
}
function collect(key) {
  if (!key) return null;
  const pos = i=>Array.from(editor.value.slice(0,i)).length;
  const values = {$dirty:state.dirty,$start:pos(editor.selectionStart),$end:pos(editor.selectionEnd),
    $query:el('query').value,$case:el('matchcase').checked,$replacement:el('replacement').value};
  return Object.fromEntries(Object.entries(face.payloads[key]).map(([k,v])=>[k,Object.hasOwn(values,v)?values[v]:v]));
}
async function perform([kind,name,key],file) {
  if (busy) return;
  busy = true;
  editor.readOnly = true;
  try {
    if (kind==='init') {
      render((await api('state')).state);
      status('Ready · virtual file/clipboard effects only');
      return;
    }
    if (kind==='reset') {
      if (!confirm(face.confirm.reset)) return;
      render((await api('reset',{})).state);
      el('trace').textContent='Reset complete · no user file changed.';
      el('packetview').value='';
      status('Reset virtual session');
      return;
    }
    if (kind==='packet') {
      const {prompt:packet} = await api('packet');
      el('packetview').value=packet;
      try { await navigator.clipboard.writeText(packet); status('Copied the last stimulus packet.'); }
      catch { status('Select the displayed packet to copy it manually.'); }
      return;
    }
    if (draft) {
      const range=[editor.selectionStart,editor.selectionEnd];
      if ((await send('command',face.draft_action,editor.value)).outcome!==success) return;
      editor.setSelectionRange(...range);
    }
    if (kind==='pick') { el('filepicker').click(); return; }
    if (kind==='upload') {
      const text=new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(await file.arrayBuffer());
      const path=face.upload_prefix+file.name.replace(/[^\w.() -]/g,'_');
      const discard=state.dirty;
      if (discard && !confirm(face.confirm.discard)) return;
      await api('seed-file',{path,text});
      await send('command',face.upload_action,{path,discard});
      return;
    }
    if (kind==='download') {
      const a=document.createElement('a');
      a.href=URL.createObjectURL(new Blob([state.text],{type:'text/plain;charset=utf-8'}));
      a.download=state.path?.split('/').pop() || 'anchor-notepad.txt';
      a.click();
      setTimeout(()=>URL.revokeObjectURL(a.href),3000);
      status('Browser download requested · disk save not verified');
      return;
    }
    if (kind==='name') {
      const path=prompt('Choose a virtual filename',face.suggestion);
      if (path===null) return;
      const reply=await send('command',name,{path,overwrite:false});
      if (reply.outcome==='REJECTED_BY_GATE' && reply.reason===face.errors['reject-overwrite'] &&
          confirm(face.confirm.overwrite)) await send('command',name,{path,overwrite:true});
      return;
    }
    if (key==='discard' && state.dirty && !confirm(face.confirm.discard)) return;
    await send(kind,name,collect(key));
  } catch(error) { status('Shell error: '+error.message); }
  finally { busy=false; editor.readOnly=false; }
}
for (const [id,spec] of Object.entries(face.controls)) el(id).onclick=()=>perform(spec);
el('filepicker').onchange=event=>{
  const file=event.target.files[0];
  event.target.value='';
  if (file) perform(['upload'],file);
};
editor.oninput=()=>{
  draft=true;
  el('dirty').textContent='Draft (not yet committed)';
  el('dirty').classList.add('unsaved');
  status('Editing local display draft · commits on next command');
};
editor.onkeydown=e=>{
  const spec=face.shortcuts[(e.shiftKey?'shift-':'')+e.key.toLowerCase()];
  if (spec && (e.ctrlKey||e.metaKey)) { e.preventDefault(); perform(spec); }
};
perform(['init']);
