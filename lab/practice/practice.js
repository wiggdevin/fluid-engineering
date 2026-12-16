"use strict";
const $=id=>document.getElementById(id);
function node(tag,text,cls) {
  const el=document.createElement(tag);
  if(text!==undefined)el.textContent=text;
  if(cls)el.className=cls;
  return el;
}
function action(name,fn,cls="soft"){
  const b=node("button",name,cls); b.onclick=fn; return b;
}
function details(title,text){
  const d=node("details");d.append(node("summary",title),node("p",text));return d;
}
const modes={change:"Request a change",bug:"Diagnose a problem",question:"Ask a question"};
const cues={
 change:[["Target","Could someone name the screen, service or model without looking at your screen?"],["Outcome","What should it do?"],["Trigger","When should that happen?"],["Boundary","What must stay the same?"],["Priority","Which part is required or optional?"],["Proof","How will you know it works?"]],
 bug:[["Location","Where do you see the problem?"],["Trigger","How do you reproduce it?"],["Observed","What happens now?"],["Expected","What should happen?"],["Scope","Investigate only, or make a fix?"],["Evidence","What result should come back?"]],
 question:[["Decision","What decision are you making?"],["Context","Which system or situation?"],["Question","What should the answer resolve?"],["Alternatives","What options should be compared?"],["Constraint","What matters most?"],["Evidence","What would support an answer?"]]
};
const recipes={
 change:[["Name the exact target","In the mobile card, let scrolling continue onto the page."],["Attach the condition","Only when the card reaches the top or bottom."],["Separate the option","Keep the header fixed. A fade is optional."],["Describe proof","Show both directions on a phone."]],
 bug:[["Locate the problem","In the editor, switch tabs during a save."],["Compare behaviors","The draft disappears. It should stay visible."],["Set the boundary","Investigate first. Leave the files unchanged."],["Ask for evidence","Show the steps and the first failing event."]],
 question:[["State the decision","I’m choosing a local model for voice editing."],["Compare options","How do the smaller and larger models compare?"],["Name a constraint","Meaning matters more to me than speed."],["Ask for evidence","Show both outputs on the same example."]]
};
const drills=[
 ["A saved filter currently resets on reload. Keep it selected after reload. This is required. Leave the sort order alone. Show the saved filter after two reloads.","Reopen a project after changing branches. The editor shows an old file. It should show the current one. Investigate only and send reproduction steps.","Choose whether to run the build locally or in CI. Compare both on the same branch. Time matters most. Ask for a measured recommendation."],
 ["When the speaker corrects a date, keep only the final date. Preserve the owner. Require the correction, but make punctuation optional. Show before and after.","A model drops the word ‘maybe’ on long notes. The suggestion should remain optional. Reproduce with the same input. Diagnose only and report the first failing stage.","Choose between a smaller model and a larger one for local dictation. Compare them on unseen notes. Preserve meaning first. Ask for side-by-side outputs."],
 ["When a sync is retried, require one record per purchase. Leave completed records unchanged. Show the count after two retries.","Searching a cold cache takes eight seconds. Warm searches take one. Reproduce on the same query. Aim for two seconds. Do not edit yet. Return a timing breakdown.","Choose between indexing and caching for a slow lookup. Keep the database schema fixed during the study. Compare measured latency and storage."],
 ["On a phone, the inner card must pass scrolling to the page at either edge. The header stays fixed. A fade is optional. Show both directions.","Opening the keyboard on a phone covers the Save button. It should remain visible. Reproduce on the form. Report only and include a screenshot.","Choose between tabs and a menu for mobile navigation. Which makes the most frequent task easier? Keep the existing labels and compare tap counts."]
];
const examples=[
 ["In the editor, restore the draft.","Do it when I reopen a tab.","Leave saved files alone. Sync is optional.","Reopen twice and show the text is still there."],
 ["Keep the speaker’s final request.","When I correct myself, use the replacement.","Keep the owner and the deadline unchanged.","Show the original and the edited request together."],
 ["Prevent duplicate purchase records.","When an import retries, update the existing row.","Never overwrite a completed purchase.","Run one import twice and compare the row count."],
 recipes.change.map(x=>x[1])
];
const levels=["No evidence marked","Starting point","Partial brief","Half specified","Mostly specified","One detail left","All six confirmed"];
const key="prompt-practice.scores.v1";
const note=$("note"), domain=$("domain"), intent=$("intent");
let step=0, first="",scenario=false, proofs=[{},{}], saved=false;
const words=s=>s.trim().split(/\s+/).filter(Boolean).length;
const count=()=>{$("count").textContent=words(note.value)+(words(note.value)===1?" word":" words")};
function choices(el,options){
  for(const [v,n] of options)el.add(new Option(n,v));
}
choices(domain,domains.map((n,i)=>[i,n]));
for(const id of ["category","historyDomain"]) choices($(id),[["all","All domains"],...domains.map((d,i)=>[i,d])]);
choices($("historyIntent"),[["all","All intentions"],...Object.entries(modes)]);
const levelsBox=$("scale");
levels.forEach((name,i)=>levelsBox.append(node("div",i+" / 6  ·  "+name)));
for(const [i,h] of [8,18,29,16,36,59,32,23,51,81,41,18,44,72,96,58,31,21,48,71,49,28,17,33,52,34,19,12,26,14,8].entries()){
  const bar=document.createElementNS("http://www.w3.org/2000/svg","rect");
  for(const [k,v] of Object.entries({x:i*8.5+3,y:51-h/2,width:5.7,height:h,rx:3}))bar.setAttribute(k,v);
  $("bars").append(bar);
}
function announce(msg){$("message").textContent=msg}
function show(){
  const hash=location.hash.slice(1),view=["practice","terms","progress"].includes(hash)?hash:"practice";
  for(const name of ["practice","terms","progress"])$(name).hidden=name!==view;
  for(const link of document.querySelectorAll("nav a")){
    if(link.hash==="#"+view)link.setAttribute("aria-current","page");else link.removeAttribute("aria-current");
  }
  if(view==="terms")library();
  if(view==="progress")progress();
  window.scrollTo(0,0);
}
window.addEventListener("hashchange",show);
$("help").onclick=()=>$("guide").showModal();
function recipe(){
  const side=$("coach"); side.replaceChildren(node("p","Spoken recipe","label"),node("h2","Four beats to try"));
  for(const [i,[title,line]] of recipes[intent.value].entries()){
    let tip=node("div",undefined,"tip"),t=node("div");
    t.append(node("b",title),node("span",intent.value==="change"?examples[+domain.value][i]:line));
    tip.append(node("i","0"+(i+1)),t);side.append(tip);
  }
  side.append(node("p","Correcting yourself? Say “Correction” and repeat the whole instruction you want to keep."));
}
function tipCard(term,canUse){
  const [d,name,phrase,meaning,example]=term;
  const card=node("article",undefined,"term");
  card.append(node("div",domains[d],"microtag"),node("h3",name),node("p",meaning),node("p","Listen for “"+phrase+"”."),node("p",example));
  if(canUse){
    let btn=action("Add term at cursor",()=>{
      const start=note.selectionStart,end=note.selectionEnd,chosen=note.value.slice(start,end);
      if(chosen && !confirm("Replace the selected text with “"+name+"”?"))return;
      const pad=(start&&!/\s$/.test(note.value.slice(0,start))?" ":"")+name+(end<note.value.length&&!/^[\s.,?!]/.test(note.value.slice(end))?" ":"");
      if(note.value.length+pad.length-(end-start)>note.maxLength){announce("Shorten the note before adding a term.");return}
      note.setRangeText(pad,start,end,"end"); count();note.focus();announce("Check the sentence. The term was inserted at the cursor.");
    });
    card.append(btn);
  }
  return card;
}
function library(){
  const q=$("search").value.toLowerCase().trim();
  const subset=glossary.filter(t=>($("category").value==="all"||String(t[0])===$("category").value)&&t.slice(1).join(" ").toLowerCase().includes(q));
  $("termcount").textContent=subset.length+" of "+glossary.length+" terms";
  $("lex").replaceChildren(...subset.map(t=>tipCard(t,false)));
  if(!subset.length)$("lex").append(node("p","No matches. Clear the filter or try “slow”, “gap” or “test”."));
}
$("category").onchange=library;$("search").oninput=library;
function drillText(){
  note.placeholder={change:"Which screen, service or model? What should change?",bug:"Where does it fail? What did you expect instead?",question:"Which decision are you making? What do you need to know?"}[intent.value];
  $("task").hidden=!scenario;
  $("task").textContent=scenario?"Dictate this in your own words. "+drills[+domain.value][Object.keys(modes).indexOf(intent.value)]:"";
  $("drill").textContent=scenario?"Use my own prompt":"Try a drill";
}
$("drill").onclick=()=>{if(note.value.trim()&&!confirm("Switch exercise and clear this take?"))return;note.value="";scenario=!scenario;drillText();count();note.focus()};
let chosenDomain=domain.value, chosenIntent=intent.value;
domain.onchange=intent.onchange=()=>{
  if(scenario&&note.value.trim()){
    if(!confirm("Switch drills and discard the current take?")){
      domain.value=chosenDomain;intent.value=chosenIntent;return;
    }
    note.value="";count();announce("");
  }
  chosenDomain=domain.value;chosenIntent=intent.value;
  drillText();recipe();
};
function score(ix){return Object.keys(proofs[ix]).length}
function meter(n){
  const bars=node("div",undefined,"segments");
  for(let i=0;i<6;i++)bars.append(node("i","",i<n?"on":""));
  return bars;
}
function feedback(){
  const idx=step===1?0:1,side=$("coach"),n=score(idx);
  side.replaceChildren(node("p","Self-review · "+(idx?"Revision":"First take"),"label"),node("h2",n+" / 6 · "+levels[n]),meter(n));
  side.append(node("p","Highlight the words in your take that answer a question. Press its row to mark it. Press again to remove."));
  const found=proofs[idx];
  cues[intent.value].forEach(([title,q],i)=>{
    const row=action("",()=>{
      if(found[i])delete found[i];
      else{
        const s=note.value.slice(note.selectionStart,note.selectionEnd).trim();
        if(!s || !/[\p{L}\p{N}]/u.test(s)||!note.value.includes(s)){announce("Select evidence in the text first. Skip details you didn’t say.");note.focus();return}
        if(s.length>210){announce("Select a short phrase of up to 210 characters.");return}
        found[i]=s;
      }
      note.setSelectionRange(0,0);announce("");feedback();
      $("fact"+i).focus({preventScroll:true});
    },"fact");
    row.id="fact"+i;row.setAttribute("aria-pressed",String(Boolean(found[i])));
    const lab=node("span",title);lab.append(node("small",found[i]?"“"+found[i]+"”":q));row.append(lab);side.append(row);
  });
  const missing=cues[intent.value].find((_,i)=>!found[i]);
  $("advice").replaceChildren(node("p",missing?"Next check  ·  "+missing[1]:"You’ve marked all six details. Read back the meaning once before moving on.","callout"));
}
function refine(){
  const target=$("coach"),gaps=cues[intent.value].filter((_,i)=>!proofs[0][i]);
  target.replaceChildren(node("p","Your second take","label"),node("h2","Keep your intent intact."));
  for(const [i,[title,q]] of gaps.slice(0,3).entries()){
    const tip=node("div",undefined,"tip"),t=node("div");
    t.append(node("b",title),node("span",q));tip.append(node("i","0"+(i+1)),t);target.append(tip);
  }
  if(!gaps.length)target.append(node("p","All six details were present. Can you say them more briefly without dropping any condition?"));
  const rules=[
    [/\b(maybe|might|possibly|if possible|i think)\b/i,"Separate the optional idea from the required action. Keep the original uncertainty."],
    [/\b(scratch that|sorry|no wait|i meant|actually no|correction)\b/i,"State the final instruction once. Remove the abandoned version."],
    [/\b(this one|that one|over there|the other one)\b/i,"Replace the pointing phrase with the exact component name if you know it."],
    [/\b(faster|slow|quickly|speed)\b/i,"Name where timing starts and ends. Supply a target only if you have one."],
  ];
  const tip=rules.find(r=>r[0].test(first));
  if(tip)target.append(node("p",tip[1],"callout"));
  const low=first.toLowerCase();
  const relevant=glossary.filter(t=>low.includes(t[2])||low.includes(t[1].toLowerCase()))
    .sort((a,b)=>Number(b[0]===+domain.value)-Number(a[0]===+domain.value)||b[2].length-a[2].length);
  const list=[...new Set([...relevant,...glossary.filter(t=>t[0]===+domain.value)])].slice(0,2);
  $("below").replaceChildren(node("h3","Words to consider"),node("p","These are suggestions. Use one only if it names what you mean.","small"));
  const cards=node("div",undefined,"suggestions");
  cards.append(...list.map(t=>tipCard(t,true)));$("below").append(cards);
  $("advice").replaceChildren(details("Compare with first take · "+score(0)+"/6",first));
}
function render(){
  const edit=step===0||step===2;
  note.readOnly=!edit;note.setSelectionRange(0,0);count();
  domain.disabled=intent.disabled=step!==0;$("drill").hidden=step!==0;
  $("pass").textContent=["First take","Review your first take","Refined take","Review the revision","Your revised prompt"][step];
  $("copy").hidden=step<2;
  $("dictate").hidden=!edit;
  $("advance").replaceChildren(document.createTextNode(["Review first take","Refine wording","Review revision","Compare takes",saved?"Practice again":"Save score"][step]),node("span","→"));
  $("advice").replaceChildren();$("below").replaceChildren();announce("");
  if(step===0){
    recipe();drillText();
    $("below").append(
      details("First drill · Replace “this” with a name", "Imagine your listener cannot see your screen. Turn “Could we connect this?” into a question with two named systems. For example, “Can the editor accept a draft from FluidVoice through an API?”"),
      details("Second drill · Separate a requirement from an idea", "Say what must happen first. Start the optional clause with “If possible” or “Optional”. Try “Keep the toolbar fixed. A fade at the edge is optional.”")
    );
  }
  if(step===1||step===3)feedback();
  if(step===2){refine();note.focus();note.setSelectionRange(note.value.length,note.value.length)}
  if(step===4){
    const coach=$("coach");coach.replaceChildren(node("p","Review complete","label"),node("h2",score(0)+" / 6  →  "+score(1)+" / 6"),meter(score(1)));
    cues[intent.value].forEach(([name],i)=>{
      const a=proofs[0][i],b=proofs[1][i];
      if(a&&b&&a!==b){coach.append(details(name+" · Compare wording", "First take — "+a+"\n\nRevision — "+b));return}
      coach.append(node("p",name+"  ·  "+(a?(b?"Same phrase":"Check for a missing detail"):(b?"Added":"Not marked"))));
    });
    coach.append(node("p","Scores reflect the phrases you marked. Save the checklists, categories and date. Your words stay out of history."));
    $("advice").append(details("Read the first take",first));
  }
  if(step===1||step===3||step===4&&!saved){
    $("below").append(action("Edit this take",()=>{if(writing)return;const ix=step===1?0:1;proofs[ix]={};step=ix*2;render();note.focus()}));
  }
}
function reset(){
  if(writing)return;
  if(!saved && (note.value.trim()||first) && !confirm("Clear both takes for this session? Saved scores are kept."))return;
  note.value="";step=0;scenario=false;first="";proofs=[{},{}];saved=false;render();note.focus();
}
$("reset").onclick=reset;
note.oninput=()=>{count();announce("")};
$("advance").onclick=()=>{
  if(step===4){if(saved)reset();else updateHistory(save);return}
  if(step===0||step===2){
    if(!/\p{L}/u.test(note.value)){announce("Dictate or type a request to begin.");note.focus();return}
    if(step===0)first=note.value;
  }
  if((step===1||step===3)&&score(step===1?0:1)===0&&!confirm("No evidence marked. Continue with a score of zero?"))return;
  step++;render();
};
$("copy").onclick=async()=>{
  try{await navigator.clipboard.writeText(note.value);announce("Draft copied.")}
  catch{note.focus();note.select();announce("Draft selected. Press Command-C to copy.")}
};
note.onkeydown=e=>{if((e.ctrlKey||e.metaKey)&&e.key==="Enter"){e.preventDefault();$("advance").click()}};
function readHistory(){
  const list=JSON.parse(localStorage.getItem(key)||"[]");
  if(!Array.isArray(list)||!list.every(x=>x&&typeof x.when==="number"&&Number.isFinite(new Date(x.when).getTime())&&Number.isInteger(x.domain)&&domains[x.domain]&&typeof x.intent==="string"&&Object.hasOwn(modes,x.intent)&&["own","drill"].includes(x.mode)&&[x.a,x.b].every(ar=>Array.isArray(ar)&&ar.length===6&&ar.every(y=>y===0||y===1))))throw Error("History unavailable");
  return list.map(({when,domain,intent,mode,a,b})=>({when,domain,intent,mode,a,b}));
}
// Serialize changes across same-origin practice tabs. The page still works
// without history when the browser forbids storage or Web Locks.
let writing=false;
async function updateHistory(fn){
  if(writing)return;
  if(!navigator.locks){
    alert("Score changes require local browser storage and Web Locks. Use the localhost practice link.");
    return;
  }
  writing=true;
  try { await navigator.locks.request(key,fn) }
  catch { alert("Score change failed. Check local storage and permissions.") }
  finally { writing=false }
}
function save(){
  if(step!==4||saved)return;
  try{
    const scores=readHistory(),marked=i=>Array.from({length:6},(_,j)=>proofs[i][j]?1:0);
    scores.push({when:Date.now(),domain:+domain.value,intent:intent.value,mode:scenario?"drill":"own",a:marked(0),b:marked(1)});
    localStorage.setItem(key,JSON.stringify(scores));saved=true;render();
    $("historyDomain").value=domain.value;$("historyIntent").value=intent.value;$("historyMode").value=scenario?"drill":"own";
    announce("Score saved on this browser. Your text was left out.");
    $("below").append(action("View progress",()=>location.hash="progress"));
  }catch{announce("Couldn’t save. Check local storage access. You can still copy the draft.")}
}
const sum=a=>a.reduce((x,y)=>x+y,0);
function progress(){
  const chart=$("chart"),past=$("past");
  chart.replaceChildren();past.replaceChildren();
  let all;
  try{all=readHistory()}catch{
    $("erase").disabled=false;chart.append(node("p","History cannot be read. Check browser storage or clear this app’s scores.","callout"));$("export").disabled=true;return;
  }
  const matches=(el,v)=>$(el).value==="all"||$(el).value===String(v);
  const filtered=all.map((row,index)=>({...row,index})).filter(r=>matches("historyDomain",r.domain)&&matches("historyIntent",r.intent)&&matches("historyMode",r.mode));
  $("export").disabled=!filtered.length;$("erase").disabled=!all.length;
  if(!filtered.length){
    const empty=node("div",undefined,"empty");
    empty.append(node("h2",all.length?"No scores in this view":"Your first practice is waiting."),node("p",all.length?"Try a different domain, intent or mode.":"Complete both takes and save a score to see your progress here."),action("Open practice",()=>location.hash="practice","primary"));
    chart.append(empty);return;
  }
  const recent=filtered.slice(-10),average=k=>(recent.reduce((acc,row)=>acc+sum(row[k]),0)/recent.length).toFixed(1);
  const stats=node("div",undefined,"stats");
  for(const [n,t] of [[filtered.length,"Sessions"],[average("a")+"/6","First take"],[average("b")+"/6","Revision"]]){
    const el=node("div");el.append(node("b",n),node("small",t));stats.append(el);
  }
  chart.append(stats,node("h3","Last "+recent.length+" in this view"),node("p",(document.getElementById("look").textContent==="Use light view"?"Orange":"Violet")+" shows the first take. Gray shows the revision. Averages cover this window.","small"));
  const trend=node("div",undefined,"trend");
  for(const r of recent){
    const a=sum(r.a),b=sum(r.b),session=node("div",undefined,"session"),pair=node("div",undefined,"pair");
    for(const mark of [a,b]){const bar=node("span");bar.dataset.score=String(mark);pair.append(bar)}
    session.append(node("small",a+" → "+b),pair,node("small",new Date(r.when).toLocaleDateString(undefined,{month:"short",day:"numeric"})));
    trend.append(session);
  }
  chart.append(trend);
  if($("historyIntent").value!=="all"){
    const totals=cues[recent[0].intent].map(([name],i)=>[name,recent.filter(r=>!r.a[i]).length]);
    totals.sort((a,b)=>b[1]-a[1]);
    chart.append(node("p",totals[0][1]?totals[0][0]+" was unmarked on "+totals[0][1]+" of "+recent.length+" first takes. Practice saying it explicitly.":"Every first take had six marked details.","callout"));
  }else chart.append(node("p","Filter by intent to see the most frequently missed detail.","small"));
  past.append(node("h3","Session history"));
  for(const r of [...filtered].reverse()){
    const row=node("div",undefined,"trail");
    row.append(node("small",new Date(r.when).toLocaleString()),node("span",domains[r.domain]+" · "+modes[r.intent]),node("b",sum(r.a)+" → "+sum(r.b)+" / 6"),
       action("Remove",()=>{
         if(!confirm("Remove just this score?"))return;
         updateHistory(()=>{
         const rows=readHistory(), item=rows[r.index];
         if(!item||item.when!==r.when||JSON.stringify(item)!==JSON.stringify(all[r.index])){progress();return}
         rows.splice(r.index,1);localStorage.setItem(key,JSON.stringify(rows));progress()});
       },"subtle"));
    past.append(row);
  }
  $("export").onclick=()=>{
    const output=["date,domain,intent,exercise,first,revision,first_checks,revision_checks",...filtered.map(x=>[new Date(x.when).toISOString(),domains[x.domain],x.intent,x.mode,sum(x.a),sum(x.b),x.a.join("|"),x.b.join("|")].join(","))].join("\n");
    const url=URL.createObjectURL(new Blob([output],{type:"text/csv"}));const a=node("a");a.href=url;a.download="prompt-practice-scores.csv";a.click();setTimeout(()=>URL.revokeObjectURL(url),500);
  };
}
for(const id of ["historyDomain","historyIntent","historyMode"])$(id).onchange=progress;
$("erase").onclick=()=>{if(confirm("Remove all Prompt practice scores in this browser? This cannot be undone.")){
  updateHistory(()=>{localStorage.removeItem(key);progress()})
}};
window.addEventListener("storage",e=>{if((e.key===key||e.key===null)&&!$("progress").hidden)progress()});


// Keep both views in the same document so switching preserves the unsaved take.
const altSheet=document.createElement("link");
altSheet.rel="stylesheet";
altSheet.href="editorial.css";
altSheet.media="not all";
document.head.append(altSheet);
function changeView(on) {
  altSheet.media=on?"all":"not all";
  $("look").textContent=on?"Use light view":"Try editorial view";
  $("credit").textContent=on?"SAVEE · Rebrand Gallery · Mobbin":"Visual system · Refero Styles / ClickUp";
  $("chart").querySelectorAll(".small").forEach(el=>{
    if(el.textContent.includes("shows the first take"))el.textContent=el.textContent.replace(/^(Violet|Orange)/,on?"Orange":"Violet");
  });
}
$("look").onclick=()=>changeView(altSheet.media!=="all");
changeView(new URLSearchParams(location.search).get("view")==="editorial");
render();show();
