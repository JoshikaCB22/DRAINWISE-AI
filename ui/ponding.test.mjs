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
