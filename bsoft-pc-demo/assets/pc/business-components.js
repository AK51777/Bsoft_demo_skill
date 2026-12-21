/* Offline components. Values are always text. Slots accept trusted markup from the caller. */
window.BsoftVisual = (() => {
  const e = x => String(x ?? "").replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;").replaceAll('"',"&quot;");
  const tone = t => ["warning","error","success","theme"].includes(t) ? "bv-"+t : "";
  const wrap = (tag,cls,body) => "<"+tag+' class="bv-'+cls+'">'+body+"</"+tag+">";
  const metrics = rows => wrap("div","metrics",rows.map(([key,val,unit,t])=>wrap("div","metric "+tone(t),"<span>"+e(key)+"</span><strong>"+e(val)+"<small>"+e(unit)+"</small></strong>")).join(""));
  const fields = rows => wrap("dl","fields",rows.map(([k,v])=>"<div><dt>"+e(k)+"</dt><dd>"+e(v)+"</dd></div>").join(""));
  const tag = (v,t="theme") => wrap("span","tag "+tone(t),e(v));
  const alert = (v,t="theme") => wrap("div","alert "+tone(t),'<b aria-hidden="true">'+({success:"✓",warning:"!",error:"!"}[t]||"i")+"</b><span>"+e(v)+"</span>");
  const steps = (names,current) => wrap("ol","steps",names.map((item,i)=>{
    const [label,status]=Array.isArray(item)?item:[item,null];
    const state=status||(i<current?"完成":i===current?"进行中":"未开始");
    return '<li class="bv-step '+tone(({完成:"success",异常:"error",进行中:"theme"})[state])+'" '+(i===current?'aria-current="step"':'')+'><b>'+(state==="完成"?"✓":i+1)+'</b><span>'+e(label)+'<small>'+e(state)+'</small></span></li>';
  }).join(""));
  const timeline = (events,vertical=false)=>wrap("ol",vertical?"history":"flow",events.map(([time,title,detail,t])=>wrap("li","event "+tone(t),"<small>"+e(time)+"</small><strong>"+e(title)+"</strong><div>"+e(detail)+"</div>")).join(""));
  const bars = rows => wrap("div","bars",rows.map(([label,n,total,t])=>{
    const valid=Number.isFinite(total)&&total>0&&Number.isFinite(n)&&n>=0&&n<=total;
    return wrap("div","bar "+tone(t),"<span>"+e(label)+'</span><i aria-hidden="true"><em style="width:'+(valid?100*n/total:0)+'%"></em></i><strong>'+(valid?n+" / "+total:"—")+"</strong>");
  }).join(""));
  const card = (title,slot) => wrap("section","card",wrap("h3","title",e(title))+slot);
  const grid = (a,b)=>wrap("div","grid",a+b);
  // Text is escaped. Markup slots are trusted, just like card() and grid().
  function workbench({title, detail="", summary="", actions="", body=""}){
    return '<div class="bv-workbench"><section class="bv-priority" data-priority="当前任务">'+
      '<div><strong>'+e(title)+'</strong><div>'+e(detail)+'</div></div>'+
      (actions?'<div data-actions>'+actions+'</div>':'')+'</section>'+
      (summary?'<section class="bv-summary">'+summary+'</section>':'')+body+'</div>';
  }
  function review({flow="", evidence, decision, history=""}){
    return '<div class="bv-review">'+flow+grid('<div>'+evidence+'</div>','<div>'+decision+'</div>')+
      (history?'<details><summary>查看处理历史</summary>'+history+'</details>':'')+'</div>';
  }
  function task(host,{title,body,actions="",tools="",kind="drawer",dismiss}){
    const old=host.querySelector("dialog[open]");
    const el=old||document.createElement("dialog");
    el.className="bv-task";el.toggleAttribute("data-wide",kind==="modal"&&String(body).includes('class="bv-review"'));el.dataset.kind=kind;el.setAttribute("aria-label",title);
    el.innerHTML="<header><strong>"+e(title)+"</strong>"+tools+"</header><section>"+body+"</section><footer>"+actions+"</footer>";
    el.querySelector("footer").setAttribute("data-actions","");
    el.oncancel=ev=>{ev.preventDefault();dismiss?dismiss():el.close()};
    if(!old){host.replaceChildren(el);el.showModal()}
    el.tabIndex=-1;el.focus({preventScroll:true});
    return el;
  }
  function invalid(field,message){
    const form=field.closest("dialog,form")||field.parentNode;
    form.querySelectorAll(".bv-invalid").forEach(x=>x.remove());
    form.querySelectorAll("[aria-invalid]").forEach(x=>x.removeAttribute("aria-invalid"));
    const err=document.createElement("div");err.className="bv-invalid";err.role="alert";err.textContent=message;
    field.setAttribute("aria-invalid","true");field.after(err);field.focus();
    field.addEventListener("input",()=>{field.removeAttribute("aria-invalid");err.remove()},{once:true});
  }
  function inspect(){
    const visible=s=>[...document.querySelectorAll(s)].filter(x=>x.getClientRects().length);
    const bounds=el=>{const r=el.getBoundingClientRect();return [r.top,r.bottom,r.width,r.height].map(Math.round)};
    return {viewport:[innerWidth,innerHeight],overflow:document.documentElement.scrollWidth>innerWidth,
      priorities:visible("[data-priority]").map(x=>({name:x.dataset.priority,bounds:bounds(x)})),
      actions:visible("[data-actions]").map(x=>x.querySelectorAll("[data-primary]:not(:disabled)").length),
      dialogs:visible("dialog[open]").map(x=>({focused:x.contains(document.activeElement),bounds:bounds(x)}))};
  }
  return Object.freeze({workbench,review,metrics,tag,fields,card,grid,alert,steps,timeline,bars,task,invalid,inspect});
})();
