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

test('matches inspection leads by area and escapes names in both downloads',()=>{
 const first={id:'B/12/3',properties:{name:'=1+2 <tag>',separated_pairs:12,snapshot:'2025-11-01'},
  geometry:{coordinates:[[80.12,12.91],[80.23,12.98]]}}
 const leads={B:{first,count:4,peripheral:true,ties:2},A:{error:true},C:{count:0}}
 const {html,csv}=actionPlan({...example(20000),leads})
 assert.match(html,/B · Peripheral only/)
 assert.match(html,/&lt;tag&gt;/)
 assert.doesNotMatch(html,/<tag>/)
 assert.ok(html.includes('https://www.openstreetmap.org/#map=18/12.910000/80.120000'))
 const [,a,b,c]=csv.split('\r\n')
 assert.match(a,/Map unavailable/)
 assert.ok(b.includes('"B/12/3","\'=1+2 <tag>","12.910000, 80.120000","12.980000, 80.230000","12","2"'))
 assert.match(c,/No mapped channels/)
})

test('no false map pin for invalid geometry or missing inspection data',()=>{
 const leads={A:{count:2,first:{id:'A1',properties:{},geometry:{coordinates:[[181,91]]}},ties:1},B:{count:1}}
 const {html}=actionPlan({...example(0),leads})
 assert.doesNotMatch(html,/openstreetmap.org\/#map/)
 assert.match(html,/No cut link/)
 assert.match(html,/C · Map unavailable/)
 assert.doesNotMatch(actionPlan(example(0)).html,/Inspection locations/)
})
