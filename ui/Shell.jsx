import React from 'react'
import EvaluatorTour from './EvaluatorTour'
import './landing.css'

const paths={
 Overview:'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
 Municipal:'M3 21h18M5 17V9m5 8V9m5 8V9m4 8V9M2 7l10-5 10 5z',
 Map:'M3 6l6-3 6 3 6-3v15l-6 3-6-3-6 3z M9 3v15 M15 6v15',
 Notifications:'M4 17h16l-2-3V9a6 6 0 0 0-12 0v5z M10 20h4',
 Inspections:'M4 4h16v16H4z M8 12l3 3 6-7',
 Observations:'M8 5H5v16h14V5h-3 M8 3h8v4H8z M8 12h8 M8 16h5',
 'Data quality':'M4 3h16v18H4z M8 8h8 M8 12h3 M8 16h2 M13 15l2 2 3-4',
 Simulation:'M3 6h5m4 0h9M3 12h11m4 0h3M3 18h3m4 0h11M8 4h4v4H8zM14 10h4v4h-4zM6 16h4v4H6z',
 Optimization:'M3 19l6-7 4 3 8-10 M14 5h7v7',
 Reports:'M4 20h16 M6 16V9m6 7V4m6 12v-5',
 Administration:'M12 3l8 3v6q0 6-8 10-8-4-8-10V6z M8 12l3 3 5-6',
 Exit:'M10 4H4v16h6 M9 12h12m-5-5 5 5-5 5'
}
export function Icon({name}){
 return <svg width="19" height="19" viewBox="0 0 24 24" aria-hidden="true" stroke="currentColor" strokeWidth="1.7" fill="none" strokeLinejoin="round" strokeLinecap="round"><path d={paths[name]}/></svg>
}
export function Brand(){
 return <div className="brand"><svg width="34" height="34" viewBox="0 0 34 34" aria-hidden="true">{[9,16,23].map(y=><path key={y} stroke="#57e6ce" strokeWidth="3" fill="none" d={'M2 '+y+' q7 -7 15 0 t15 0'}/>)}</svg>Drainwise <em>AI</em></div>
}
export function Welcome({setup=false}){
 function focusAccess(){
  const input=document.querySelector('.sign input')
  input?.focus({preventScroll:true})
  input?.scrollIntoView({block:'center'})
 }
 return <div className="welcome">
  <svg className="contours" aria-hidden="true" viewBox="0 0 700 900" preserveAspectRatio="xMidYMid slice">
   {Array.from({length:47},(_,i)=><path key={i} fill="none" stroke={i%6?'#2ca29e':'#65e0ca'} opacity={i%6?.43:.75}
    d={'M-50 '+(300+i*18)+' C160 '+(170+i*21)+' 240 '+(750+i*6)+' 410 '+(495+i*11)+' S560 '+(130+i*19)+' 790 '+(50+i*15)}/>)}
  </svg>
  <div className="dwMast"><Brand/><span>Chennai pilot</span></div>
  <div className="dwLead">
   <h1>Where does rain<br/><em>collect on roads?</em></h1>
   <p>Explore Chennai’s drainage network, test a storm and find the lowest-cost repair that meets your water-depth target.</p>
   <div className="dwActions">
    <EvaluatorTour preview/>
    <button type="button" onClick={focusAccess}>{setup?'Set up workspace':'Open dashboard'} →</button>
   </div>
   <div className="dwHint">60-second demo · No account needed</div>
  </div>
  <div className="dwHighlights">
   {[
    ['Map','Screen streets','Spot low roads and gaps in drainage coverage.'],
    ['Simulation','Test a storm','Compare two ML models with a simulated water balance.'],
    ['Optimization','Plan repairs','Check six options against a budget.']
   ].map(([icon,title,description])=><div key={title}>
    <Icon name={icon}/><div><b>{title}</b><span>{description}</span></div>
   </div>)}
  </div>
  <div className="locations">Velachery &nbsp; · &nbsp; Pallikaranai &nbsp; · &nbsp; Madipakkam</div>
 </div>
}
export function Sidebar({unread,user,role,page,go,logout}){
 const pages=Object.keys(paths).filter(p=>p!=='Exit'&&(p!=='Administration'||user.role==='admin')&&
  (user.role!=='investigator'||['Overview','Map','Observations'].includes(p)))
 return <aside><Brand/><small>CHENNAI PILOT</small>
  <nav aria-label="Workspace">{pages.map(p=><button key={p} aria-current={p===page?'page':undefined}
   onClick={()=>go(p)}><Icon name={p}/>{p==='Map'?'GIS map':p}{p==='Notifications'&&unread>0&&<span className="noticeBadge">{unread}</span>}</button>)}</nav>
  <div className="identity"><div><b>{user.name}</b><small>{role}</small></div><button onClick={logout}><Icon name="Exit"/>Sign out</button></div>
 </aside>
}
