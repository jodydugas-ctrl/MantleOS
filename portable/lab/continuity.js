// The experiment's only link to the reference trace is the final audit.
const trials = report.continuity.scenarios;
const namesByTrial = {
  Parity: "Running parity",
  Remember: "Remember first high",
  Rhythm: "Autonomous rhythm",
  CountFour: "Count four across gaps",
  Fourth: "Fourth consecutive high",
  Inbox: "Inbox · trailing 100",
  Echo: "Echo · one tick",
  LongReset: "Nine-tick recovery"
};
for (const [id,label] of Object.entries(namesByTrial)) {
  $("scenario").add(new Option(label,id));
}

function recoveryPlan(machine) {
  const paths = new Map([[0,""]]);
  for (const [i,path] of paths) {
    machine[i].forEach(([,next],x)=>{
      if (!paths.has(next)) paths.set(next,path+x);
    });
  }
  const start = machine.map((_,i)=>i);
  const queue = [[start,""]];
  const seen = new Set([start.join()]);
  let best = queue[0];
  for (const pair of queue) {
    const [set,word] = pair;
    if (set.length < best[0].length) best = pair;
    if (best[0].length === 1) break;
    for (const x of [0,1]) {
      const after = [...new Set(set.map(i=>machine[i][x][1]))].sort();
      if (!seen.has(after.join())) {
        seen.add(after.join());
        queue.push([after,word+x]);
      }
    }
  }
  return {paths,rank:best[0].length,word:best[1]};
}

function compareFrom(machine, design, start, register) {
  const queue = [[start,register]];
  const seen = new Set();
  for (const [s,q] of queue) {
    if (seen.has(s+":"+q)) continue;
    seen.add(s+":"+q);
    for (const x of [0,1]) {
      const [expected,next] = machine[s][x];
      const [actual,after] = step(design,q,x,1);
      if (expected !== actual) throw new Error("Recovery failed the Anchor check");
      queue.push([next,after]);
    }
  }
}

function recoverTrace(machine,design,word,signal,fault,shield="legacy") {
  if (shield==="legacy" && fault==="triple") throw Error("Three flips exceed the legacy guarantee");
  const scheme=portfolio.codebooks[machine.length][shield==="observe"?"legacy":shield];
  const book=scheme.words;
  const plan = recoveryPlan(machine);
  const values = Array(word.length).fill("?");
  const times = Array(word.length).fill(null);
  const notices = [];
  let q = 0;
  let possible = new Set([0]);
  let saved = shield==="observe"?null:book[0];
  let pending = [];
  function rebuild(state) {
    let restored = 0;
    for (const x of plan.paths.get(state)) restored = step(design,restored,+x,1)[1];
    compareFrom(machine,design,state,restored);
    return restored;
  }
  function restore(at) {
    const flips = {none:0,single:1,double:2,triple:3}[fault];
    const damaged = fault==="erase" || saved===null ? null :
      [...saved].map((b,i)=>i<flips ? 1-Number(b) : b).join("");
    let found = -1;
    if (!book[0]) found=0;
    else if (damaged!==null) {
      found = book.findIndex(code=>[...code].filter((b,i)=>damaged[i]!==b).length<=scheme.radius);
    }
    if (found<0) {
      notices.push("Tick "+at+" · "+(damaged===null?"Missing checkpoint.":"Damaged checkpoint rejected."));
      possible=new Set(machine.keys());
    } else {
      possible=new Set([found]);
      q=rebuild(found);
      const status=!book[0]?"No state needed.":book[found]===damaged?"Checkpoint verified.":flips+" flipped bit(s) corrected.";
      notices.push("Tick "+at+" · "+status);
    }
  }
  function accept(i,at) {
    const x=Number(word[i]);
    const transitions=[...possible].map(s=>machine[s][x]);
    const next=new Set(transitions.map(t=>t[1]));
    const answers=new Set(transitions.map(t=>t[0]));
    const target=next.values().next().value;
    if (q!==null) {
      const [y,after]=step(design,q,x,1);
      if (next.size!==1 || !answers.has(y)) throw new Error("Anchor conflict");
      compareFrom(machine,design,target,after);
      q=after;
    } else if (next.size===1) {
      for (const prior of possible) compareFrom(machine,design,prior,rebuild(prior));
      q=rebuild(target);
      notices.push("Tick "+at+" · Histories converged after input "+(i+1)+".");
    }
    possible=next;
    saved=possible.size===1 && shield!=="observe"?book[target]:null;
    if (answers.size===1 && q!==null) {
      values[i]=String(answers.values().next().value);
      times[i]=at;
    }
  }
  for (let i=0;i<word.length;i++) {
    if (signal[i]==="0") {
      q=null;
      possible.clear();
      pending.push(i);
      continue;
    }
    if (pending.length) {
      restore(i+1);
      for (const j of pending) accept(j,i+1);
      pending=[];
    }
    accept(i,i+1);
  }
  let raw=0, state=0, expected="", unprotected="";
  for (let i=0;i<word.length;i++) {
    const [y,s]=machine[state][+word[i]];
    const [z,r]=step(design,raw,+word[i],+signal[i]);
    expected+=y;
    unprotected+=z;
    state=s;
    raw=r;
  }
  const final=pending.length?"offline":q===null?"ambiguous":"verified";
  return {expected,unprotected,settled:values.join(""),times,notices,plan,final,bits:shield==="observe"?0:book[0].length};
}

let activeTrial, customTrial;
function resetTrial() {
  const id=$("scenario").value;
  if (id==="custom") activeTrial={...customTrial};
  else {
    const example=report.heart.comparisons[id];
    activeTrial={
      machine:example.rows, design:{...example.high.implementation,usesH:true},
      word:trials[id].none.input, signal:trials[id].none.signal
    };
  }
  renderRecovery();
}
function renderRecovery() {
  const {machine,design,word,signal}=activeTrial;
  const legacy=$("shield").value==="legacy";
  $("damage").querySelector('[value="triple"]').disabled=legacy;
  if(legacy && $("damage").value==="triple") $("damage").value="double";
  const result=recoverTrace(machine,design,word,signal,$("damage").value,$("shield").value);
  const {times,plan,expected,settled,unprotected}=result;
  const delayed=times.filter((t,i)=>t!==null && t>i+1).length;
  const held=times.filter(t=>t===null).length;
  const wrong=[...unprotected].filter((b,i)=>b!==expected[i]).length;
  const grid=$("sequence");
  grid.replaceChildren();
  grid.style.gridTemplateColumns="96px repeat("+word.length+",minmax(27px,1fr))";
  grid.style.minWidth=(96+31*word.length)+"px";
  function cell(text,style,field,index) {
    const el=document.createElement(field?"button":"span");
    el.textContent=text;
    el.className=style;
    if (field) {
      el.setAttribute("aria-label",(field==="word"?"Input":"Heart")+" tick "+(index+1)+", "+text);
      el.onclick=()=>{
        const bits=[...activeTrial[field]];
        bits[index]=text==="1"?"0":"1";
        activeTrial[field]=bits.join("");
        renderRecovery();
        grid.querySelectorAll("button")[index+(field==="signal"?word.length:0)].focus({preventScroll:true});
      };
    }
    grid.append(el);
  }
  cell("Tick","axis tick");
  for (let i=1;i<=word.length;i++) cell(i,"tick");
  for (const [label,bits,field] of [["Input",word,"word"],["Heart",signal,"signal"],
      ["Anchor",expected],["Unprotected",unprotected],["Recovered",settled]]) {
    cell(label,"axis");
    [...bits].forEach((b,i)=>{
      let style=field?"":"normal";
      if (field==="signal" && b==="0") style="drop";
      if (label==="Unprotected" && b!==expected[i]) style="lost";
      if (label==="Recovered") {
        if (b==="?") style="held";
        else if (b!==expected[i]) style="lost";
        else if (times[i]>i+1) style="replayed";
      }
      cell(b,style,field,i);
    });
  }
  $("resumeStatus").textContent={verified:"State verified",offline:"Heart offline",ambiguous:"State unknown"}[result.final];
  $("resultTitle").textContent=wrong+" raw mismatches · "+delayed+" delayed · "+held+" held";
  $("resultText").textContent=(result.notices.join(" ") || (held?"Waiting for the Heart to return.":"All inputs processed on time."))+
      " Protected state uses "+result.bits+" bits.";
  $("rankTitle").textContent=plan.rank===1?(plan.word?"Shortest sequence: "+plan.word:"One possible state"):"At least "+plan.rank+" states remain";
  $("rankText").textContent=plan.rank===1?"These rules can reach a known state from every prior state. Earlier answers still need their own evidence.":"No sequence of later inputs can resolve every possible history. Genesis holds uncertain answers.";
  $("timing").replaceChildren();
  times.forEach((t,i)=>{
    const tr=$("timing").insertRow();
    for(const v of [i+1,expected[i],settled[i],t??"Held"])tr.insertCell().textContent=v;
  });
}
$("scenario").onchange=resetTrial;
$("damage").onchange=renderRecovery;
$("shield").onchange=renderRecovery;
$("resetTrial").onclick=()=>{$("shield").value="legacy";$("damage").value="single";resetTrial()};
$("lostParity").onclick=()=>{$("scenario").value="Parity";$("damage").value="erase";resetTrial()};
$("recoverNine").onclick=()=>{$("scenario").value="LongReset";$("damage").value="erase";resetTrial()};
$("replayLog").onclick=()=>{
  $("deliveries").hidden=!$("deliveries").hidden;
  $("replayLog").textContent=$("deliveries").hidden?"Show delivery times":"Hide delivery times";
};
$("customRecovery").onclick=()=>{
  const word=$("word").value;
  if (!/^[01]{1,32}$/.test(word)){$("word").focus();return}
  const signal=[...word].map((_,i)=>drops.size?Number(!drops.has(i)):Number(i!==Math.min(3,word.length-1))).join("");
  customTrial={machine:minimalRows(),design:wireHeart(),word,signal};
  if (!$("scenario").querySelector('[value="custom"]'))$("scenario").add(new Option("Workbench rules · G + Heart","custom"));
  $("scenario").value="custom";
  resetTrial();
  view("continuity");
};
$("syncCount").textContent=format(report.continuity.ranks[1]);
$("neverCount").textContent=format(report.heart.families[2].total-report.continuity.ranks[1]);
resetTrial();
