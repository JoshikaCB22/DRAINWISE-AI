import test from 'node:test'
import assert from 'node:assert/strict'
import {inspectionLead,decisionRows} from './decisions.mjs'

const link=(id,n)=>({id,geometry:{type:'LineString'},properties:{kind:'channel',cut_link:n>0,separated_pairs:n}})
test('ties and peripheral channels remain visible',()=>{
 const r=inspectionLead({features:[link('z',3),link('b',9),link('a',9),link('c',0)],summary:{coverage:'peripheral_only'}})
 assert.equal(r.count,4)
 assert.equal(r.cuts,3)
 assert.equal(r.ties,2)
 assert.equal(r.first.id,'a')
 assert.equal(r.peripheral,true)
})
test('no invented inspection lead for disconnected coverage or redundant links',()=>{
 for(const features of [[],[link('a',0)]])assert.equal(inspectionLead({features}).first,undefined)
})
test('join repairs by area and keep rank ties',()=>{
 const ranking={aligned:true,rows:[{area:'B',rank:1},{area:'A',rank:1}]}
 const result=decisionRows(['A','B'],ranking,{rows:[{area:'A',cost:2},{area:'B',cost:1}]})
 assert.deepEqual(result.map(r=>[r.area,r.repair.cost,r.priority.rank]),[['B',1,1],['A',2,1]])
})
test('unavailable forecasts keep every area visible without fake allocations',()=>{
 for(const aligned of [true,false]){
  const result=decisionRows(['A','B'],{aligned,rows:[{area:'B',rank:1}]},null)
  assert.equal(result.length,2)
  assert.equal(result.filter(r=>r.priority).length,aligned?1:0)
  assert.ok(result.every(r=>!r.repair))
 }
})
