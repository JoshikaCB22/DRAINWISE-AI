import test from 'node:test'
import assert from 'node:assert/strict'
import {repairChoices} from './repairChoices.mjs'

const options=[{cost:0,volume:126},{cost:5000,volume:18},{cost:12000,volume:0},{cost:40000,volume:0}]
test('honours the minimum-cost target rather than spending all the money',()=>{
 const {pick,choices}=repairChoices({options,selected:1,minimum:5000},20000)
 assert.equal(pick.remaining,15000)
 assert.equal(pick.saved,108)
 assert.equal(choices[3].remaining,-20000)
})
test('best affordable improvement and funding gap when the target is missed',()=>{
 const {pick,shortfall}=repairChoices({options,selected:null,minimum:12000},5000)
 assert.equal(pick.index,1)
 assert.equal(shortfall,7000)
})
test('zero budget can keep the baseline',()=>{
 const {pick,shortfall}=repairChoices({options,selected:null,minimum:5000},0)
 assert.equal(pick.index,0)
 assert.equal(shortfall,5000)
})
test('unreachable target preserves a null gap and uses cheapest tie',()=>{
 const {pick,shortfall}=repairChoices({options:options.map(p=>({...p,volume:p.volume+1})),selected:null,minimum:null},50000)
 assert.equal(pick.cost,12000)
 assert.equal(shortfall,null)
})
