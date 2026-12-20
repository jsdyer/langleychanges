import {byProject} from './projects.mjs';
import {projectResult,projectCount,mountSearches} from './watches.mjs';
import {$,el,link,download,csv,share,baseMap,fillSelect,dateLabel} from './common.mjs';
import {PAGE_SIZE,filterRecords,statusGroup,statusCounts,readWatchlist,checkDelayed} from './model.mjs?v=plan';
const KEY='coolcode:langleychanges:watchlist';let watchlist=[];try{watchlist=readWatchlist(localStorage.getItem(KEY));}catch{}
const map=baseMap('map',[49.12,-122.59],12);let data,results=[],page=0,selected='',layer;const highlight=L.geoJSON(null,{style:{color:'#a53505',weight:4,fillOpacity:.25}}).addTo(map);
function params(){return {query:$('query').value,jurisdiction:$('jurisdiction').value,community:$('community').value,status:$('status-filter').value,changed:$('changed').checked,saved:$('saved').checked,watchlist,sort:$('sort').value};}
const stages = $('status-filter');
const stageButtons = [...stages.options].map(option=>{
  const button = el('button');
  button.type = 'button';
  button.value = option.value;
  button.append(el('strong'), el('span',option.text));
  button.onclick = ()=>{
    stages.value = button.value === stages.value ? '' : button.value;
    filter();
  };
  $('stage-counts').append(button);
  return button;
});
function render(){
  if (!data) return;
  const matches = filterRecords(data.records,{...params(),status:''});
  const counts = statusCounts(matches);
  for (const button of stageButtons) {
    button.firstChild.textContent = (counts.get(button.value) || 0).toLocaleString('en-CA');
    button.setAttribute('aria-pressed',String(button.value === stages.value));
  }
  $('stage-counts').parentElement.hidden=false;
  results=stages.value ? matches.filter(r=>statusGroup(r)===stages.value) : matches;
  $('list-jump').textContent='View results ('+results.length.toLocaleString('en-CA')+') ↓';

const groups=byProject(results);
const grouped=$('group').checked;
const rows=grouped?[...groups.values()]:results.map(r=>[r]);
$('project-count').textContent=results.length?projectCount(groups)+' in these results.':'';
page=Math.min(page,Math.max(0,Math.ceil(rows.length/PAGE_SIZE)-1));$('count').textContent=results.length.toLocaleString();$('status').textContent=results.length?(grouped?'Expand a project or select a file to see its record.':'Select an application to read its record.'):$('changed').checked?'No changes have been observed in these results since tracking began.':'No matching applications. Try another search or clear the filters.';$('csv').disabled=!results.length;
if(layer)layer.remove();const mapped=results.filter(r=>r.geometry);layer=L.geoJSON(mapped.map(r=>({type:'Feature',geometry:r.geometry,properties:{id:r.id}})),{style:{color:'#164aa3',weight:2,fillOpacity:.12},onEachFeature:(f,l)=>{const r=results.find(r=>r.id===f.properties.id);l.bindTooltip(el('span',r.title));l.on('click',()=>select(r,false,true));}}).addTo(map);highlight.bringToFront();$('fit').disabled=!mapped.length;
$('map-jump').disabled=!mapped.length;
$('map-jump').textContent=mapped.length?'View map ↓':'No mapped files';$('map-caption').textContent=`${mapped.length} Township application outlines in these results. City applications remain in the list; no City location has been guessed.`;
$('results').replaceChildren();for (const files of rows.slice(page*PAGE_SIZE,(page+1)*PAGE_SIZE)) {
  const r=files[0];
  if (grouped && r.project?.trim()) {
    const project=projectResult(files,file=>select(file,true,true),selected,watchlist);
    if (rows.length===1) project.open=true;
    $('results').append(project);
    continue;
  }
  const b=el('button','','result');b.setAttribute('aria-pressed',String(selected===r.id));b.append(el('strong',(watchlist.includes(r.id)?'★ ':'')+r.title),el('small',`${r.jurisdiction} · ${r.community} · ${statusGroup(r)}`),el('small',r.application));b.onclick=()=>select(r,true,true);$('results').append(b);}$('prev').disabled=page===0;$('next').disabled=(page+1)*PAGE_SIZE>=rows.length;$('page-label').textContent=results.length?`${page+1} / ${Math.ceil(rows.length/PAGE_SIZE)}`:'0 / 0';}
function select(r,zoom=false,showDetails=false){selected=r.id;highlight.clearLayers();if(r.geometry){highlight.addData({type:'Feature',geometry:r.geometry});if(zoom)map.fitBounds(highlight.getBounds(),{maxZoom:16,padding:[40,40]});}const d=$('detail');d.replaceChildren(el('span',`${r.jurisdiction} · ${r.community}`,'badge'),el('h2',r.title),el('p',r.description));const dl=el('dl','','detail-grid');for(const [k,v] of [['Published status',r.status],['Application',r.application],['Project',r.project||'Not supplied'],['Application date',r.date?dateLabel(r.date):'See source timeline'],['First observed',dateLabel(r.first_seen)],['Last observed change',r.last_changed?dateLabel(r.last_changed):'No changes recorded']]){const cell=el('div');cell.append(el('dt',k),el('dd',v));dl.append(cell);}d.append(dl);if(r.missing_since)d.append(el('p',`No longer listed in the source since ${dateLabel(r.missing_since)}. Retained for reference; this does not mean cancelled or completed.`,'notice'));const actions=el('div','','actions');if(r.url)actions.append(link('Official application & documents ↗',r.url));const save=el('button',watchlist.includes(r.id)?'★ Remove from saved':'☆ Save application');save.onclick=()=>{watchlist=watchlist.includes(r.id)?watchlist.filter(id=>id!==r.id):[...watchlist,r.id];try{localStorage.setItem(KEY,JSON.stringify(watchlist));}catch{$('status').textContent='Saved for this session only; browser storage is unavailable.';}select(r);};const send=el('button','Share');send.onclick=()=>share({application:r.id});actions.append(save,send);d.append(actions);
if(r.milestones.length){d.append(el('h3','Published application timeline'));const ul=el('ul');for(const v of r.milestones)ul.append(el('li',v));d.append(ul);}if(r.documents.length){d.append(el('h3','Plans & source documents'));const ul=el('ul');for(const doc of r.documents){const li=el('li');li.append(link(doc.title+' ↗',doc.url));ul.append(li);}d.append(ul);}d.append(el('h3','Changes observed by this tool'));if(!r.history.length)d.append(el('p',r.baseline?`Included in the first snapshot on ${dateLabel(data.tracking_started)}. Earlier changes are unknown; the published timeline above is separate.`:`First observed ${dateLabel(r.first_seen)}. No subsequent changes recorded.`));for(const h of [...r.history].reverse()){const block=el('div','','history-item');block.append(el('strong',dateLabel(h.date)));for(const [key,v] of Object.entries(h.changes)){const format=x=>Array.isArray(x)?`${x.length} entries`:String(x??'Not supplied');block.append(el('p',`${key}: ${format(v.before)} → ${format(v.after)}`));}d.append(block);}
render();
if(showDetails){const heading=d.querySelector('h2');heading.tabIndex=-1;heading.focus();heading.scrollIntoView({block:'start'});}
}
function showMatches(){
  const target=results.length?$('result-heading'):$('status');
  target.tabIndex=-1;target.focus();target.scrollIntoView({block:'start'});
}
function filter(){page=0;render();}$('filters').onsubmit=e=>{e.preventDefault();filter();showMatches();};for(const id of ['jurisdiction','community','status-filter','sort','changed','saved','group'])$(id).onchange=filter;function clear(){for(const id of ['query','jurisdiction','community','status-filter'])$(id).value='';$('changed').checked=false;$('saved').checked=false;$('group').checked=false;$('sort').value='date';} $('clear').onclick=()=>{clear();filter();};$('willoughby').onclick=()=>{clear();$('community').value='Willoughby';$('group').checked=true;filter();$('fit').click();showMatches();};$('city-preset').onclick=()=>{clear();$('jurisdiction').value='City';filter();showMatches();};$('fit').onclick=()=>{if(layer?.getBounds().isValid())map.fitBounds(layer.getBounds(),{maxZoom:15,padding:[25,25]});};$('prev').onclick=()=>{page--;render();};$('next').onclick=()=>{page++;render();};$('csv').onclick=()=>download('langley-applications.csv',csv([['municipality','address','project','application','application_date','published_status','community','description','source','first_observed','last_observed_change','no_longer_listed_since','snapshot_retrieved'],...results.map(r=>[r.jurisdiction,r.title,r.project,r.application,r.date,r.status,r.community,r.description,r.url,r.first_seen,r.last_changed,r.missing_since,data.retrieved_at])]),'text/csv');
$('list-jump').onclick=()=>{filter();showMatches();};
$('back-list').onclick=showMatches;
$('back-search').onclick=()=>{$('query').focus();$('filters').scrollIntoView({block:'start'});};
$('map-jump').onclick=()=>{
  filter();
  $('fit').click();
  $('map-tools').focus();
  $('stage-heading').scrollIntoView({block:'start'});
};
function openApplicationSearch() {
  const term = new URLSearchParams(location.hash.slice(1)).get('find-application')?.trim();
  if (!term || !data) return;
  clear();
  $('query').value = term;
  $('group').checked=data.records.some(r=>r.project===term);
  filter();
  showMatches();
}
function restoreSearch(criteria) {
  clear();
  $('query').value=criteria.query;
  for (const [id,value] of [['jurisdiction',criteria.jurisdiction],['community',criteria.community],['status-filter',criteria.status]]) {
    const control=$(id);
    if (value && ![...control.options].some(o=>o.value===value)) control.add(new Option(value+' (no current match)',value));
    control.value=value;
  }
  $('group').checked=true;
  filter();
  showMatches();
}
window.addEventListener('hashchange', openApplicationSearch);
try{const response=await fetch('./data/applications.json');if(!response.ok)throw Error('Snapshot unavailable');data=await response.json();fillSelect('community',data.records.map(r=>r.community));$('total').textContent=data.records.length.toLocaleString();$('snapshot-short').textContent=dateLabel(data.retrieved_at);
$('delay-date').textContent=dateLabel(data.retrieved_at);
$('snapshot-delay').hidden=!checkDelayed(data.retrieved_at);
$('freshness').textContent=`Retrieved ${dateLabel(data.retrieved_at)}. Change tracking began ${dateLabel(data.tracking_started)}.`;$('tracking').textContent=`Tracking began ${dateLabel(data.tracking_started)}. The first snapshot establishes a baseline.`;render();mountSearches(data,params,restoreSearch,r=>select(r,true,true));const id=new URLSearchParams(location.hash.slice(1)).get('application');const r=data.records.find(r=>r.id===id);if(r)select(r,true,true);else openApplicationSearch();}catch(e){$('status').classList.add('error');$('status').textContent='The application snapshot could not load. Please reload or use the official portals below.';}
