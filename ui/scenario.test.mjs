import test from 'node:test'
import assert from 'node:assert/strict'
import {initial,simulate,rainfallStatus,weatherScreen} from './scenario.mjs'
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

const status=changes=>rainfallStatus({...initial,...changes})
test('alerts clear below capacity and equality is not overload',()=>{
 close(status({}).limit,43.2)
 assert.equal(status({}).first,44)
 assert.equal(status({intensity:44}).state,'exceeded')
 assert.equal(status({intensity:43}).state,'below')
 assert.equal(status({intensity:72,blockage:0}).state,'at-limit')
 assert.equal(status({blockage:0}).first,73)
 assert.deepEqual(status({duration:360}),status({}))
})
test('zero runoff, unavailable capacity and slider limits',()=>{
 assert.deepEqual(status({runoff:0,capacity:0}),{state:'no-runoff',limit:null,first:null})
 assert.equal(status({blockage:100}).first,1)
 assert.equal(status({blockage:100,intensity:0}).state,'at-limit')
 assert.equal(status({capacity:0}).state,'exceeded')
 assert.equal(status({capacity:5}).first,null)
 assert.equal(status({capacity:1,area:1.2,runoff:100,blockage:0}).first,null)
})
test('first alert matches direct simulation across different catchments',()=>{
 for(const area of [.1,1,3.4,20])for(const runoff of [1,75,100])for(const blockage of [0,40,90,100]){
  const v={area,runoff,blockage}
  const first=Array.from({length:301},(_,i)=>i).find(intensity=>run({...v,intensity}).overload>0)
  assert.equal(status(v).first,first??null)
 }
})

const feed=(mm,hours=[0,0,0,0,0,0])=>({mm,hours:hours.map(mm=>({mm}))})
test('weather uses independent 15-minute and hourly intervals',()=>{
 const data=feed(15,[43.2,44,0,0,55,0])
 const result=weatherScreen(initial,data)
 assert.equal(result.current.rate,60)
 close(result.current.volume,31.5)
 assert.equal(result.first,1)
 assert.deepEqual(result.hours.map(h=>h.exceeded),[false,true,false,false,true,false])
 assert.deepEqual(weatherScreen({...initial,intensity:0,duration:5},data),result)
 assert.equal(weatherScreen(initial,feed(10.8)).current.exceeded,false)
})
test('no slider clipping, false dry defaults or zero-runoff warnings',()=>{
 assert.equal(weatherScreen(initial,feed(100)).current.rate,400)
 assert.equal(weatherScreen({...initial,runoff:0},feed(100)).current.exceeded,false)
 assert.equal(weatherScreen({...initial,blockage:100},feed(0)).first,-1)
 for(const data of [feed(null),feed(1,[]),feed(2,[0,1,2,3,4,-1])])
  assert.throws(()=>weatherScreen(initial,data),RangeError)
})
