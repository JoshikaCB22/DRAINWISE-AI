import test from 'node:test'
import assert from 'node:assert/strict'
import {totals,areaOf,breakdown,matches} from './metrics.mjs'

const rows=[
 {segment:'Velachery/2/1',officer:'sam',status:'assigned',overdue:true},
 {segment:'Velachery/3/1',officer:'sam',status:'completed'},
 {segment:'Madipakkam/4/1',officer:'liz',status:'cancelled'},
 {segment:'Madipakkam/5/1',officer:'liz',status:'in progress'}
]
test('overdue is a subset of open and cancellations do not lower completion',()=>{
 assert.deepEqual(totals(rows),{assigned:1,started:1,completed:1,cancelled:1,overdue:1,open:2,rate:33.3})
 assert.equal(totals([]).rate,null)
 assert.equal(totals([rows[2]]).rate,null)
 assert.equal(totals([rows[0]]).rate,0)
})
test('empty areas and officers without current accounts stay visible',()=>{
 assert.deepEqual(breakdown(rows,['Pallikaranai'],areaOf).map(x=>x.name),['Velachery','Madipakkam','Pallikaranai'])
 assert.equal(breakdown(rows,['liz'],r=>r.officer)[0].name,'sam')
})
test('drill down by exact area or officer',()=>{
 assert.equal(rows.filter(r=>matches(r,{type:'area',name:'Velachery'})).length,2)
 assert.equal(rows.filter(r=>matches(r,{type:'officer',name:'liz'})).length,2)
 assert.equal(rows.filter(r=>matches(r,null)).length,4)
})
