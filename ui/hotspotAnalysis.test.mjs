import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {coverageStats,compareYears} from './hotspotAnalysis.mjs'

test('distinguishes missing roads, missing data and partial screening',()=>{
 assert.deepEqual(coverageStats([
  {hits:[]},{hits:[1],unknown:1},{hits:[1,2],unknown:1,review:1},
  {hits:[1,2],unknown:1,review:0}
 ]),{outside:1,unknown:1,review:1,other:1})
})

test('nearest earlier point wins with stable ID tie break and shared matches',()=>{
 const point=(year,id,lat=13)=>({year,id,lat,lon:80})
 const rows=[point('2015',1,13.001),point('2015',3),point('2015',2),
  point('2020',4),point('2020',5)]
 const result=compareYears(rows,250)
 assert.deepEqual(result.matches.map(m=>m.prior.id),[2,2])
 assert.equal(result.distinct,1)
 assert.equal(compareYears(rows.slice(3),250).matches.length,0)
})

test('pilot comparisons stay within each archive area',()=>{
 const data=JSON.parse(readFileSync(new URL('./hotspots.json',import.meta.url)))
 for(const [area,counts] of Object.entries({
  Velachery:[0,3,6],Madipakkam:[0,0,1],Pallikaranai:[0,0,0]
 }))assert.deepEqual([100,250,500].map(d=>compareYears(data[area],d).matches.length),counts)
 assert.equal(compareYears(data.Velachery,250).distinct,1)
})
