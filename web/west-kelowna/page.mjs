import {checkDelayed} from '../model.mjs?v=3';

document.querySelector('#permit-delay').hidden = !checkDelayed(document.querySelector('#source-date').dateTime);
const search = document.querySelector('#permit');
const status = document.querySelector('#status');
const output = document.querySelector('#results');
const count = document.querySelector('#count');
const pages = document.querySelector('#pages');
const previous = document.querySelector('#previous');
const next = document.querySelector('#next');
const query = new URLSearchParams(location.search);
const layer = 'https://gis.westkelownacity.ca/arcgis/rest/services/Public/BuildingPermits/FeatureServer/0/query';
const initialPermit = (query.get('permit') ?? '').slice(0,80);
if (!search.value) search.value = initialPermit;
const pageSize = 20;
let offset = 0;

function add(parent, tag, text) {
  const node = document.createElement(tag);
  node.textContent = text;
  parent.append(node);
  return node;
}

function card(parent, id, rows, events) {
  const article = add(parent, 'article', '');
  const heading = add(article, 'h3', '');
  add(heading, 'a', id).href = '?' + new URLSearchParams({permit:id});
  if (!rows) add(article, 'p', 'No longer listed in the city layer.');
  for (const [state, type, work, entered, final, expiration, n] of rows ?? []) {
    add(article, 'p', [state || 'Unreported status', type, work].filter(Boolean).join(' · '));
    const dates = add(article, 'dl', '');
    for (const [label, value] of [['Date entered',entered],['Date finalled',final],['Expiration date',expiration],['Matching source rows',String(n)]]) {
      add(dates, 'dt', label); add(dates, 'dd', value || 'Unreported');
    }
  }
  const details = add(article, 'details', '');
  add(details, 'summary', 'Observed status history');
  const list = add(details,'ul','');
  for (const [stamp, statuses] of [...events].reverse()) add(list,'li',stamp.slice(0,19).replace('T',' ')+' UTC · '+(statuses.join(' / ') || 'No longer listed'));
  const params = new URLSearchParams({where:`WKFileNo='${id.replaceAll("'","''")}'`,outFields:'WKFileNo,Status,Type,WorkClass,dateEntered,dateFinalled,dateExpiration',returnGeometry:'false',f:'pjson'});
  add(article, 'a', 'City record for '+id).href = layer+'?'+params;
}

try {
  const response = await fetch('../data/west-kelowna.json');
  if (!response.ok) throw new Error('Source unavailable');
  const {files, history: observations} = await response.json();
  const statuses = new Set(Object.values(files).flatMap(rows => rows.map(r => r[0] || 'Status unavailable')));
  for (const text of [...statuses].sort()) status.add(new Option(text,text));
  status.add(new Option('No longer listed','removed'));
  if ([...status.options].some(o => o.value === query.get('status'))) status.value = query.get('status');
  const keys = Object.keys(observations).sort((a,b) => {
    const entered = id => (files[id] ?? []).map(row => row[3] || '').sort().at(-1) || '';
    return entered(b).localeCompare(entered(a)) || b.localeCompare(a);
  });
  function render(updateUrl) {
    const term = search.value.trim().toLowerCase();
    const matches = keys.filter(id => {
      if (!id.toLowerCase().includes(term)) return false;
      if (status.value === 'removed') return !files[id];
      return !status.value || files[id]?.some(row => (row[0] || 'Status unavailable') === status.value);
    });
    const batch = matches.slice(offset, offset+pageSize);
    output.replaceChildren();
    count.textContent = matches.length ? `${matches.length.toLocaleString('en-CA')} matching file${matches.length===1?'':'s'} · Showing ${offset+1}–${offset+batch.length} by latest entry date.` : 'No matching files in this snapshot history.';
    for (const id of batch) card(output,id,files[id],observations[id]);
    pages.hidden = matches.length <= pageSize; previous.disabled = offset===0; next.disabled = offset+pageSize>=matches.length;
    if (updateUrl) {
      const params = new URLSearchParams();
      if (term) params.set('permit', search.value.trim());
      if (status.value) params.set('status',status.value);
      history.replaceState(null,'',location.pathname + (params.size ? '?'+params : ''));
    }
  }
  document.querySelector('#filters').addEventListener('submit', event => {event.preventDefault(); offset=0; render(true);});
  for (const [element, ev] of [[search,'input'],[status,'change']]) element.addEventListener(ev, ()=>{offset=0;render(true);});
  previous.addEventListener('click',()=>{offset-=pageSize;render(false);});
  next.addEventListener('click',()=>{offset+=pageSize;render(false);});
  render(search.value !== initialPermit);
} catch {
  count.textContent = 'The permit lookup could not load. The source example and city link are available below.';
}
