import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {explainChange} from './contributions.mjs'

const {axes,scores}=JSON.parse(readFileSync(new URL('./playground.json',import.meta.url)))
const base=[30,0,2]

test('a shared interaction is split equally between the two changed factors',()=>{
 const binary=[[0,1],[0,1],[0,1]]
 const result=explainChange(binary,[0,0,0,0,0,0,.6,.6],[0,0,0],[1,1,0])
 assert.deepEqual(result.points,[30,30,0])
})

test('both model breakdowns reconcile with all 756 grid scores and reverse signs',()=>{
 for(const model of Object.values(scores)){
  let index=0
  for(const rain of axes[0])for(const height of axes[1])for(const density of axes[2]){
   const current=[rain,height,density]
   const {score,points}=explainChange(axes,model,base,current)
   const reverse=explainChange(axes,model,current,base)
   assert.equal(score,model[index++])
   assert.ok(Math.abs(points.reduce((a,b)=>a+b,0)-(score-model[350])*100)<1e-9)
   points.forEach((v,i)=>{
    if(base[i]===current[i])assert.equal(v,0)
    assert.ok(Math.abs(v+reverse.points[i])<1e-9)
   })
  }
 }
})
