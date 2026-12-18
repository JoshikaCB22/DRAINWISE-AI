import test from 'node:test'
import assert from 'node:assert/strict'
import {frame} from './drainReplay.mjs'
const storm={rain:[20,0,0,0],area:1,runoff:90,storage:1000,elevation:0}
test('replay peaks agree with Python repair fixture for every intervention',()=>{
 const peaks=[14.4,7.2,1.44,12.6,1.8,0]
 for(let i=0;i<6;i++){
  const option={capacity:i<3?.2:.3,blockage:[80,40,8][i%3]}
  const frames=Array.from({length:61},(_,t)=>frame(storm,option,t))
  assert.ok(Math.abs(Math.max(...frames.map(f=>f.depth))-peaks[i])<1e-8)
  frames.forEach(({volume,drained},t)=>assert.ok(Math.abs(volume+drained-12*Math.min(t,15))<1e-8))
 }
})
test('drainage continues after rainfall and road elevation delays ponding',()=>{
 const option={capacity:.2,blockage:80}
 assert.equal(frame(storm,option,14).rate,80)
 assert.equal(frame(storm,option,15).rate,0)
 assert.ok(frame(storm,option,30).flow>0)
 assert.equal(frame(storm,option,60).flow,0)
 assert.equal(frame({...storm,elevation:20},option,15).depth,0)
 assert.equal(frame({...storm,rain:[0,0,0,0]},option,5).flow,0)
})
