import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {cellAt} from './radar.mjs'
const grid=JSON.parse(readFileSync(new URL('./radar-grid.json',import.meta.url)))
test('geographic lookup respects north-first rows and missing values',()=>{
 const g={bounds:[80,12,82,14],rows:['01','34']}
 assert.equal(cellAt(g,14,80),0)
 assert.equal(cellAt(g,13.5,81.5),1)
 assert.equal(cellAt(g,12.5,80.5),3)
 assert.equal(cellAt(g,12.5,81.5),4)
 assert.equal(cellAt(g,13,82),null)
 assert.equal(cellAt(g,12,80),null)
})
test('published October map matches the five audited categories',()=>{
 assert.deepEqual(grid.bounds,[80.184,12.922,80.235,12.989])
 assert.equal(grid.rows.length,148)
 assert.ok(grid.rows.every(r=>r.length===110))
 assert.deepEqual(grid.labels.map((_,i)=>grid.rows.join('').split(String(i)).length-1),[200,11351,4093,311,325])
})

test('WorldCover aligns with radar and retains partial blocks',()=>{
 const water=JSON.parse(readFileSync(new URL('./water-grid.json',import.meta.url)))
 assert.deepEqual(water.bounds,grid.bounds)
 assert.equal(water.rows.length,grid.rows.length)
 const overlap=[0,0,0,0]
 water.rows.forEach((row,y)=>{
  assert.equal(row.length,grid.rows[y].length)
  assert.match(row,/^[0-3]+$/)
  ;[...row].forEach((code,x)=>{if(grid.rows[y][x]==='3')overlap[code]++})
 })
 assert.deepEqual(overlap,[295,8,8,0])
})
