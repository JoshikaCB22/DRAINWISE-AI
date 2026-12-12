import React,{useEffect,useState} from 'react'

const clock=t=>new Date(t).toLocaleTimeString('en-GB',{timeZone:'Asia/Kolkata',hour:'2-digit',minute:'2-digit'})

export default function Weather({area}){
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
    const next=d.refresh_ms+500
    timer=setTimeout(load,next)
   }catch{
    if(!controller.signal.aborted){
     setState('error')
     timer=setTimeout(load,60000)
    }
   }
  }
  load()
  return ()=>{controller.abort();clearTimeout(timer)}
 },[area,revision])
 return <section className="weather" aria-live="polite">
  <div className="line"><h2>{area} · Model precipitation</h2>
   <small><a href="https://open-meteo.com/">Open-Meteo</a> · IST · mm</small></div>
  {state==='ready'?<>
   <div className="weatherGrid"><div><small>15 min ending {clock(data.time)}</small><strong>{data.mm} mm</strong></div>
    {data.hours.map(h=><div key={h.end}><small>{clock(h.end)}</small><strong>{h.mm}</strong></div>)}
   </div>
   <small>Hourly forecasts show the hour ending at each time. First interval includes the current hour. Updated {data.fetched.slice(0,10)} at {clock(data.fetched)} IST.</small>
  </>:state==='error'?<p role="alert">Weather unavailable or outdated. Retrying in one minute. <button onClick={()=>retry(n=>n+1)}>Retry now</button></p>:<p>Checking current weather…</p>}
 </section>
}
