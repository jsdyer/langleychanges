import {filterRecords} from './model.mjs?v=listing';

// A municipal project number can span several files. An address or a blank code
// is never a project identifier, even if multiple files have the same title.
export function projectKey(r) {
  const code=r.project?.trim();
  return JSON.stringify([r.jurisdiction,code?'project':'file',code||r.id]);
}

export function byProject(rows) {
  const groups=new Map();
  for (const r of rows) {
    const key=projectKey(r);
    if (!groups.has(key)) groups.set(key,[]);
    groups.get(key).push(r);
  }
  return groups;
}

export function searchCriteria({query='',jurisdiction='',community='',status=''}) {
  return {query:query.trim(),jurisdiction,community,status};
}

export function capture(data,filters) {
  const criteria=searchCriteria(filters);
  const files=filterRecords(data.records,criteria).map(r=>({
    id:r.id, jurisdiction:r.jurisdiction, project:r.project, application:r.application,
    title:r.title, status:r.status, url:r.url, missing_since:r.missing_since,
    documents:r.documents, historySize:r.history.length
  }));
  // A street result may contain only one of a project's applications. Keep IDs
  // and project keys across the whole archive to detect newly matching files.
  return {
    criteria, observed:data.retrieved_at, files,
    knownIds:data.records.map(r=>r.id), knownProjects:[...byProject(data.records).keys()]
  };
}

const strings = values => Array.isArray(values) && values.every(v=>typeof v==='string');
function validFile(f) {
  return f && strings([f.id,f.jurisdiction,f.project,f.application,f.title,f.status,f.url,f.missing_since])
    && Number.isInteger(f.historySize) && Array.isArray(f.documents)
    && f.documents.every(d=>d && strings([d.title,d.url]));
}
export function readSearches(raw) {
  try {
    const values=JSON.parse(raw);
    return Array.isArray(values) ? values.filter(v=>v && v.criteria &&
      strings([v.criteria.query,v.criteria.jurisdiction,v.criteria.community,v.criteria.status]) &&
      typeof v.observed==='string' && Number.isFinite(Date.parse(v.observed)) &&
      strings(v.knownIds) && strings(v.knownProjects) && Array.isArray(v.files) && v.files.every(validFile)) : [];
  } catch { return []; }
}

function differences(before,after,matching) {
  const changes=[];
  if (!after) return ['Absent from this snapshot'];
  if (!matching) changes.push('No longer matches this search');
  if (!before.missing_since && after.missing_since) changes.push('No longer listed · first observed missing '+after.missing_since);
  if (before.missing_since && !after.missing_since) changes.push('Listed again');
  if (before.status!==after.status) changes.push('Status changed from '+before.status+' to '+after.status);
  if (before.project!==after.project) changes.push('Project code changed from '+(before.project||'unsupplied')+' to '+(after.project||'unsupplied'));
  if (before.title!==after.title) changes.push('Title changed from '+before.title);
  if (before.url!==after.url) changes.push('Official link changed');
  for (const [action,list,other] of [['Added',after.documents,before.documents],['Removed',before.documents,after.documents]]) {
    for (const doc of list) {
      if (!other.some(d=>d.url===doc.url && d.title===doc.title)) changes.push(action+' document link · '+doc.title);
    }
  }
  const history=after.history.slice(before.historySize);
  const fields=new Set(history.flatMap(h=>Object.keys(h.changes)));
  for (const field of ['description','milestones','application','community','date']) {
    if (fields.has(field)) changes.push('Updated '+(field==='date'?'application date':field));
  }
  if (history.length && !changes.length) changes.push('Activity recorded between checks · see file history');
  return changes;
}

export function compareSearch(watch,data) {
  if (Date.parse(data.retrieved_at)<Date.parse(watch.observed)) return null;
  const matches=filterRecords(data.records,searchCriteria(watch.criteria));
  const current=new Map(data.records.map(r=>[r.id,r]));
  const old=new Map(watch.files.map(r=>[r.id,r]));
  const knownIds=new Set(watch.knownIds), knownProjects=new Set(watch.knownProjects);
  const changes=new Map();
  const context=[...matches];
  for (const r of matches) {
    const before=old.get(r.id);
    old.delete(r.id);
    if (before) {
      const diff=differences(before,r,true);
      if (diff.length) changes.set(r.id,diff);
    } else {
      const kind=knownIds.has(r.id)?'New match for this search':
        !r.project?.trim()?'New application without a project code':
        knownProjects.has(projectKey(r))?'Additional application on a known project':'New project in the archive';
      changes.set(r.id,[kind]);
    }
  }
  for (const before of old.values()) {
    const after=current.get(before.id);
    changes.set(before.id,differences(before,after,false));
    context.push(after||before);
  }
  const updates=[];
  for (const group of byProject(context).values()) {
    const affected=group.filter(r=>changes.has(r.id));
    if (affected.length) updates.push({files:[...affected,...group.filter(r=>!changes.has(r.id))],affected:affected.length});
  }
  return {matches,changes,updates};
}
