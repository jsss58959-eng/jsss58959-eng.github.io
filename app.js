'use strict';
const $=id=>document.getElementById(id);
const dropdown=$('dropdown'), drawer=$('drawer');
document.addEventListener('click',e=>{
  if(!dropdown.contains(e.target))dropdown.open=false;
  if(e.target.closest('[data-open],[data-menu]')){
    const categories=!!e.target.closest('[data-open]');
    $('drawerTitle').textContent=categories?'Categories':'Menu';
    $('drawerMenu').hidden=categories;
    $('drawerCats').hidden=!categories;
    drawer.showModal();
    drawer.scrollTop=0;
  }else if(drawer.open&&(e.target.closest('a,[data-close]')||e.target===drawer))drawer.close();
  if(e.target.closest('.find')&&$('platforms')){
    resetFilter();
    $('filter').focus({preventScroll:true});
  }
});
document.addEventListener('keydown',e=>{
  if(e.key==='Escape')dropdown.open=false;
  if(e.key==='/'&&!e.ctrlKey&&!e.altKey&&!e.metaKey&&!e.target.matches('input,textarea')&&!document.querySelector('dialog[open]')){
    e.preventDefault();
    if($('filter'))$('filter').focus();
    else location.href='/#platforms';
  }
});
const rail=$('rail');
if(rail){
  function update(){
    $('prev').disabled=rail.scrollLeft<2;
    $('next').disabled=rail.scrollLeft+rail.clientWidth>rail.scrollWidth-2;
  }
  function move(n){
    const step=rail.children[1].offsetLeft-rail.children[0].offsetLeft;
    rail.scrollBy({left:step*Math.max(1,Math.floor(rail.clientWidth/step))*n,behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'});
  }
  $('prev').onclick=()=>move(-1);
  $('next').onclick=()=>move(1);
  rail.addEventListener('scroll',update,{passive:true});
  window.addEventListener('resize',update);
  update();
}
function filterList(){
  const words=$('filter').value.trim().toLowerCase().split(/\s+/);
  let hits=0;
  document.querySelectorAll('[data-search]').forEach(el=>{
    const all=el.dataset.search.toLowerCase();
    el.hidden=!words.every(word=>all.includes(word));
    if(!el.hidden)hits++;
  });
  $('empty').hidden=hits>0;
}
function resetFilter(){$('filter').value='';filterList()}
if($('filter')){
  $('filter').oninput=filterList;
  $('clear').onclick=()=>{resetFilter();$('filter').focus()};
  window.addEventListener('pageshow',filterList);
}

const checks=$('checks');
const storageKey='fieldnotes-v1:'+location.pathname;
if(checks){
  const items=Array.from(checks.querySelectorAll('input'));
  const sync=()=>{
    const count=items.filter(i=>i.checked).length;
    $('progress').value=count;
    $('count').textContent=count+' of '+items.length;
    $('clearChecks').disabled=!count;
  };
  try {
    const old=JSON.parse(localStorage.getItem(storageKey));
    if(Array.isArray(old))items.forEach((v,i)=>v.checked=old[i]===true);
  } catch{$('checknote').textContent='Session only.'}
  checks.onchange=()=>{
    sync();
    try{localStorage.setItem(storageKey,JSON.stringify(items.map(v=>v.checked)))}
    catch{$('checknote').textContent='Session only.'}
  };
  $('clearChecks').onclick=()=>{items.forEach(v=>v.checked=false);checks.onchange()};
  sync();
}
const sheet=$('worksheet');
if(sheet){
  const op=sheet.dataset.op;
  const funcs={
    sum:(a,b,c)=>a+b+c, order:(a,b,c)=>a*b+c, unit:(a,b,c)=>(a+b)/c,
    left:(a,b,c)=>a-b-c, gap:(a,b,c)=>a+b-c, volume:(a,b,c)=>a*b*c/1000,
    delta:(a,b,c)=>(a-b)*c,percent:(a,b,c)=>(a+b)*(1+c/100)
  };
  const labels=[...sheet.querySelectorAll('th')].map(c=>c.textContent);
  const body=sheet.tBodies[0];
  const sample=[...body.rows].map(row=>[...row.cells].slice(0,4).map(c=>c.textContent));
  const state=t=>$('status').textContent=t;
  const read=row=>[...row.querySelectorAll('input')].map(t=>t.value);
  function calculate(tr){
    const [,a,b,c]=read(tr);
    const result=tr.querySelector('output');
    const val=[a,b,c].some(s=>s.trim()===''||!Number.isFinite(+s))?NaN:funcs[op](+a,+b,+c);
    result.value=Number.isFinite(val)?String(+val.toFixed(3)):'—';
    result.classList.toggle('neg',val<0);
  }
  function numberRows(){
    [...body.rows].forEach((tr,i)=>{
      tr.querySelectorAll('input').forEach((el,j)=>el.setAttribute('aria-label',labels[j]+', row '+(i+1)));
      tr.querySelector('button').setAttribute('aria-label','Remove row '+(i+1));
      tr.querySelector('button').disabled=body.rows.length===1;
    });
  }
  function insert(row){
    const tr=body.insertRow();
    row.forEach((value,i)=>{
      const el=document.createElement('input');
      el.type=i===0?'text':'number';
      if(i){el.step='any';el.inputMode='decimal'}else{el.maxLength=95}
      el.value=value;
      const td=tr.insertCell();td.dataset.name=labels[i];td.append(el);
    });
    const cell=tr.insertCell();cell.dataset.name=labels[4];
    const result=document.createElement('output');
    const remove=document.createElement('button');
    remove.textContent='×';
    remove.onclick=()=>{tr.remove();numberRows();save()};
    cell.append(result,remove);
    calculate(tr);
    return tr;
  }
  function render(rows){body.replaceChildren();rows.forEach(insert);numberRows()}
  function save(){
    try{localStorage.setItem(storageKey,JSON.stringify([...body.rows].map(read)));state('Saved on this device.')}
    catch{state('Download CSV to keep your edits.')}
  }
  render(sample);
  try{
    const rows=JSON.parse(localStorage.getItem(storageKey));
    if(Array.isArray(rows)&&rows.length&&rows.every(r=>Array.isArray(r)&&r.length===4&&r.every(v=>typeof v==='string'))){
      render(rows);state('Restored on this device.');
    }else state('Edits save on this device.');
  }catch{state('Download CSV to keep your edits.')}
  body.addEventListener('input',event=>{calculate(event.target.closest('tr'));save()});
  $('add').onclick=()=>{const tr=insert(['','','','']);numberRows();tr.querySelector('input').focus();save()};
  $('reset').onclick=()=>{$('confirm').returnValue='';$('confirm').showModal()};
  $('confirm').onclose=()=>{
    if($('confirm').returnValue!=='reset')return;
    render(sample);
    try{localStorage.removeItem(storageKey);state('Examples restored.')}catch{state('Restored for this session.')}
  };
  function quote(v){
    if(/^[\s\u0000-\u001f]*[=+@-]/.test(v)&&!/^[-+]?\d+(\.\d+)?$/.test(v.trim()))v="'"+v;
    return '"'+v.replaceAll('"','""')+'"';
  }
  $('export').onclick=event=>{
    const data=[...body.rows].map(row=>[...read(row),row.querySelector('output').value]);
    const csv=[labels,...data].map(row=>row.map(quote).join(',')).join('\r\n');
    const url=URL.createObjectURL(new Blob(['\ufeff',csv],{type:'text/csv;charset=utf-8;'}));
    event.currentTarget.href=url;
    event.currentTarget.download=sheet.dataset.name.toLowerCase()+'-spreadsheet.csv';
    setTimeout(()=>URL.revokeObjectURL(url),60000);
  };
}

