'use strict';
(() => {
  const KEY='sahien.personal.v1';
  const empty=()=>({routes:[],questions:[],note:''});
  const read=()=>{try{const raw=JSON.parse(localStorage.getItem(KEY)||'null');if(!raw)return empty();return {routes:Array.isArray(raw.routes)?raw.routes.filter(x=>typeof x==='string').slice(0,30):[],questions:Array.isArray(raw.questions)?raw.questions.filter(x=>x&&typeof x.question==='string'&&typeof x.day==='string').slice(0,24):[],note:typeof raw.note==='string'?raw.note.slice(0,4000):''};}catch{return empty();}};
  const write=(state)=>{try{localStorage.setItem(KEY,JSON.stringify(state));return true;}catch{return false;}};
  const canSave=()=>{try{const probe=KEY+'.probe';localStorage.setItem(probe,'1');localStorage.removeItem(probe);return true;}catch{return false;}};
  const $=id=>document.getElementById(id);
  const today=$('daily-question'), mine=$('kept-routes');
  if(!today&&!mine)return;
  // Never send personal data to the server. Only this fixed public map is fetched.
  const here=(url)=>{const u=new URL(url,location.href); if(u.origin!=='https://sahien.org')throw Error();return '.'+u.pathname+u.hash;};
  if(today){
    const status=$('today-status'), keep=$('keep-question');
    let dateISO=new Date().toISOString().slice(0,10);
    $('today-date').textContent=new Intl.DateTimeFormat(undefined,{dateStyle:'full',timeZone:'UTC'}).format(new Date());
    let entry={question:today.textContent};
    const prepare=()=>{
      if(!canSave()){status.textContent='Saving is unavailable in this browser. You can still explore every path.';return;}
      keep.hidden=false;
      const sync=()=>{const kept=read().questions.some(q=>q.question===entry.question);keep.textContent=kept?'Release this question':'Keep this question in My Sahien';keep.setAttribute('aria-pressed',String(kept));};
      sync();
      keep.addEventListener('click',()=>{
        const state=read();const kept=state.questions.some(q=>q.question===entry.question);
        state.questions=kept?state.questions.filter(q=>q.question!==entry.question):[{question:entry.question,day:dateISO},...state.questions].slice(0,24);
        if(write(state)){sync();status.textContent=kept?'Question released.':'Kept in My Sahien on this device.';}else status.textContent='Could not save on this device.';
      });
    };
    fetch('return-paths.json',{credentials:'omit',cache:'no-cache',referrerPolicy:'no-referrer'}).then(r=>{if(!r.ok)throw Error();return r.json();}).then(data=>{
      const entries=data.daily_rotation.entries;
      const day=Math.floor(Date.now()/86400000);
      entry=entries[((day%entries.length)+entries.length)%entries.length];
      today.textContent=entry.question;
      for(const name of ['wisdom','discovery','play','beyond'])$('today-'+name).href=here(entry[name]);
    }).catch(()=>{status.textContent='Showing the original encounter; the daily rotation is unavailable.';}).finally(prepare);
  }
  if(mine){
    let state=read();
    const status=$('personal-status'),note=$('personal-note'),keepButtons=[...document.querySelectorAll('[data-route]')];
    const routes=new Map(keepButtons.map(b=>{const a=b.parentElement.querySelector('a');return [b.dataset.route,{title:a.querySelector('strong').textContent,href:a.getAttribute('href'),button:b}];}));
    const save=(next,message)=>{if(write(next)){state=next;render();status.textContent=message;return true;}status.textContent='Could not save on this device.';return false;};
    const btn=(label,fn)=>{const b=document.createElement('button');b.type='button';b.textContent=label;b.addEventListener('click',fn);return b;};
    const row=(text,href,onRelease)=>{const div=document.createElement('div');div.className='saved-row';const el=document.createElement(href?'a':'p');el.textContent=text;if(href)el.href=href;div.append(el,btn('Release',onRelease));return div;};
    function render(){
      mine.replaceChildren();const qs=$('kept-questions');qs.replaceChildren();
      const ids=state.routes.filter(k=>routes.has(k));
      if(!ids.length){const p=document.createElement('p');p.className='return-note';p.textContent='Choose any of the paths below. Nothing is required.';mine.append(p);}
      for(const id of ids){const r=routes.get(id);mine.append(row(r.title,r.href,()=>save({...state,routes:state.routes.filter(k=>k!==id)},'Path released.')));}
      for(const q of state.questions){qs.append(row(q.question,null,()=>save({...state,questions:state.questions.filter(item=>item.question!==q.question)},'Question released.')));}
      for(const [id,r] of routes){const kept=ids.includes(id);r.button.setAttribute('aria-pressed',String(kept));r.button.textContent=kept?'Kept':'Keep';r.button.setAttribute('aria-label',(kept?'Release ':'Keep ')+r.title);}
    }
    if(!canSave()){status.textContent='Saving is unavailable in this browser. All paths remain open.';return;}
    for(const [id,r] of routes){r.button.hidden=false;r.button.addEventListener('click',()=>{const kept=state.routes.includes(id);save({...state,routes:kept?state.routes.filter(k=>k!==id):[...state.routes,id]},kept?'Path released.':'Path kept.');});}
    $('note-controls').hidden=false;$('clear-all').hidden=false;note.value=state.note;render();
    $('save-note').addEventListener('click',()=>save({...state,note:note.value},'Words saved on this device.'));
    $('clear-note').addEventListener('click',()=>{if(save({...state,note:''},'Words released.'))note.value='';});
    $('clear-all').addEventListener('click',()=>{if(!confirm('Release all paths, questions and words kept in My Sahien on this device?'))return;try{localStorage.removeItem(KEY);state=empty();note.value='';render();status.textContent='My Sahien on this device has been cleared.';}catch{status.textContent='Could not clear saved data.';}});
    window.addEventListener('storage',e=>{if(e.key===KEY||e.key===null){state=read();render();status.textContent='Kept paths and questions updated from another tab.';}});
  }
})();
