import test from 'node:test';
import assert from 'node:assert/strict';
import {byProject,capture,compareSearch,readSearches} from '../web/projects.mjs';

const file=(id,fields={})=>({
  id, jurisdiction:'Township', project:'08-23-0220', application:id, title:'208 ST',
  community:'Willoughby',status:'ACTIVE',history:[],documents:[],missing_since:'',
  url:'https://example.org/'+id,...fields
});
const first=records=>({records,retrieved_at:'2026-12-11T02:00:00Z'});
const later=records=>({records,retrieved_at:'2026-12-12T02:00:00Z'});

test('one project update preserves all six files and names both changed records',()=>{
  const files=['DP1','DP2','DP3','SA1','RO1','DV1'].map(id=>file(id));
  const watch=capture(first(files),{community:'Willoughby'});
  assert.deepEqual(readSearches(JSON.stringify([watch])),[watch]);
  assert.deepEqual(compareSearch(watch,later(files)).updates,[]);
  const after=structuredClone(files);
  after[2].status='Issued';
  after[4].missing_since='2026-12-12';
  const {changes,updates}=compareSearch(watch,later(after));
  assert.equal(updates.length,1);
  assert.equal(updates[0].files.length,6);
  assert.equal(updates[0].affected,2);
  assert.deepEqual(updates[0].files.slice(0,2).map(r=>r.id),['DP3','RO1']);
  assert.match(changes.get('DP3')[0],/ACTIVE to Issued/);
  assert.match(changes.get('RO1')[0],/No longer listed/);
});

test('jurisdictions and uncoded files stay distinct even at a shared address',()=>{
  const rows=[file('a'),file('b',{jurisdiction:'City'}),file('c',{project:''}),file('d',{project:' '})];
  assert.equal(byProject(rows).size,4);
  const watch=capture(first(rows),{});
  assert.equal(compareSearch(watch,later(rows.map(r=>({...r,status:'Issued'})))).updates.length,4);
});

test('matching an existing file, adding a file, adding a project and leaving scope are distinct',()=>{
  const watch=capture(first([file('a',{community:'Other'}),file('b',{project:'07'})]),{community:'Willoughby'});
  const after=[file('a'),file('b',{project:'07',community:'Other'}),file('c'),file('d',{project:'09'})];
  const report=compareSearch(watch,later(after));
  assert.match(report.changes.get('a')[0],/New match/);
  assert.match(report.changes.get('b')[0],/No longer matches/);
  assert.match(report.changes.get('c')[0],/Additional application/);
  assert.match(report.changes.get('d')[0],/New project/);
  assert.equal(report.matches.length,3);
  assert.equal(report.updates.length,3);
  assert.equal(compareSearch(capture(later(after),watch.criteria),later(after)).updates.length,0);
});

test('document replacements count at equal length, but reordering alone does not',()=>{
  const docs=['a','b','c'].map(title=>({url:'https://example.org/'+title,title}));
  const watch=capture(first([file('a',{documents:docs.slice(0,2)})]),{});
  const report=documents=>compareSearch(watch,later([file('a',{documents})]));
  assert.equal(report([docs[1],docs[0]]).updates.length,0);
  assert.deepEqual(report(docs.slice(1)).changes.get('a'),['Added document link · c','Removed document link · a']);
});

test('invalid browser storage and earlier captures never imply a disappearance',()=>{
  assert.deepEqual(readSearches('[null, {"criteria":{}}]'),[]);
  assert.deepEqual(readSearches('x'),[]);
  const watch=capture(later([file('a')]),{});
  assert.equal(compareSearch(watch,first([])),null);
});

test('saved status searches flag a listing change without claiming a municipal decision',()=>{
  const a=file('DP101013');
  const absent={...a,missing_since:'2026-12-12'};
  const watch=capture(first([a]),{status:'In progress'});
  const report=compareSearch(watch,later([absent]));
  assert.deepEqual(report.matches,[]);
  assert.deepEqual(report.changes.get(a.id),['No longer matches this search','No longer listed · first observed missing 2026-12-12']);
  const archived=capture(first([absent]),{status:'No longer listed'});
  assert.deepEqual(compareSearch(archived,later([a])).changes.get(a.id),['No longer matches this search','Listed again']);
});
