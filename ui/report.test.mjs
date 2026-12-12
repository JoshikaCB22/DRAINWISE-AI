import test from 'node:test'
import assert from 'node:assert/strict'
import {ranking,summary,filterRows,csv} from './report.mjs'

function road(id,relative,distance=300,name='A'){
 return {id,properties:{area:'Velachery',name,channel_distance_m:distance,terrain:{relative_m:relative}}}
}
const roads=[road('x',-2),road('z',-5),road('y',-6,null),road('a',-2)]
test('rank only eligible priority segments with deterministic ties',()=>{
 assert.deepEqual(ranking(roads,60).map(r=>[r.id,r.rank]),[['z',1],['a',2],['x',3],['y',null]])
 assert.ok(ranking(roads,49).every(r=>r.rank===null))
})
test('unknown coverage is excluded',()=>{
 assert.deepEqual(summary(roads,60),{review:3,low:0,unknown:1,other:0,total:4,eligible:3})
})
test('ID search preserves global ranks',()=>{
 assert.equal(filterRows(ranking(roads,60),'Velachery','review',' X ')[0].rank,3)
})
test('CSV quotes names, neutralizes formula prefixes and retains signed numbers',()=>{
 const rows=ranking([road('x',-3,310,'=bad,"name"')],60)
 const text=csv(rows,{intensity:60,duration:60})
 assert.ok(text.includes("'=bad,"+'""name""'))
 assert.ok(text.includes('"-3"'))
})
