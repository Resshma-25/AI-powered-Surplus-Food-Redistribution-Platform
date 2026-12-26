import {BarChart,Bar,XAxis,YAxis,Tooltip,ResponsiveContainer} from 'recharts'
import {Field,date} from './Food'
import Location from './Location'

export function Review({data,run}){
  const choices={PENDING:['APPROVED','CORRECTIONS','REJECTED'],APPROVED:['SUSPENDED'],SUSPENDED:['APPROVED'],REJECTED:['CORRECTIONS'],CORRECTIONS:['APPROVED','REJECTED']}
  return data.organizations.length?data.organizations.map(o=><article className="panel" key={o.id}>
    <small>#{o.id} · {o.status}</small><h3>{o.name}</h3>
    <p>{o.kind} · {o.fssai_number||o.registration_number||'No licence number supplied'}</p>
    <p>{o.contact} · {o.email} · {o.phone}</p>
    <p>{o.address} · {o.latitude}, {o.longitude}</p>
    {o.documents.map(id=><a className="soft" key={id} href={'/api/documents/'+id}>Document #{id} ↓</a>)}
    <p>{o.review_reason}</p>
    <form onSubmit={e=>{e.preventDefault();const status=e.nativeEvent.submitter.value
      if(confirm(status+' · '+o.name+'?'))run('organizations/'+o.id+'/review',{status,reason:e.target.reason.value})}}>
      <Field name="reason" label="Reason (required except for approval)" required={false} maxLength={500}/>
      <div className="actions">{choices[o.status].map(s=><button key={s} className="soft" value={s}>{s}</button>)}</div>
    </form>
    <details><summary>Review history</summary>{data.logs.filter(l=>l.organization_id===o.id).map(l=><p key={l.id}>{date(l.created_at)} · {l.action} · {l.details?.reason}</p>)}</details>
  </article>):<p>No organizations yet.</p>
}

export function People({data,run}){
  return data.users.map(u=><article key={u.id} className="panel">
    <small>#{u.id} · {u.role} · {u.status}</small><h3>{u.full_name}</h3><p>{u.email}</p>
    {u.role!=='ADMIN'&&<button className="soft" onClick={()=>confirm('Change access for '+u.email+'?')&&run('users/'+u.id+'/toggle')}>{u.status==='ACTIVE'?'Suspend':'Restore'}</button>}
  </article>)
}

export function Report({data}){
  const r=data.report
  const chart=Object.entries(r.categories).map(([category,count])=>({category,count}))
  return <div className="panel">
    <button className="soft" onClick={()=>window.print()}>Print or save PDF</button>
    <h3>Donations by category</h3>
    {chart.length?<ResponsiveContainer width="100%" height={240}><BarChart data={chart}>
      <XAxis dataKey="category"/><YAxis allowDecimals={false}/><Tooltip/><Bar dataKey="count" fill="#238257" radius={[6,6,0,0]}/>
    </BarChart></ResponsiveContainer>:<p>No donations yet.</p>}
    <p>{r.pickups} deliveries · {r.uncollected} fully uncollected listings</p>
    <p>{r.forecast!=null?'Estimated listings tomorrow · '+r.forecast:'Forecast starts after 100 listings across 30 active days.'}</p>
    {Object.entries({offered:'Quantities offered',received:'Redistributed',statuses:'Donation status',participation:'NGO receipts',volunteers:'Volunteer deliveries',weekdays:'Activity by weekday',hours:'Activity by hour (IST)',areas:'Most active pickup addresses'}).map(([key,label])=>
      <details open key={key}><summary>{label}</summary>
        {(key==='areas'?r.areas:Object.entries(r[key])).map(([name,n])=><p key={name}>{name} · {n}</p>)}
      </details>)}
  </div>
}

export function Profile({data,run}){
  return <>
    {data.status==='CORRECTIONS'&&<form className="panel" onSubmit={e=>{e.preventDefault();run('resubmit',new FormData(e.target),'Overview')}}>
      <h3>Correct registration</h3><p>{data.reason}</p>
      <Field label="Organization" name="name" defaultValue={data.organization}/>
      <Field label="Address" name="address" defaultValue={data.address}/>
      <Field label="Registration or FSSAI number" name="number" defaultValue={data.number}/>
      <Field label="Replacement document" name="document" type="file" accept=".pdf,.jpg,.png,.jpeg"/>
      <button className="cta">Resubmit for review</button>
    </form>}
    <form className="panel" onSubmit={e=>{e.preventDefault()
      const profile=Object.fromEntries(new FormData(e.target))
      if(data.role==='NGO')profile.available=e.target.available.checked
      run('settings',profile,'Overview')}}>
      <h3>{data.email}</h3>
      <Field name="full_name" label="Contact name" defaultValue={data.name}/>
      <Field name="phone" label="Phone" defaultValue={data.phone}/>
      {data.role==='VOLUNTEER'&&<>
        <Field name="service_area" label="Service area" defaultValue={data.area}/>
        <Field name="availability" label="Availability (enter Unavailable to pause suggestions)" defaultValue={data.availability}/>
        <Field name="transport" label="Transport" defaultValue={data.transport}/>
        <Location initial={data.location}/>
      </>}
      {data.role==='NGO'&&<label><input name="available" type="checkbox" defaultChecked={data.available}/> Available to receive food</label>}
      <button className="cta">Save changes</button>
    </form>
  </>
}
