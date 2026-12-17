import test from 'node:test'
import assert from 'node:assert/strict'
import {initial} from './scenario.mjs'
import {allocate} from './municipal.mjs'
import {rankForecasts} from './priority.mjs'

const areas=['A','B','C']
const feed=mm=>({mm:200,hours:Array.from({length:6},(_,i)=>({mm,end:String(i)}))})
const wet={A:feed(60),B:feed(60),C:feed(60)}
const drains={A:initial,B:initial,C:initial}
function plan(n,feeds=wet,profiles=drains){
 return allocate(rankForecasts(areas,feeds,profiles),feeds,profiles,n)
}

test('shared budget, before and after volumes, ties and unused funds',()=>{
 const p=plan(20000)
 assert.equal(p.cost,15000)
 assert.equal(p.remaining,5000)
 assert.ok(Math.abs(p.saved-1944)<1e-6)
 assert.ok(p.rows.every(r=>r.name==='Cleaning'))
 assert.equal(plan(5000).ties,3)
 assert.equal(plan(0).cost,0)
 assert.equal(plan(36000).volume,0)
 assert.equal(plan(200000).cost,36000)
})
test('fund the largest benefit and never spend without benefit',()=>{
 assert.equal(plan(5000,wet,{...drains,B:{...initial,area:2}}).ties,3)
 const p=plan(5000,wet,{...drains,B:{...initial,blockage:80}})
 assert.equal(p.rows.find(r=>r.cost).area,'B')
 assert.equal(plan(60000,{A:feed(0),B:feed(0),C:feed(0)}).cost,0)
 assert.equal(plan(4999).cost,0)
})
test('pause on incomplete or unaligned data and reject invalid money',()=>{
 assert.equal(plan(5000,{A:feed(60)}),null)
 const c=feed(60)
 c.hours[0].end='other'
 assert.equal(plan(5000,{...wet,C:c}),null)
 for(const n of [-1,NaN,1.1])assert.throws(()=>plan(n),RangeError)
})
test('spending stays within budget and more money cannot worsen the optimum',()=>{
 let last=Infinity
 for(let n=0;n<=160000;n+=1000){
  const p=plan(n,{A:feed(91),B:feed(54),C:feed(120)})
  assert.ok(p.cost<=n&&p.volume<=last+1e-8)
  assert.equal(p.cost,p.rows.reduce((t,r)=>t+r.cost,0))
  last=p.volume
 }
})

test('next budget uses unspent funds and is the first improvement',()=>{
 for(const budget of [0,4999,20000,33000]){
  const p=plan(budget)
  const {extra,budget:limit,saved}=p.upgrade
  assert.equal(limit,budget+extra)
  assert.equal(plan(limit-1).score,p.score)
  assert.ok(plan(limit).score<p.score)
  assert.equal(saved,p.volume-plan(limit).volume)
 }
 assert.equal(plan(156000).upgrade,null)
})
test('only funded repairs appear, in descending avoided volume per thousand',()=>{
 const p=plan(34000,{A:feed(91),B:feed(54),C:feed(120)})
 assert.ok(p.priorities.length>1)
 assert.equal(p.priorities.length,p.rows.filter(r=>r.cost).length)
 p.priorities.forEach((r,i)=>{
  assert.equal(r.rate,1000*(r.before-r.volume)/r.cost)
  if(i)assert.ok(p.priorities[i-1].rate>=r.rate)
 })
 assert.deepEqual(plan(0).priorities,[])
 const dry=plan(20000,{A:feed(0),B:feed(0),C:feed(0)})
 assert.equal(dry.upgrade,null)
 assert.deepEqual(dry.priorities,[])
})
