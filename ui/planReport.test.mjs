import test from 'node:test'
import assert from 'node:assert/strict'
import {planReport} from './planReport.mjs'

const s={intensity:60,duration:60,area:1,runoff:75,capacity:.15,budget:20000,target:80}
const options=[
 {name:'No intervention',cost:0,blockage:40,available:.09,volume:126,meets:false},
 {name:'Cleaning',cost:5000,blockage:20,available:.12,volume:18,meets:true},
 {name:'Upgrade',cost:40000,blockage:40,available:.15,volume:0,meets:true}
]

test('preview and least-cost recommendation stay separate',()=>{
 const {csv,html}=planReport(s,{options,selected:1},options[2])
 assert.match(html,/Cleaning · ₹5,000/)
 assert.match(html,/Preview · Upgrade/)
 assert.match(html,/₹20,000 over budget/)
 assert.match(csv,/"18","108","85.714286","Yes","Yes","Yes","No"/)
 assert.equal(csv.split('\r\n').length,4)
})

test('reports distinguish infeasible targets and insufficient budgets',()=>{
 for(const [minimum,reason] of [[null,/No option reaches/],[5000,/Shortfall ₹4,000/]]){
  const report=planReport({...s,budget:1000},{options,selected:null,minimum},options[1])
  assert.match(report.csv,reason)
  assert.match(report.html,reason)
 }
})

test('zero baseline and unsafe text',()=>{
 const zero=options.map(p=>({...p,volume:0,meets:true}))
 zero[1].name='=<img>'
 const {csv,html}=planReport({...s,intensity:0},{options:zero,selected:0},zero[1])
 assert.match(html,/No excess runoff under these settings/)
 assert.match(html,/No baseline excess/)
 assert.doesNotMatch(html,/<img>|Infinity|NaN/)
 assert.match(csv,/"'=<img>"/)
 assert.match(csv,/"0","0","","Yes"/)
})

test('full clearing and the selected partial repair have different benefits',()=>{
 const {html,csv}=planReport(s,{options,selected:1},options[2])
 for(const output of [html,csv]){
  assert.match(output,/Blockage limits drainage/)
  assert.match(output,/108 m³ avoided · 18 m³ remaining/)
 }
 assert.match(html,/avoid 126 m³ and leave 0 m³/)
 assert.match(csv,/"40","126","0"/)
})
test('mixed causes and an affordable fallback are explicit',()=>{
 const storm=options.map(o=>({...o,volume:o.volume+450,meets:false}))
 const {html,csv}=planReport({...s,intensity:120},{options:storm,selected:null,minimum:null},storm[1])
 for(const output of [html,csv]){
  assert.match(output,/both contribute/)
  assert.match(output,/Best affordable option below target · Cleaning/)
 }
 assert.match(html,/avoid 216 m³ and leave 360 m³/)
})
