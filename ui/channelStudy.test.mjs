import test from 'node:test'
import assert from 'node:assert/strict'
import {initial} from './scenario.mjs'
import {channelLinks,clearing} from './channelStudy.mjs'

test('rank only mapped channel links without modifying the map',()=>{
 const link=(id,n)=>({id,geometry:{type:'LineString'},properties:{kind:'channel',separated_pairs:n}})
 const input=[link('b',1),link('a',9),{geometry:{type:'Point'}}]
 assert.deepEqual(channelLinks(input).map(f=>f.id),['a','b'])
 assert.equal(input[0].id,'b')
 assert.deepEqual(channelLinks([]),[])
})
test('full blockage stops flow and clearing may leave excess',()=>{
 const result=clearing({...initial,capacity:.05},100)
 assert.equal(result.passing,0)
 assert.ok(result.after.volume>0)
 assert.ok(Math.abs(result.reduction-180)<1e-9)
})
test('no rain or no capacity means no benefit from clearing',()=>{
 for(const v of [{...initial,intensity:0},{...initial,capacity:0}]){
  const r=clearing(v,60)
  assert.equal(r.reduction,0)
  assert.equal(r.passing,0)
 }
})
test('example changes leave scenario settings untouched',()=>{
 const v=Object.freeze({...initial})
 assert.equal(clearing(v,0).reduction,0)
 assert.ok(Math.abs(clearing(v,40).reduction-126)<1e-9)
 assert.throws(()=>clearing(v,101),RangeError)
})
