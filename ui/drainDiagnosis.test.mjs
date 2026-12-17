import test from 'node:test'
import assert from 'node:assert/strict'
import {initial,simulate} from './scenario.mjs'
import {diagnose} from './drainDiagnosis.mjs'

for(const [name,settings,kind] of [
 ['default storm',{},'blockage'],
 ['rain above clear capacity',{intensity:120},'mixed'],
 ['unblocked overload',{intensity:120,blockage:0},'capacity'],
 ['zero capacity despite blockage setting',{capacity:0},'capacity'],
 ['at capacity',{capacity:.125,blockage:0},'within'],
 ['dry storm',{intensity:0,blockage:100},'within']
]){
 test(name,()=>{
  const values={...initial,...settings}
  const result=simulate(values)
  const diagnosis=diagnose(result)
  assert.equal(diagnosis.kind,kind)
  const cleared=simulate({...values,blockage:0})
  assert.ok(Math.abs(diagnosis.avoided+cleared.volume-result.volume)<1e-8)
 })
}
