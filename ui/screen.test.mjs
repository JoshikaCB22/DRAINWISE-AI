import test from 'node:test'
import assert from 'node:assert/strict'
import {screen,explain} from './screen.mjs'

const road={terrain:{relative_m:-2},channel_distance_m:251,edge_window:false}
test('both rainfall and distance must meet the filter',()=>{
 assert.equal(screen(road,50),'review')
 assert.equal(screen(road,49),'low')
 assert.equal(screen({...road,channel_distance_m:250},60),'low')
 assert.equal(screen({...road,terrain:{relative_m:-1.99}},60),'other')
})
test('unknown overrides review',()=>{
 for(const patch of [{edge_window:true},{channel_distance_m:null},{terrain:{relative_m:null}}])
  assert.equal(screen({...road,...patch},100),'unknown')
})
test('selected street explanation changes with rainfall',()=>{
 assert.match(explain(road,60),/Review first.*2 m below.*251 m.*60 mm/)
 assert.match(explain(road,0),/Relative low/)
})
