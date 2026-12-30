import test from 'node:test';import assert from 'node:assert/strict';import {filterRecords,statusGroup,statusCounts,readWatchlist,checkDelayed} from '../web/model.mjs';
const a={id:'a',title:'208 Street',project:'1',application:'DP1',description:'Rental homes',community:'Willoughby',jurisdiction:'Township',status:'ACTIVE',date:'2026-01-01',history:[],baseline:true,first_seen:'2026-11-18',last_changed:'',missing_since:''};
test('first snapshot is not a change or new application',()=>assert.equal(filterRecords([a],{changed:true}).length,0));
test('filters compose and saved IDs are exact',()=>{assert.equal(filterRecords([a],{query:'rental',community:'Willoughby',saved:true,watchlist:['a']}).length,1);assert.equal(filterRecords([a],{saved:true,watchlist:['ab']}).length,0);assert.equal(filterRecords([a],{jurisdiction:'City'}).length,0);});
test('published status is grouped without changing the original',()=>{const r={...a,status:'Development Permit issued – March 31, 2026'};assert.equal(statusGroup(r),'Approved / issued');assert.match(r.status,/March/);});
test('bad local storage cannot break browsing',()=>{assert.deepEqual(readWatchlist('bad'),[]);assert.deepEqual(readWatchlist('{"x":1}'),[]);assert.deepEqual(readWatchlist('["a",42]'),['a']);});
test('delay notice starts after two missed daily application checks',()=>{
 const stamp='2026-12-11T10:53:10Z', deadline=Date.parse('2026-12-13T10:53:10Z');
 assert.equal(checkDelayed(stamp,deadline),false);
 assert.equal(checkDelayed(stamp,deadline+1),true);
});

test('counts on the map represent files in the other filters, including uncoded ones',()=>{
  const rows=[a,{...a,status:'Completed'}, {...a,project:'',status:'Permit issued'}, {...a,community:'Aldergrove',status:'Cancelled'}];
  const counts=statusCounts(filterRecords(rows,{community:'Willoughby'}));
  assert.equal(counts.get(''),3);
  assert.equal(counts.get('In progress'),1);
  assert.equal(counts.get('Completed'),1);
  assert.equal(counts.get('Approved / issued'),1);
  assert.equal(statusCounts([]).get(''),0);
});

test('missing files keep their last posted status out of current status counts',()=>{
  const missing={...a,id:'b',missing_since:'2026-12-08'};
  const archived={...missing,id:'c',status:'Development Permit issued'};
  const rows=[a,missing,archived];
  const counts=statusCounts(rows);
  assert.equal(counts.get(''),3);
  assert.equal(counts.get('In progress'),1);
  assert.equal(counts.get('No longer listed'),2);
  assert.equal(counts.has('Approved / issued'),false);
  assert.deepEqual(filterRecords(rows,{status:'In progress'}),[a]);
  assert.deepEqual(filterRecords(rows,{status:'No longer listed',query:'208'}),[missing,archived]);
  assert.equal(missing.status,'ACTIVE');
  assert.equal(statusGroup({...archived,missing_since:''}),'Approved / issued');
});
