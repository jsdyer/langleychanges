export const PAGE_SIZE=40;
export function statusGroup(record) {
  // Retained files still have a status from an earlier snapshot.
  if (record.missing_since) return 'No longer listed';
  const s=record.status.toLowerCase();
  if (/issued|final approval|final reading/.test(s)) return 'Approved / issued';
  if (/complete/.test(s)) return 'Completed';
  if (/cancel|withdraw|expire|reject/.test(s)) return 'Other / closed';
  return 'In progress';
}

export function statusLabel(r) {
  return r.missing_since ? 'No longer listed · Last posted status '+r.status : r.status;
}
export function filterRecords(records,{query='',jurisdiction='',community='',status='',changed=false,saved=false,watchlist=[],sort='date'}={}){const q=query.trim().toLowerCase();return records.filter(r=>(!q||[r.title,r.project,r.application,r.description,r.community].join(' ').toLowerCase().includes(q))&&(!jurisdiction||r.jurisdiction===jurisdiction)&&(!community||r.community===community)&&(!status||statusGroup(r)===status)&&(!changed||r.history.length||(!r.baseline&&r.first_seen)||r.missing_since)&&(!saved||watchlist.includes(r.id))).sort((a,b)=>{const key=sort==='changes'?'last_changed':'date';return (b[key]||'').localeCompare(a[key]||'')||a.title.localeCompare(b.title);});}
export function readWatchlist(value){try{const v=JSON.parse(value);return Array.isArray(v)?v.filter(x=>typeof x==='string').slice(0,1000):[];}catch{return [];}}

export function checkDelayed(retrievedAt, now = Date.now()) {
  const checked = Date.parse(retrievedAt);
  return Number.isFinite(checked) && now - checked > 48 * 60 * 60 * 1000;
}

// The choices count application files even when the list is grouped by project.
export function statusCounts(records) {
  const counts = new Map([['',records.length]]);
  for (const record of records) {
    const key = statusGroup(record);
    counts.set(key, (counts.get(key) || 0) + 1);
  }
  return counts;
}
