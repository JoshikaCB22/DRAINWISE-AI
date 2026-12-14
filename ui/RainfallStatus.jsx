import React from 'react'
import {rainfallStatus} from './scenario.mjs'

const titles={
 'no-runoff':'No runoff generated',
 'below':'Below drain capacity',
 'at-limit':'At drain capacity',
 'exceeded':'Drain capacity exceeded'
}

export default function RainfallStatus({v}){
 const {state,limit,first}=rainfallStatus(v)
 return <div className={'rainStatus '+state} role="status" aria-atomic="true">
  <b>Simulation · {titles[state]}</b>
  <div>{limit===null?'Runoff is set to 0%. Rainfall alone cannot trigger an alert.':
   <>Rainfall {v.intensity} mm/h · Capacity limit ≈ {limit.toLocaleString('en-IN',{maximumFractionDigits:4})} mm/h.
    {first===null?' No overload within the slider range.':' First overload setting '+first+' mm/h.'}</>}</div>
  <span>Example drain only · No live flood monitoring</span>
 </div>
}
