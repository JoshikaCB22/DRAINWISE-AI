import {Welcome} from './Shell'
import React,{useEffect,useState} from 'react'
export const roles={admin:'Administrator',officer:'Municipal officer',investigator:'Field investigator'}
async function call(path,body){
 const response=await fetch('/api/'+path,body?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{})
 const data=await response.json()
 if(!response.ok)throw Error(typeof data.detail==='string'?data.detail:'Check username and password requirements.')
 return data
}
function Credentials({admin=false,submit}){
 return <form onSubmit={async e=>{
  e.preventDefault()
  const form=e.currentTarget
  if(await submit(Object.fromEntries(new FormData(form))))form.reset()
 }}>
 <label>Username<input name="name" required maxLength="50" autoComplete={admin?'off':'username'}/></label>
 <label>Password<input name="password" type="password" minLength="12" maxLength="256" required autoComplete={admin?'new-password':'current-password'}/></label>
 {admin&&<label>Role<select aria-label="Role" name="role">{['investigator','officer','admin'].map(r=><option key={r} value={r}>{roles[r]}</option>)}</select></label>}
 <button>{admin?'Create account':'Sign in'}</button>
 </form>
}
export function Management({user}){
 const [data,set]=useState(null),[note,say]=useState('')
 const [busy,lock]=useState(false),[result,report]=useState('')
 async function importEvent(e){
  e.preventDefault()
  const form=e.currentTarget
  lock(true)
  report('Checking hourly rainfall for all pilot areas…')
  try{
   const event=await call('admin/events',Object.fromEntries(new FormData(form)))
   form.reset()
   report('Imported '+event.storm+' · '+event.hours_per_area+' hours per area. Reload to see it on the dashboard.')
   await manage()
  }catch(error){report(error.message)}finally{lock(false)}
 }
 async function manage(path,body){
  try{
   if(path)await call('admin/'+path,body)
   if(path?.startsWith('datasets/')){location.reload();return}
   set(await call('admin'));say(path?'Saved.':'')
   return true
  }catch(e){say(e.message);return false}
 }
 useEffect(()=>{manage()},[])
 return <section className="accounts"><h2>Users and observation intake</h2>
 <p>Use letters, digits, dots, underscores or hyphens. Start with a letter or digit. Passwords require 12–256 characters.</p>
 <Credentials admin submit={body=>manage('users',body)}/>
 <p role="status">{note}</p>
 {data&&<>
 <button onClick={()=>manage('intake?enabled='+!data.intake,{})}>{data.intake?'Pause':'Resume'} submissions</button>
 <h3>Historical rainfall datasets</h3>
 <p>Import 1–31 completed days in IST. Choose dates outside existing events. Imports are permanent.</p>
 <form onSubmit={importEvent}>
 <label>Event ID<input required name="storm" pattern="[a-z][a-z0-9_\-]{2,39}" title="3–40 lowercase letters, digits, underscores or hyphens. Start with a letter." placeholder="dec2023"/></label>
 <label>Start date<input required type="date" name="start"/></label>
 <label>End date<input required type="date" name="end"/></label>
 <button disabled={busy}>Import rainfall</button>
 </form>
 <p role="status">{result}</p>
 <p>Changing visibility reloads this page and clears unsaved form entries. Files are preserved.</p>
 {Object.entries(data.datasets).map(([id,active])=><div key={id} className="line member">{id}
 <button disabled={busy} onClick={()=>manage('datasets/'+id+'?enabled='+!active,{})}>{active?'Hide':'Show'} {id}</button></div>)}
 <h3>Accounts</h3>
 {data.users.map(u=><div className="line member" key={u.name}><b>{u.name}</b> {roles[u.role]} · {u.active?'Active':'Disabled'}
 {user.name!==u.name&&<button onClick={()=>manage('users/'+u.name+'?active='+!u.active,{})}>{u.active?'Disable':'Enable'}</button>}</div>)}</>}
 </section>
}
function FirstRun({done}){
 const [message,say]=useState('')
 async function setup(e){
  e.preventDefault()
  const {code,password,confirm}=Object.fromEntries(new FormData(e.currentTarget))
  if(password!==confirm){say('Passwords must match.');return}
  try{
   await call('setup',{code:code.trim(),password})
   done()
  }catch(error){say(error.message)}
 }
 return <div className="entry"><Welcome setup/><div className="sign"><div className="accounts login">
  <small>FIRST LAUNCH</small><h1>Set up admin</h1>
  <p>Enter the temporary code from the Docker Compose terminal. Choose a private password for the username admin.</p>
  <form onSubmit={setup}>
   <label>Setup code<input name="code" autoComplete="one-time-code" required/></label>
   <label>New password (12–256 characters)<input type="password" name="password" minLength="12" maxLength="256" required autoComplete="new-password"/></label>
   <label>Confirm password<input type="password" name="confirm" required autoComplete="new-password"/></label>
   <button>Create administrator</button>
  </form><p role="alert">{message}</p>
 </div></div></div>
}
export default function Access({children}){
 const [first,setFirst]=useState(false)
 const [user,set]=useState(undefined),[note,say]=useState('')
 useEffect(()=>{
  let active=true
  async function check(){
   try{
    const u=await call('me')
    if(active){setFirst(false);set(u)}
   }catch{
    const state=await call('setup').catch(()=>({required:false}))
    if(active){setFirst(state.required);set(null)}
   }
  }
  check()
  const id=setInterval(check,30000)
  return ()=>{active=false;clearInterval(id)}
 },[])
 if(user===undefined)return <article>Checking session…</article>
 if(first)return <FirstRun done={()=>{setFirst(false);say('Administrator created. Sign in as admin.')}}/>
 if(!user)return <div className="entry"><Welcome/><div className="sign"><div className="accounts login"><small>LOCAL WORKSPACE</small><h1>Sign in</h1><p>Sign in with your assigned account to open the dashboard.</p>
 <Credentials submit={async body=>{try{set(await call('login',body));say('');return true}catch(e){say(e.message)}}}/>
 <p role="alert">{note}</p>
 <div className="dwScope">Research prototype · Simulated results are for planning and evaluation only. This dashboard does not issue flood warnings.</div></div></div></div>
 async function logout(){
  try{await call('logout',{});set(null)}catch(e){say(e.message)}
 }
 return <React.Fragment key={user.name}>{note&&<p role="alert">{note}</p>}{children(user,logout)}</React.Fragment>
}
