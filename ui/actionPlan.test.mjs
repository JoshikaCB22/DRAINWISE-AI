import test from 'node:test'
import assert from 'node:assert/strict'
import {actionPlan} from './actionPlan.mjs'
import {initial} from './scenario.mjs'
import {rankForecasts} from './priority.mjs'
import {allocate} from './municipal.mjs'

function example(budget,mm=60){
 const areas=['A','B','C']
 const profiles=Object.fromEntries(areas.map(a=>[a,initial]))
 const feeds=Object.fromEntries(areas.map(a=>[a,{fetched:'2026-01-01T18:00:00Z',mm:50,
  hours:Array.from({length:6},(_,i)=>({mm,end:new Date(Date.UTC(2026,0,1,19+i)).toISOString()}))}]))
 const ranking=rankForecasts(areas,feeds,profiles)
 return {feeds,profiles,ranking,plan:allocate(ranking,feeds,profiles,budget)}
}

test('action plan covers three tied areas, totals and midnight in IST',()=>{
 const {html,csv}=actionPlan(example(20000))
 assert.match(html,/₹15,000 allocated from ₹20,000 · ₹5,000 unspent/)
 assert.match(html,/1944 m³ avoided/)
 assert.match(html,/01 Jan 2026, 23:30 – 02 Jan 2026, 05:30 IST/)
 assert.equal(csv.split('\r\n').length,4)
 assert.equal(csv.match(/"Cleaning","5000","756","108","648"/g).length,3)
})
test('distinguishes no excess, insufficient funds and equivalent plans',()=>{
 assert.match(actionPlan(example(0)).html,/No affordable/)
 const dry=actionPlan(example(20000,0))
 assert.match(dry.csv,/No simulated excess/)
 assert.doesNotMatch(dry.html,/NaN|Infinity/)
 assert.match(actionPlan(example(5000)).csv,/3 equally effective/)
 assert.throws(()=>actionPlan({...example(0),plan:null}),/Incomplete/)
})
