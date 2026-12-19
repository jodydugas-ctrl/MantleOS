// Counts are decimal strings in the embedded copy. Use integers for every decision.
(() => {
  const labels=["Observe","Detect","Repair 1","Repair 2","Repair 3"];
  const percent=(a,b)=> {
    const value=(Number(a)*100/Number(b)).toFixed(2);
    if(a<b && value==="100.00") return ">99.99%";
    if(a>0n && value==="0.00") return "<0.01%";
    return value+"%";
  };
  let plan;
  function refresh(){
    const budget=+$("budget").value, deadline=+$("deadline").value;
    const scale=1n<<BigInt(deadline);
    let plans=new Map([[0,{score:0n,path:"",used:0}]]);
    const stats=portfolio.items.map(item=>{
      const natural=BigInt(item.natural.recovered_words[deadline]);
      const scores=labels.map((_,i)=>BigInt(i)*scale+BigInt(4-i)*natural);
      const next=new Map();
      for(const p of plans.values()){
        item.candidates.forEach(({width},i)=>{
          const used=p.used+width;
          if(used>budget)return;
          const score=p.score+scores[i],path=p.path+i;
          const old=next.get(used);
          if(!old || score>old.score || (score===old.score && path<old.path))
            next.set(used,{score,path,used});
        });
      }
      plans=next;
      return {natural,scores};
    });
    const best=[...plans.values()].sort((a,b)=>a.score===b.score?a.used-b.used:a.score>b.score?-1:1)[0];
    const maximum=4n*scale*BigInt(stats.length);
    const baseline=plans.get(0).score;
    const selection=[];
    $("portfolio").replaceChildren();
    portfolio.items.forEach((item,k)=>{
      const i=+best.path[k],option=item.candidates[i];
      selection.push(option.shield);
      const row=$("portfolio").insertRow();
      for(const text of [item.anchor,percent(stats[k].natural,scale),item.natural.mean??"∞",
          labels[i],option.width,percent(stats[k].scores[i],4n*scale)]) row.insertCell().textContent=text;
      if(i)row.cells[3].className="protected";
      const button=document.createElement("button");
      button.textContent="Try";
      button.setAttribute("aria-label","Try "+item.anchor+" with "+labels[i]);
      button.onclick=()=>{
        $("scenario").value=item.anchor;
        $("shield").value=option.shield;
        $("damage").value="triple";
        resetTrial();
        view("continuity");
      };
      row.insertCell().append(button);
    });
    plan={budget,used:best.used,deadline,score:best.score,maximum,selection};
    $("score").textContent=percent(best.score,maximum);
    $("passiveScore").textContent=percent(baseline,maximum);
    $("scoreBar").style.width=Number(best.score)/Number(maximum)*100+"%";
    $("passiveBar").style.width=Number(baseline)/Number(maximum)*100+"%";
    $("bitCost").textContent=best.used+" / "+budget+" bits";
    $("until").textContent=deadline;
    $("fraction").textContent="Exact score "+best.score+" / "+maximum+". Without storage "+baseline+" / "+maximum+".";
  }
  $("budget").oninput=$("deadline").oninput=refresh;
  $("defaults").onclick=()=>{$("budget").value=24;$("deadline").value=16;refresh()};
  $("exportPlan").onclick=()=>{
    // Emit exact integer tokens even on browsers without JSON.rawJSON.
    const doc={...portfolio,allocation:plan,items:portfolio.items.map(item=>({
      ...item,natural:{...item.natural,recovered_words:item.natural.recovered_words.map(BigInt)}
    }))};
    const text=JSON.stringify(doc,(_,v)=>typeof v==="bigint"?"@integer:"+v:v)
      .replace(/"@integer:(\d+)"/g,"$1");
    const link=document.createElement("a");
    link.download="immunity-plan.json";
    link.href=URL.createObjectURL(new Blob([text],{type:"application/json"}));
    link.click();
    setTimeout(()=>URL.revokeObjectURL(link.href),2000);
  };
  const flips=new Set([0,1,2]);
  function inspect(focus){
    const key=$("layout").value, survey=portfolio.codebooks[4][key];
    const {words,radius,right,held,wrong,example,sunflowers}=survey;
    for(const bit of flips)if(bit>=survey.width)flips.delete(bit);
    $("bits").replaceChildren();
    const received=[...words[0]].map((b,i)=>{
      const on=flips.has(i);
      const button=document.createElement("button");
      button.textContent=on?1-Number(b):b;
      button.setAttribute("aria-label","Flip position "+(i+1));
      button.setAttribute("aria-pressed",on);
      button.disabled=!on && flips.size>=3;
      button.onclick=()=>{if(on)flips.delete(i);else flips.add(i);inspect(i)};
      $("bits").append(button);
      return button.textContent;
    });
    if(focus!==undefined)$("bits").children[focus].focus({preventScroll:true});
    const target=words.findIndex(w=>received.filter((b,i)=>b!==w[i]).length<=radius);
    $("decodeResult").className=target>0?"warn":"";
    $("decodeResult").textContent="Saved A · "+words[0]+" → "+(target<0?"Held for more evidence":target===0?"Correctly read A":"Wrongly accepted "+names[target]+" · "+words[target]);
    $("faultCounts").textContent=right+" correct · "+held+" held · "+wrong+" wrong";
    $("sharedCore").textContent=example?
      "The "+survey.failures.length+" distinct failing masks form "+sunflowers+" triples with a shared core. For example, "+example.masks.map(m=>"{"+m.join(", ")+"}").join(", ")+" each share exactly positions "+example.core.join(" and ")+"."
      :"No wrong decodes in this survey. A checkpoint within "+radius+" flip(s) is accepted. Any other tested damage is held.";
  }
  $("layout").onchange=()=>inspect();
  $("clearBits").onclick=()=>{flips.clear();inspect()};
  refresh();
  inspect();
})();
