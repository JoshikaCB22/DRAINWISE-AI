import test from 'node:test'
import assert from 'node:assert/strict'
import {inspectionReport,exportCsv} from './inspectionReport.mjs'

const data={today:'2026-12-13',areas:['North','South'],rows:[
 {id:1,officer:'jo',road:' =SUM(A2)',segment:'North/1',status:'assigned',overdue:true},
 {id:2,officer:'jo',road:'Lake, "East"',segment:'North/2',status:'completed',closed:'2026-12-12',notes:'private',evidence:'https://example.org/secret'},
 {id:3,officer:'an',segment:'North/3',status:'cancelled',closed:'2026-12-13'},
 {id:4,officer:'an',segment:'South/4',status:'in progress'}
]}
test('summary and detail share a scope and exclude sensitive fields',()=>{
 const report=inspectionReport(data,{type:'officer',name:'jo'},'all')
 assert.equal(report.rows.length,2)
 assert.deepEqual(report.summary[1],['North',1,0,1,1,1,0,50])
 assert.equal(report.summary[2].at(-1),'')
 const csv=exportCsv(report)
 assert.doesNotMatch(csv,/private|secret|South\/4/)
 assert.ok(csv.includes('"Lake, ""East"""'))
 assert.ok(csv.includes('"\' =SUM(A2)"'))
})
test('filtered report omits misleading completion rates',()=>{
 const report=inspectionReport(data,{type:'area',name:'North'},'overdue')
 assert.deepEqual(report.rows.map(r=>r.id),[1])
 assert.equal(report.summary.length,2)
 assert.doesNotMatch(exportCsv(report,true),/Completion|South/)
 assert.equal(inspectionReport(data,null,'open').rows.length,2)
 assert.equal(inspectionReport(data,{type:'area',name:'South'},'completed').rows.length,0)
})
