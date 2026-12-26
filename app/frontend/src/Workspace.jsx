import Assistant from './Assistant'
import {useState,useEffect} from 'react'
import {useNavigate,useParams} from 'react-router-dom'
import {Bell,RefreshCw,LogOut} from 'lucide-react'
import {api,roles} from './Accounts'
import {Listings,Publish,Requests,date} from './Food'
import {People,Review,Report,Profile} from './Manage'
import './workspace.css'

const pages={
  ADMIN:['Organizations','People','Listings','Requests','Impact','Activity'],
  FOOD_PROVIDER:['New donation','Listings','Requests'],
  NGO:['Find food','Requests'],
  VOLUNTEER:['Pickups']
}
const panels={Organizations:Review,People,Impact:Report,Listings,'Find food':Listings,'New donation':Publish,
  Requests,Pickups:Requests,Profile,Overview,Notifications,Activity}

function Activity({data}){
  return <div className="panel">{data.logs.map(l=><p key={l.id}>{date(l.created_at)} · User #{l.actor_id} · {l.action} {JSON.stringify(l.details)}</p>)}</div>
}
function Notifications({data,run}){
  return <div className="panel">{data.notes.length?<button className="soft" onClick={()=>run('read')}>Mark all read</button>:<p>No notifications yet.</p>}
    {data.notes.map(n=><p key={n.id}>{!n.read_at&&'● '}{n.message} · {date(n.created_at)}</p>)}</div>
}
function Overview({data:d,go}){
  const count=s=>d.requests.filter(r=>r.status===s).length
  const status=s=>d.items.filter(i=>i.status===s).length
  const users=r=>d.users.filter(u=>u.role===r).length
  const totals={}
  for(const r of d.requests.filter(r=>r.status==='RECEIVED')) totals[r.unit]=(totals[r.unit]||0)+Number(r.quantity)
  const stats=d.role==='ADMIN'?{'Total users':d.accounts,Providers:users('FOOD_PROVIDER'),NGOs:users('NGO'),Volunteers:users('VOLUNTEER'),'Pending review':d.pending,Donations:d.items.length,Completed:status('COMPLETED'),Expired:status('EXPIRED')}:
    d.role==='VOLUNTEER'?{Open:d.requests.filter(r=>r.task==='OPEN').length,Assigned:d.requests.filter(r=>['ACCEPTED','COLLECTED'].includes(r.task)).length,Delivered:d.requests.filter(r=>r.task==='DELIVERED').length}:
    d.role==='NGO'?{Available:status('AVAILABLE'),Requested:d.requests.length,Approved:count('APPROVED'),Received:count('RECEIVED')}:
    {Donations:d.items.length,Available:status('AVAILABLE'),Completed:status('COMPLETED'),'Pending requests':count('PENDING')}
  return <>
    {d.status&&<div className="notice">Verification · {d.status}
      {d.status==='PENDING'&&<p>Your application is awaiting review.</p>}
      {d.reason&&<p>{d.reason}</p>}
      {d.status==='CORRECTIONS'&&<button className="soft" onClick={()=>go('Profile')}>Correct registration</button>}</div>}
    <div className="metrics">{Object.entries(stats).map(([label,n])=><div key={label}>{label}<b>{n}</b></div>)}</div>
    <div className="panel"><h3>{d.organization||d.name}</h3>
      <p>{d.email} · {d.phone}</p><p>{d.address||d.area}</p>
      {d.capacity&&<p>Daily capacity · {d.capacity} · {d.categories.join(', ')}</p>}
      {d.transport&&<p>{d.transport} · {d.availability}</p>}
      {d.document&&<a className="underline" href={'/api/documents/'+d.document}>Registration document ↓</a>}
      {d.role!=='ADMIN'&&Object.entries(totals).map(([unit,n])=><p key={unit}>Redistributed · {+n.toFixed(3)} {unit}</p>)}
    </div>
    <h3>Latest updates</h3><div className="panel">{d.notes.length?d.notes.slice(0,4).map(n=><p key={n.id}>{n.message} · {date(n.created_at)}</p>):<p>No notifications yet.</p>}</div>
  </>
}

export function Dashboard(){
  const [chat,setChat]=useState(false)
  const {role}=useParams(), navigate=useNavigate()
  const [tab,go]=useState('Overview'),[data,setData]=useState(null),[busy,setBusy]=useState(false),[error,fail]=useState(''),[feedback,say]=useState('')
  async function run(path,body,next){
    if(busy)return
    setBusy(true);fail('');say('')
    try{
      if(path)await api.post('/'+path,body)
      if(path==='logout'){navigate('/login',{replace:true});return}
      const profile=await api.get('/dashboard/'+role)
      const workspace=await api.get('/workspace')
      setData({...profile.data,...workspace.data})
      if(next)go(next)
      if(path)say('Changes saved.')
    }catch(e){
      if(e.response?.status===401)navigate('/login',{replace:true})
      else fail(e.response?.data?.detail||'Unable to load data. Please retry.')
    }finally{setBusy(false)}
  }
  useEffect(()=>{run()},[role])
  const Panel=panels[tab]
  const reload=()=>run()
  return <main className="desk">
    <aside>
      <strong>{role==='ADMIN'?'Administrator':roles[role]} dashboard</strong>
      {['Overview',...(pages[role]||[]),'Notifications','Profile'].map(t=>
        <button key={t} disabled={busy} aria-pressed={tab===t} onClick={()=>{go(t);reload()}}>{t}</button>)}
      <button disabled={busy} onClick={()=>run('logout')}><LogOut size={17}/> Sign out</button>
    </aside>
    <section>
      <div className="flex items-center justify-between gap-2">
        <h1>{tab}</h1>
        <button aria-label="Refresh" onClick={reload}><RefreshCw className={busy?'animate-spin':''} size={19}/></button>
        <button className="flex gap-1" onClick={()=>{go('Notifications');reload()}}><Bell size={20}/>{data?.notes.filter(n=>!n.read_at).length}</button>
      </div>
      {error&&<div className="notice" role="alert">{error}</div>}
      {feedback&&<p role="status">{feedback}</p>}
      {!data&&busy&&<p>Loading…</p>}
      {data?.role===role&&<fieldset disabled={busy}>
        {['New donation','Find food'].includes(tab)&&data.status!=='APPROVED'?<p>Organization approval required.</p>:
        <Panel key={tab} data={data} run={run} go={go} discover={tab==='Find food'}/>}
      </fieldset>}
    </section>
    {data?.role===role&&<Assistant key={data.email} role={role} open={chat} setOpen={setChat}/>}
  </main>
}

