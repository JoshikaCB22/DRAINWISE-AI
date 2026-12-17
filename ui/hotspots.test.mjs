import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {distanceToRoad,neighbours,comparePoints} from './hotspots.mjs'

const archive=JSON.parse(readFileSync(new URL('./hotspots.json',import.meta.url)))
test('verified pilot subset and unique keys',()=>{
 const points=Object.values(archive).flat()
 assert.equal(points.length,48)
 assert.equal(new Set(points.map(p=>p.year+'-'+p.id)).size,48)
 assert.deepEqual(points.filter(p=>p.year==='2020').length,8)
 assert.ok(points.every(p=>!('outcome' in p)))
})
test('line interiors, finite ends and collapsed edges',()=>{
 const point={lat:13,lon:80}
 assert.equal(distanceToRoad(point,[[79.99,13],[80.01,13]]),0)
 assert.equal(distanceToRoad(point,[[80,13.001],[80,13.002]]),111.19)
 assert.equal(distanceToRoad(point,[[80,13],[80,13]]),Infinity)
})
test('changing depth and radius preserves missing coverage and ambiguous segments',()=>{
 const roads=[null,260].map((channel_distance_m,id)=>({id:String(id),properties:{
   terrain:{relative_m:-2},channel_distance_m},geometry:{coordinates:[[80,13.0003],[80,13.002]]}}))
 const points=neighbours([{year:'2015',id:19,lat:13,lon:80}],roads)
 assert.deepEqual(comparePoints(points,'2020',50,60),[])
 assert.equal(comparePoints(points,'all',25,60)[0].hits.length,0)
 const result=comparePoints(points,'2015',50,60)[0]
 assert.equal(result.hits.length,2)
 assert.equal(result.unknown,1)
 assert.equal(result.review,1)
 assert.equal(comparePoints(points,'2015',50,49)[0].review,0)
})
