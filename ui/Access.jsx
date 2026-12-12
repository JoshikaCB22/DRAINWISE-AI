import React,{useEffect,useState} from 'react'
const roles={admin:'Administrator',officer:'Municipal officer',investigator:'Field investigator'}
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
function Management({user}){
 const [data,set]=useState(null),[note,say]=useState('')
 async function manage(path,body){
  try{
   if(path)await call('admin/'+path,body)
   if(path?.startsWith('datasets/')){location.reload();return}
   set(await call('admin'));say(path?'Saved.':'')
   return true
  }catch(e){say(e.message);return false}
 }
 useEffect(()=>{manage()},[])
 return <details className="accounts"><summary>Manage users and observation intake</summary>
 <p>Use letters, digits, dots, underscores or hyphens. Start with a letter or digit. Passwords require 12–256 characters.</p>
 <Credentials admin submit={body=>manage('users',body)}/>
 <p role="status">{note}</p>
 {data&&<>
 <button onClick={()=>manage('intake?enabled='+!data.intake,{})}>{data.intake?'Pause':'Resume'} submissions</button>
 <h3>Historical rainfall datasets</h3>
 <p>Changing visibility reloads this page and clears unsaved form entries. Files are preserved.</p>
 {Object.entries(data.datasets).map(([id,active])=><div key={id} className="line member">{id}
 <button onClick={()=>manage('datasets/'+id+'?enabled='+!active,{})}>{active?'Hide':'Show'} {id}</button></div>)}
 <h3>Accounts</h3>
 {data.users.map(u=><div className="line member" key={u.name}><b>{u.name}</b> {roles[u.role]} · {u.active?'Active':'Disabled'}
 {user.name!==u.name&&<button onClick={()=>manage('users/'+u.name+'?active='+!u.active,{})}>{u.active?'Disable':'Enable'}</button>}</div>)}</>}
 </details>
}
export default function Access({children}){
 const [user,set]=useState(undefined),[note,say]=useState('')
 useEffect(()=>{
  let active=true
  const check=()=>call('me').then(u=>{if(active)set(u)}).catch(()=>{if(active)set(null)})
  check()
  const id=setInterval(check,30000)
  return ()=>{active=false;clearInterval(id)}
 },[])
 if(user===undefined)return <article>Checking session…</article>
 if(!user)return <article className="accounts login"><h1>Drainwise AI</h1><p>Chennai drainage atlas · Local pilot</p>
 <Credentials submit={async body=>{try{set(await call('login',body));say('');return true}catch(e){say(e.message)}}}/>
 <p role="alert">{note}</p></article>
 return <><div className="accounts userbar"><div className="line"><b>{user.name} · {roles[user.role]}</b>
 <button onClick={async()=>{try{await call('logout',{});set(null)}catch(e){say(e.message)}}}>Sign out</button></div>
 {note&&<p>{note}</p>}{user.role==='admin'&&<Management user={user}/>}</div>
 <React.Fragment key={user.name}>{children(user)}</React.Fragment></>
}
