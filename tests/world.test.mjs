import {test} from 'node:test';
import assert from 'node:assert/strict';
import {prepare,compare,rank,choose} from '../web/world-model.mjs';
const edition=prepare({counts:{a:[8,0],b:[5,3],c:[4,0]},shared:[[0,1,3,0],[0,2,4,0]]});
const sources={a:{title:'First',jurisdiction:'A'},b:{title:'Second',jurisdiction:'B'},c:{title:'Third',jurisdiction:'C',publisher:'Québec'}};
test('pairwise comparison counts records in the union once',()=>{
  const pair=compare(edition,'a','b');
  assert.equal(pair.shared,3);assert.equal(pair.union,13);assert.equal(pair.left,5);
  assert.equal(pair.similarity,300/13);
  assert.equal(compare(edition,'b','a',0).right,5);
  assert.equal(compare(edition,'b','a',0).left,2);
});
test('unavailable sources, empty denominators and zero shared records stay distinct',()=>{
  assert.equal(compare(edition,'a','missing'),null);
  assert.equal(compare(edition,'a','c',1).similarity,null);
  assert.equal(compare(edition,'c','b').similarity,0);
  assert.equal(compare(edition,'a','a'),null);
  assert.deepEqual(choose(edition,'c','c'),['c','a']);
});
test('rank by overlap and search by jurisdiction or publisher',()=>{
  assert.deepEqual(rank(edition,sources,'a',-1,'','similarity').map(r=>r.second),['c','b']);
  assert.equal(rank(edition,sources,'a',-1,'quebec','b')[0].second,'c');
  assert.equal(rank(edition,sources,'a',-1,'','b')[0].second,'b');
});
