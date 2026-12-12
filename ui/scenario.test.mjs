import test from 'node:test'
import assert from 'node:assert/strict'
import {initial,simulate} from './scenario.mjs'
const run=overrides=>simulate({...initial,...overrides})
const close=(a,b)=>assert.ok(Math.abs(a-b)<1e-8)

test('example uses cubic metres and seconds',()=>{
 const r=run({})
 close(r.inflow,.125)
 close(r.available,.09)
 close(r.volume,126)
 close(r.clearVolume,0)
})
test('full blockage retains all incoming runoff in the balance',()=>close(run({blockage:100}).volume,450))
test('no runoff produces no excess',()=>{
 for(const v of [{intensity:0},{runoff:0},{capacity:0,intensity:0}])close(run(v).volume,0)
})
test('equal rates produce zero excess',()=>close(run({intensity:72,blockage:0}).volume,0))
test('duration scales volume only',()=>{
 close(run({duration:120}).volume,252)
 close(run({duration:120}).inflow,.125)
})
test('clearing a small drain can leave excess',()=>close(run({capacity:.1}).clearVolume,90))
test('invalid inputs rejected',()=>{
 for(const v of [{runoff:NaN},{area:0},{capacity:-1},{blockage:101}])assert.throws(()=>run(v),RangeError)
})
