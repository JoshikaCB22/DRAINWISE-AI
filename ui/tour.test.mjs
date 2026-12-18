import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {position,example,stops} from './tour.mjs'
const data=JSON.parse(readFileSync(new URL('./ponding.json',import.meta.url)))
test('one-minute walkthrough and synchronized storm clock',()=>{
 assert.deepEqual(stops.map(t=>position(t).step),[0,1,2,3,3])
 assert.equal(position(36).minute,30)
 assert.equal(position(60).fraction,1)
})
test('same fictional site and storm drive predictions, replay and repair choice',()=>{
 const {plan,result}=example(data)
 assert.equal(result.total,90)
 assert.equal(plan.baseline,result.depth)
 assert.equal(plan.pick.cost,12000)
 assert.equal(plan.pick.name,'Desilting')
 assert.ok(plan.pick.depth<=plan.limit)
 assert.ok(!plan.rows[1].meets)
})
