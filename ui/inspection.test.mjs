import test from 'node:test'
import assert from 'node:assert/strict'
import {crossings,shortlist} from './inspection.mjs'
const grid={bounds:[0,0,3,2],rows:['134','313']}
const water={rows:['000','120']}
test('crosses between vertices, clips outside and deduplicates return trip',()=>{
 const result=crossings([[-1,1.5],[4,1.5],[-1,1.5]],grid,water)
 assert.equal(result.length,1)
 assert.deepEqual(result[0].point,[1.5,1.5])
 assert.equal(crossings([[0,1.5],[3,1.5]],grid,water,'4').length,1)
})
test('corner contact and zero length do not qualify',()=>{
 assert.equal(crossings([[0,2],[1,1],[1,1],[2,0]],grid,water).length,0)
})
test('unknown channels, boundary coverage and mapped water prevent three-check designation',()=>{
 function make(id,props={},coordinates=[[0,1.5],[3,1.5]]){
  return {id,geometry:{coordinates},properties:{terrain:{relative_m:-2},channel_distance_m:251,...props}}
 }
 const rows=shortlist([make('a',{channel_distance_m:null}),make('b',{edge_window:true}),make('c',{},[[0,.5],[1,.5]]),make('d'),make('e',{channel_distance_m:250})],grid,water)
 assert.equal(rows.length,5)
 assert.deepEqual(rows.filter(r=>r.check).map(r=>r.road.id),['d'])
})
