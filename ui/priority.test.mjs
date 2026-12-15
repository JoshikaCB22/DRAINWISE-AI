import test from 'node:test'
import assert from 'node:assert/strict'
import {initial} from './scenario.mjs'
import {rankForecasts} from './priority.mjs'

const feed=(rain,mm=0,start=0)=>({mm,hours:Array.from({length:6},(_,i)=>({end:String(start+i),mm:rain}))})
const rank=(feeds,profiles={})=>rankForecasts(['A','B','C'],feeds,profiles,initial)

test('totals omit the overlapping current interval and ties share rank',()=>{
 const {rows}=rank({A:feed(60),B:feed(60,50),C:feed(40,100)})
 assert.deepEqual(rows.map(r=>[r.rank,r.volume]),[[1,756],[1,756],[3,0]])
 assert.equal(rows[2].first,null)
})
test('different profiles and unavailable areas',()=>{
 const {rows,missing}=rank({A:feed(60),C:feed(60)},{A:{...initial,blockage:0}})
 assert.deepEqual(missing,['B'])
 assert.deepEqual(rows.map(r=>r.area),['C','A'])
 assert.equal(rows[0].first,'0')
 assert.equal(rank({}).rows.length,0)
})
test('do not compare different hours',()=>{
 assert.equal(rank({A:feed(60),B:feed(60,0,1)}).aligned,false)
})
