import React,{useEffect,useState} from 'react'

import {weatherScreen} from './scenario.mjs'

const number=x=>x>0&&x<.0001?'<0.0001':x.toLocaleString('en-IN',{maximumFractionDigits:4})
const clock=t=>new Date(t).toLocaleTimeString('en-GB',{timeZone:'Asia/Kolkata',hour:'2-digit',minute:'2-digit'})

export default function Weather({area,v}){
 const [data,setData]=useState(null)
 const [state,setState]=useState('loading')
 const [revision,retry]=useState(0)
 useEffect(()=>{
  const controller=new AbortController()
  let timer
  async function load(){
   setState('loading')
   try{
    const response=await fetch('/api/weather/'+area,{signal:controller.signal,cache:'no-store'})
    if(!response.ok)throw Error()
    const d=await response.json()
    if(controller.signal.aborted)return
    setData(d)
    setState('ready')
    const next=d.refresh_ms
    timer=setTimeout(load,next)
   }catch{
    if(!controller.signal.aborted){
     setState('error')
     timer=setTimeout(load,60000)
    }
   }
  }
  function resume(){
   if(!document.hidden)retry(n=>n+1)
  }
  document.addEventListener('visibilitychange',resume)
  load()
  return ()=>{controller.abort();clearTimeout(timer);document.removeEventListener('visibilitychange',resume)}
 },[area,revision])
 const check=state==='ready'?weatherScreen(v,data):null
 return <section className="weather" aria-live="polite">
  <div className="line"><h2>{area} · Model precipitation</h2>
   <small><a href="https://open-meteo.com/">Open-Meteo</a> · IST · mm</small></div>
  {state==='ready'?<>
   <div className={'rainStatus '+(check.current.exceeded?'exceeded':check.first>=0?'at-limit':'below')}>
    <b>{check.current.exceeded?'Modelled inflow exceeds example capacity':
      check.limit===null?'No runoff configured':'Latest estimate does not exceed example capacity'}</b>
    <div>15-minute average · {number(check.current.rate)} mm/h
     {check.limit!==null&&<> · Drain limit ≈ {number(check.limit)} mm/h</>}
     {check.current.exceeded&&<> · {number(check.current.volume)} m³ simulated excess in 15 minutes</>}
    </div>
    <div>{check.first<0?'No hourly forecast exceeds capacity.':
     'First forecast above capacity · Hour ending '+new Date(data.hours[check.first].end).toLocaleString('en-GB',
      {timeZone:'Asia/Kolkata',day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'})+' IST'}</div>
    <span>Regional model · Hypothetical drain · Cannot establish street flooding</span>
   </div>
   <div className="weatherGrid"><div><small>15 min ending {clock(data.time)}</small><strong>{data.mm} mm</strong></div>
    {data.hours.map((h,i)=><div key={h.end}><small>{clock(h.end)}</small><strong>{h.mm}</strong>
     {check.hours[i].exceeded&&<b className="weatherExcess">Above limit</b>}</div>)}
   </div>
   <p>Example drain · {v.capacity} m³/s · {v.blockage}% blocked · {v.area} ha · {v.runoff}% runoff.
    Each interval assumes steady rain. The 15-minute rate is an hourly equivalent, not a one-hour forecast.</p>
   <small>Hourly forecasts show the hour ending at each time. First interval includes the current hour. Updated {data.fetched.slice(0,10)} at {clock(data.fetched)} IST.</small>
  </>:state==='error'?<p role="alert">Weather unavailable or outdated. Capacity screening paused. Retrying in one minute. <button onClick={()=>retry(n=>n+1)}>Retry now</button></p>:<p>Checking current weather…</p>}
 </section>
}
