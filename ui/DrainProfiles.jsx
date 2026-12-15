import React,{useEffect,useState} from 'react'
import {initial} from './scenario.mjs'

const path='/api/scenarios/profiles'
const drain=({capacity,blockage,area,runoff})=>({capacity,blockage,area,runoff})

export function useProfiles(user,area,areas){
 const [saved,store]=useState({})
 const [drafts,edit]=useState({})
 const [status,mark]=useState(user.role==='investigator'?'ready':'loading')
 const [saving,lock]=useState(false)
 const [messages,notify]=useState({})
 useEffect(()=>{
  if(status!=='loading')return
  const controller=new AbortController()
  fetch(path,{signal:controller.signal,cache:'no-store'}).then(async response=>{
   if(!response.ok)throw Error()
   const profiles=await response.json()
   if(!controller.signal.aborted){store(profiles);mark('ready')}
  }).catch(()=>{if(!controller.signal.aborted)mark('error')})
  return ()=>controller.abort()
 },[status])
 const values=name=>drafts[name]??{...initial,...saved[name]}
 const v=values(area)
 const byArea=Object.fromEntries(areas.map(name=>[name,values(name)]))
 const dirty=Object.keys(drain(v)).some(k=>v[k]!== (saved[area]??initial)[k])
 function setScenario(next){
  edit(old=>({...old,[area]:next}))
  notify(old=>({...old,[area]:''}))
 }
 async function save(){
  lock(true)
  let message
  try{
   const response=await fetch(path+'/'+encodeURIComponent(area),{method:'PUT',
    headers:{'Content-Type':'application/json'},body:JSON.stringify(drain(v))})
   if(!response.ok)throw Error()
   const profile=await response.json()
   store(old=>({...old,[area]:profile}))
   message='Profile saved.'
  }catch{message='Save failed. Your edits are still available here.'}
  notify(old=>({...old,[area]:message}))
  lock(false)
 }
 return {v,byArea,setScenario,status,retry:()=>mark('loading'),save,saving,dirty,
  restore:()=>setScenario({...v,...drain(saved[area]??initial)}),
  message:messages[area],hasProfile:Boolean(saved[area])}
}

export function ProfilePanel({area,profile}){
 return <section className="evidence" aria-label="Area drainage profile">
  <h3>{area} · Drainage profile</h3>
  <p>Adjust the sliders above. Capacity, blockage, contributing area and runoff apply to this area only. Saving replaces your personal profile. Rainfall and duration stay in this session.</p>
  <div className="line">
   <button className="jump" disabled={profile.saving||(!profile.dirty&&profile.hasProfile)} onClick={profile.save}>Save profile</button>
   <button className="jump" disabled={profile.saving||!profile.dirty} onClick={profile.restore}>{profile.hasProfile?'Restore saved settings':'Restore example settings'}</button>
  </div>
  <p role="status">{profile.saving?'Saving…':profile.message} {profile.dirty?'Unsaved changes':profile.hasProfile?'Using saved profile':'Using example values'}</p>
 </section>
}
