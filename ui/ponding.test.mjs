import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {replay} from './ponding.mjs'
const read=name=>JSON.parse(readFileSync(new URL(name,import.meta.url)))
const data=read('./ponding.json')
const metrics=read('../experiments/ponding/metrics.json')

test('all held-out cases reproduce both confusion matrices',()=>{
 const counts=[[[0,0],[0,0]],[[0,0],[0,0]]]
 assert.equal(data.mode,'SIMULATION_ONLY')
 assert.equal(data.sites.length*data.storms.length,metrics.test)
 assert.equal(data.threshold,metrics.threshold_cm)
 assert.ok(data.forest.some((r,i)=>r[2]!==data.boost[i][2]))
 data.storms.forEach((_,s)=>data.sites.forEach((_,i)=>{
  const r=replay(data,s,i)
  assert.ok(r.clearDepth<=r.depth)
  r.models.forEach(({score,cleared,prediction},j)=>{
   assert.ok([score,cleared].every(v=>v>=0&&v<=100))
   counts[j][Number(r.depth>=data.threshold)][prediction]++
  })
 }))
 assert.deepEqual(counts,[metrics.full.confusion,metrics.xgboost.confusion])
})

test('chart values match permutation scores',()=>{
 for(const [name,m] of [['forest',metrics.full],['boost',metrics.xgboost]]){
  assert.deepEqual(data[name+'Drops'],Object.values(m.permutation_f1).map(r=>Number((100*r.mean_drop).toFixed(2))))
 }
})

import {depthPlan} from './ponding.mjs'
const options=[{cost:0,depth:14.4},{cost:5000,depth:7.2},{cost:12000,depth:1.44},{cost:52000,depth:0}]
test('lowest cost meeting the depth target wins even if more funding is available',()=>{
 assert.equal(depthPlan(options,52000,50).pick.cost,5000)
 assert.equal(depthPlan(options,52000,90).pick.cost,12000)
 assert.equal(depthPlan(options,52000,100).pick.cost,52000)
})
test('shortfall, impossible target and zero benefit',()=>{
 const plan=depthPlan(options,6000,90)
 assert.equal(plan.pick.cost,5000)
 assert.equal(plan.cheapest.cost,12000)
 assert.equal(depthPlan(options.slice(0,3),60000,100).cheapest,undefined)
 assert.equal(depthPlan(options,0,100).pick.cost,0)
 assert.equal(depthPlan(options,5000,0).pick.cost,0)
 assert.equal(depthPlan(options.map(o=>({...o,depth:0})),52000,90).pick.cost,0)
 assert.throws(()=>depthPlan(options,-1,80),RangeError)
})
