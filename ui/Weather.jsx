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
    <div>{data.mm} mm in 15 min ending {clock(data.time)} IST · Average {number(check.current.rate)} mm/h
     {check.limit!==null&&<> · Drain limit ≈ {number(check.limit)} mm/h</>}
     {check.current.exceeded&&<> · {number(check.current.volume)} m³ simulated excess in 15 minutes</>}
    </div>
    <div>{check.first<0?'No hourly forecast exceeds capacity.':
     'First forecast above capacity · Hour ending '+new Date(data.hours[check.first].end).toLocaleString('en-GB',
      {timeZone:'Asia/Kolkata',day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'})+' IST'}</div>
    <span>Regional model · Hypothetical drain · Cannot establish street flooding</span>
   </div>
   <ForecastChart hours={data.hours} check={check}/>
   <p>Example drain · {v.capacity} m³/s · {v.blockage}% blocked · {v.area} ha · {v.runoff}% runoff.
    Each interval assumes steady rain. The 15-minute rate is an hourly equivalent, not a one-hour forecast.</p>
   <small>Hourly forecasts show the hour ending at each time. First interval includes the current hour. Updated {data.fetched.slice(0,10)} at {clock(data.fetched)} IST.</small>
  </>:state==='error'?<p role="alert">Weather unavailable or outdated. Capacity screening paused. Retrying in one minute. <button onClick={()=>retry(n=>n+1)}>Retry now</button></p>:<p>Checking current weather…</p>}
 </section>
}

function ForecastChart({hours,check}){
 const [choice,select]=useState(null)
 const {first,limit}=check
 const peak=Math.max(...hours.map(h=>h.mm))
 const chosen=choice??(first>=0?first:hours.findIndex(h=>h.mm===peak))
 const selected=check.hours[chosen]
 const scale=Math.max(peak,limit??0,.1)*1.12
 const percent=n=>100*n/scale+'%'
 const end=new Date(hours[chosen].end).toLocaleString('en-GB',{
  timeZone:'Asia/Kolkata',day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'})
 return <figure className="rainChart">
  <figcaption>Six-hour rainfall forecast · mm/h</figcaption>
  <div className="rainKey">
   <span>Hourly average</span>
   {limit!==null&&<><span>Above limit</span><span>Drain limit ≈ {number(limit)} mm/h</span></>}
  </div>
  <div className="rainPlot">
   {hours.map((h,i)=>{
    const high=check.hours[i].exceeded
    return <button key={h.end} type="button" aria-pressed={chosen===i}
     aria-label={'Hour ending '+clock(h.end)+' IST, '+h.mm+' mm/h'+(high?', above limit':'')}
     className={high?'over':''} onClick={()=>select(i)}>
     <strong>{number(h.mm)}</strong>
     <span className="rainColumn"><i style={{height:percent(h.mm)}}/></span>
     <span>{clock(h.end)}</span>
     {high&&<b className="weatherExcess">Above limit</b>}
    </button>
   })}
   {limit!==null&&<div className="rainGuide" aria-hidden="true"><i style={{bottom:percent(limit)}}/></div>}
  </div>
  <div className="rainDetail">
   <b>Hour ending {end} IST</b> · {number(selected.rate)} mm/h · {number(selected.volume)} m³ simulated excess
  </div>
 </figure>
}
