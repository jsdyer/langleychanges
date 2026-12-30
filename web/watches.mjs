import {el,$,link} from './common.mjs';
import {statusLabel} from './model.mjs?v=listing';
import {byProject,capture,compareSearch,readSearches,searchCriteria} from './projects.mjs?v=listing';

const KEY='coolcode:langleychanges:searches';
const stamp=date=>new Date(date).toISOString().slice(0,16).replace('T',' ')+' UTC';
const searchTitle=c=>[c.query,c.jurisdiction,c.community,c.status].filter(Boolean).join(' · ')||'All applications';
const amount=(n,what)=>n.toLocaleString()+' '+what+(n===1?'':'s');

function button(title,action) {
  const b=el('button',title);
  b.type='button';
  b.onclick=action;
  return b;
}

function projectLabel(r) {
  return r.jurisdiction+' · '+(r.project?.trim()||r.title);
}

export function projectCount(groups) {
  const coded=[...groups.values()].filter(files=>files[0].project?.trim()).length;
  return [coded && amount(coded,'project'),groups.size-coded && amount(groups.size-coded,'uncoded file')].filter(Boolean).join(' + ');
}

function fileLine(r,open,changes=[]) {
  const line=el('div','',changes.length?'file affected':'file');
  if (changes.length) {
    const list=el('ul');
    for (const change of changes) list.append(el('li',change));
    line.append(list);
  }
  const title=r.application||r.title;
  const action=open?button(title,()=>open(r)):el('strong',title);
  line.append(action,el('span',statusLabel(r)));
  if (r.url) {
    const label=r.missing_since?'Saved official link':'Official file';
    const source=link(label,r.url);
    source.setAttribute('aria-label',label+' for '+title+' · '+r.title);
    line.append(source);
  }
  return line;
}

export function projectResult(files,select,selected,watchlist) {
  const group=el('details','','project');
  const summary=el('summary',projectLabel(files[0])+' · '+amount(files.length,'file'));
  const missing=files.filter(r=>r.missing_since).length;
  if(missing)summary.append(' · '+missing+' no longer listed');
  summary.append(el('small',files[0].title));
  group.append(summary);
  for (const file of files) {
    const line=fileLine(file,select);
    const action=line.querySelector('button');
    action.className='result';
    action.setAttribute('aria-pressed',String(selected===file.id));
    if (watchlist.includes(file.id)) action.prepend('★ ');
    if (file.title!==files[0].title) line.prepend(el('small',file.title));
    group.append(line);
  }
  group.open=files.some(r=>r.id===selected);
  return group;
}

export function mountSearches(data,params,restore,select) {
  const present=new Set(data.records.map(r=>r.id));
  let watches=[];
  const notice=$('watch-message');
  const title=$('watch-title');
  function focus() { title.focus(); title.scrollIntoView({block:'start'}); }
  function read() {
    try { watches=readSearches(localStorage.getItem(KEY)); }
    catch { notice.textContent='Browser storage is unavailable. You can still browse all records.'; }
    draw();
  }
  function save(next,message) {
    try {
      if (next.length) localStorage.setItem(KEY,JSON.stringify(next));
      else localStorage.removeItem(KEY);
    } catch {
      notice.textContent='Searches unchanged. Browser storage is unavailable or full.';
      return;
    }
    watches=next;
    draw();
    notice.textContent=message;
    if (watches.length) focus();
    else $('watch-search').focus();
  }
  function draw() {
    const container=$('watches');
    container.replaceChildren();
    $('watch-panel').hidden=!watches.length;
    for (const watch of watches) {
      const card=el('article','','watch');
      const label=searchTitle(watch.criteria);
      card.append(el('h3',label));
      const report=compareSearch(watch,data);
      const actions=el('div','','actions');
      actions.append(button('Open results',()=>restore(watch.criteria)));
      if (report) {
        const {matches,updates,changes}=report;
        const counts=projectCount(byProject(matches));
        card.append(el('p',amount(matches.length,'matching application')+(counts?' · '+counts:'')));
        card.append(el('p','Saved '+stamp(watch.observed)+' · Latest check '+stamp(data.retrieved_at),'clock'));
        if (!updates.length) {
          card.append(el('strong',watch.observed===data.retrieved_at?'Waiting for a newer snapshot.':'No changes since your saved check.'));
        } else {
          card.append(el('strong',amount(updates.length,'update')+' across '+amount(changes.size,'changed file')));
          for (const {files,affected} of updates) {
            const group=el('details','','project');
            group.append(el('summary',projectLabel(files[0])+' · '+affected+' of '+files.length+' changed'));
            if (files[0].project) group.append(el('p',files[0].title));
            for (const r of files) group.append(fileLine(r,present.has(r.id)?select:null,changes.get(r.id)));
            card.append(group);
          }
        }
        if (watch.observed!==data.retrieved_at) actions.append(button('Mark reviewed',()=>{
          save(watches.map(w=>w===watch?capture(data,w.criteria):w),'Comparison now starts at the latest check.');
        }));
      } else card.append(el('p','Your saved check is newer than this snapshot. Reload later.'));
      actions.append(button('Delete search',()=>save(watches.filter(w=>w!==watch),'Deleted saved search.')));
      card.append(actions);
      container.append(card);
    }
  }
  $('watch-search').disabled=false;
  $('watch-search').onclick=()=>{
    const filters=params();
    if (filters.changed || filters.saved) {
      notice.textContent='Clear the changes and saved applications checkboxes to watch a search.';
      return;
    }
    const criteria=searchCriteria(filters);
    if (watches.some(w=>JSON.stringify(w.criteria)===JSON.stringify(criteria))) {
      notice.textContent='Already watching this search. Your earlier check is still saved.';
      focus();
      return;
    }
    save([capture(data,filters),...watches],'Watching this search in this browser.');
  };
  window.addEventListener('storage',event=>{if (!event.key||event.key===KEY) read();});
  read();
}
