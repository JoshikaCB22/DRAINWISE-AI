import test from 'node:test'
import assert from 'node:assert/strict'
import {initial} from './scenario.mjs'
import {compareStorms} from './stormCompare.mjs'

const base={...initial,intensity:30}
const road=(id,distance,edge=false)=>({id,properties:{terrain:{relative_m:-2},channel_distance_m:distance,edge_window:edge}})
const roads=[road('a',251),road('b',250),road('c',null),road('d',300,true)]

test('50 mm triggers review only with complete coverage beyond 250 m',()=>{
 const {streets}=compareStorms(base,{...initial,intensity:50},roads)
 assert.deepEqual(streets,{before:0,after:1,unknown:2,changes:[{road:roads[0],from:'low',to:'review'}]})
})
test('shorter storms can reverse the category',()=>{
 const {streets}=compareStorms(initial,{...initial,duration:30},roads)
 assert.deepEqual(streets.changes,[{road:roads[0],from:'review',to:'low'}])
})
test('clearing a hypothetical drain cannot change a street category',()=>{
 const {change,streets}=compareStorms(initial,{...initial,blockage:0},roads)
 assert.ok(Math.abs(change+126)<1e-8)
 assert.deepEqual(streets.changes,[])
})
test('missing street layers leave the example available',()=>{
 for(const roads of [null,undefined,[]]){
  const result=compareStorms(base,initial,roads)
  assert.equal(result.streets,null)
  assert.equal(result.after.depth,60)
 }
})
