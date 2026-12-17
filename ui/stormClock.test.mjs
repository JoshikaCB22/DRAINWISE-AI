import test from 'node:test'
import assert from 'node:assert/strict'
import {advance,frame} from './stormClock.mjs'
import {summary} from './report.mjs'

const storm={intensity:60,duration:60}
const tick={type:'tick'},toggle={type:'toggle'}
test('replay starts at zero and time stops at the last minute',()=>{
 let state=advance({minute:60,playing:false},60,toggle)
 assert.deepEqual(state,{minute:0,playing:true})
 for(let i=0;i<61;i++)state=advance(state,60,tick)
 assert.deepEqual(state,{minute:60,playing:false})
})
test('seeking pauses and clamps the time',()=>{
 const playing={minute:3,playing:true}
 for(const [minute,expected] of [[-1,0],[25,25],[90,60]]){
  const paused=advance(playing,60,{type:'seek',minute})
  assert.deepEqual(advance(paused,60,tick),{minute:expected,playing:false})
 }
 assert.deepEqual(advance(playing,60,toggle),{minute:3,playing:false})
})
test('jump reaches the first whole minute with at least 50 mm',()=>{
 for(const intensity of [0,30,50,60,71,300]){
  const input={...storm,intensity}
  const {threshold}=frame(input,0)
  if(intensity<50)assert.equal(threshold,null)
  else{
   assert.ok(frame(input,threshold-1).depth<50)
   assert.ok(frame(input,threshold).depth>=50)
  }
 }
})
test('only eligible street colours change when crossing the threshold',()=>{
 const roads=[251,null,250].map(channel_distance_m=>({properties:{terrain:{relative_m:-2},channel_distance_m}}))
 const counts=m=>summary(roads,frame(storm,m).depth)
 assert.equal(counts(49).review,0)
 assert.equal(counts(50).review,1)
 assert.equal(counts(50).unknown,1)
 assert.equal(counts(50).low,1)
})
