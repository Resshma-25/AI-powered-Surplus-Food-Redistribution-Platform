import {useState} from 'react'
import {FileDown} from 'lucide-react'
import Location,{Directions} from './Location'
import {api} from './Accounts'

export const date=value=>value?new Date(value).toLocaleString('en-IN',{dateStyle:'medium',timeStyle:'short'}):'—'
export const amount=(n,unit)=>Number(n)+' '+unit
export function Field({label,name,type='text',...props}){
  return <label>{label}<input name={name} type={type} required maxLength={100} {...props}/></label>
}
function Suggestions({rows}){
  return rows?.length?<ul>{rows.map((r,i)=><li key={i}><strong>{r.name}</strong> · {r.reason}</li>)}</ul>:null
}
export function Publish({data,run}){
  const [hint,setHint]=useState('')
  async function check(form){
    const file=form.image.files[0]
    if(!file||!form.description.value)return setHint('Add an image and a description first.')
    const input=new FormData()
    input.set('image',file)
    input.set('description',form.description.value)
    setHint('Checking…')
    try{
      const {data}=await api.post('/recognize',input)
      setHint(data.category+' · '+data.confidence+' confidence. '+data.comparison+' Confirm by typing the correct category below.')
    }catch(e){setHint(e.response?.data?.detail||'Enter the category manually.')}
  }
  function submit(e){
    e.preventDefault()
    const input=new FormData(e.target), body=Object.fromEntries(input)
    for(const key of ['prepared_at','pickup_deadline','use_by'])body[key]=new Date(body[key]).toISOString()
    body.manually_verified=true
    const form=new FormData()
    if(body.image.size)form.set('image',body.image)
    delete body.image
    form.set('profile',JSON.stringify(body))
    run('donations',form,'Listings')
  }
  return <form className="panel" onSubmit={submit}>
    <Field name="name" label="Food name"/>
    <Field name="description" label="Description and ingredients" maxLength={500}/>
    <Field name="image" type="file" label="Food photo · JPEG or PNG, up to 5 MiB" accept="image/jpeg,image/png" required={false}/>
    <button type="button" className="soft" onClick={e=>check(e.target.form)}>Send photo and description to Gemini for a suggestion</button>
    <p>{hint} Images cannot establish food safety.</p>
    <div className="pair"><Field name="category" label="Food category"/>
      <label>Diet<select name="diet">{['Vegetarian','Non-vegetarian','Vegan','Contains egg'].map(s=><option key={s}>{s}</option>)}</select></label>
      <Field name="quantity" label="Quantity" type="number" step="0.001" min="0.001"/>
      <label>Unit<select name="unit"><option>kg</option><option>meals</option><option>litres</option></select></label>
      <Field name="storage" label="Storage conditions and temperature"/>
      <Field name="allergens" label="Known allergens"/>
      <Field type="datetime-local" name="prepared_at" label="Prepared"/>
      <Field type="datetime-local" name="pickup_deadline" label="Collect before"/>
      <Field type="datetime-local" name="use_by" label="Use by"/>
      <Field name="address" label="Pickup address" defaultValue={data.location.address} maxLength={500}/>
    </div>
    <Location initial={data.location}/>
    <label><input type="checkbox" required/> I checked this food manually. It is unserved, correctly stored and labelled, with original packaging labels retained where applicable.</label>
    <button className="cta">Publish donation</button>
  </form>
}

export function Listings({data,run,discover}){
  const [search,set]=useState(''),[category,filter]=useState(''),[min,limit]=useState('')
  const ngo=data.role==='NGO'
  const rows=data.items.filter(i=>(!discover||i.status==='AVAILABLE')&&
    (i.name+' '+i.address+' '+i.provider).toLowerCase().includes(search.toLowerCase())&&
    (!category||i.category===category)&&(!min||Number(i.remaining)>=Number(min)))
    .sort((a,b)=>(a.km??Infinity)-(b.km??Infinity))
  return <>
    <div className="filters"><input aria-label="Search" placeholder="Food, provider or location" value={search} onChange={e=>set(e.target.value)}/>
      <select aria-label="Category" value={category} onChange={e=>filter(e.target.value)}><option value="">All categories</option>
        {[...new Set(data.items.map(i=>i.category))].map(s=><option key={s}>{s}</option>)}</select>
      <input type="number" aria-label="Minimum quantity" placeholder="Min quantity" min="0" value={min} onChange={e=>limit(e.target.value)}/></div>
    {!rows.length&&<p>No matching donations.</p>}
    {rows.map(i=>{
      const req=data.requests.find(r=>r.donation_id===i.id)
      return <article className="panel" key={i.id}>
        {i.image&&<img className="foodpic" loading="lazy" src={'/api/images/'+i.image} alt={i.name}/>}
        <small>{i.status} · {i.category} {i.km!=null&&' · '+i.km+' km'}</small>
        <h3>{i.name}</h3><p>{i.provider} · {i.address}</p>
        <b>{amount(i.remaining,i.unit)} left of {amount(i.quantity,i.unit)}</b>
        <p>Collect before {date(i.pickup_deadline)}</p>
        <details><summary>Food details and label</summary>
          <p>{i.description} · {i.diet}</p><p>Prepared {date(i.prepared_at)} · Use by {date(i.use_by)}</p>
          <p>Storage · {i.storage}</p><p>Allergens · {i.allergens}</p>
          <Suggestions rows={i.matches}/></details>
        {ngo&&i.status==='AVAILABLE'&&(req?<b>Request · {req.status}</b>:Number(i.capacity)>0?
          <form onSubmit={e=>{e.preventDefault();run('donations/'+i.id+'/request',{quantity:e.target.quantity.value,self_pickup:e.target.self_pickup.checked},'Requests')}}>
            <Field type="number" label={'Quantity · '+amount(i.capacity,i.unit)+' daily capacity left'} name="quantity" min=".001" step=".001" max={Math.min(i.capacity,i.remaining)}/>
            <label><input type="checkbox" name="self_pickup"/> Our NGO will collect this directly</label>
            <button className="cta">Request food</button></form>:<p>Check your unit, availability and daily capacity.</p>)}
        {['ADMIN','FOOD_PROVIDER'].includes(data.role)&&i.status==='AVAILABLE'&&Number(i.remaining)===Number(i.quantity)&&
          <button className="soft" onClick={()=>confirm('Cancel this listing?')&&run('donations/'+i.id+'/cancel')}>Cancel listing</button>}
      </article>
    })}
  </>
}

export function Requests({data,run}){
  const role=data.role
  const rows=[...data.requests].sort((a,b)=>Number(b.near)-Number(a.near)||(a.km??Infinity)-(b.km??Infinity))
  if(!rows.length)return <p>No requests or assignments yet.</p>
  return rows.map(r=>{
    const action=(id,label)=><button className="cta" onClick={()=>run('requests/'+r.id+'/'+id)}>{label}</button>
    const food=data.items.find(i=>i.id===r.donation_id)
    return <article className="panel" key={r.id}>
      <small>#{r.id} · {r.status} · {r.self_pickup?'Direct pickup':r.task||'Volunteer requested'}</small>
      <h3>{r.name} · {amount(r.quantity,r.unit)}</h3>
      <p>{r.provider} → {r.ngo}</p><p>{r.pickup.address} → {r.destination.address}</p>
      <Directions {...r}/>
      <p>Pickup by {date(r.pickup.pickup_deadline)} · Use by {date(r.pickup.use_by)}</p>
      <p>{food?.storage} · Allergens · {food?.allergens}</p>
      {r.contacts&&<p>Provider / NGO · {r.contacts.join(' / ')}</p>}
      {r.volunteer&&<p>Volunteer · {r.volunteer}</p>}
      {r.km!=null&&<p>{r.km} km to pickup</p>}
      <Suggestions rows={r.suggestions}/>
      <div className="actions">
        {r.status==='RECEIVED'&&['ADMIN','FOOD_PROVIDER','NGO'].includes(role)&&
          <a className="cta" download href={'/api/requests/'+r.id+'/bill.pdf'}>
            <FileDown size={18}/> Download bill (PDF)
          </a>}
        {role==='FOOD_PROVIDER'&&r.status==='PENDING'&&<>{action('approve','Approve')}{action('reject','Reject')}</>}
        {role==='NGO'&&r.status==='APPROVED'&&(r.self_pickup||r.task==='DELIVERED')&&action('receive','Confirm receipt')}
        {role==='VOLUNTEER'&&r.task==='OPEN'&&action('accept','Accept pickup')}
        {role==='VOLUNTEER'&&r.task==='ACCEPTED'&&<>{action('collect','Confirm collection')}{action('release','Release task')}</>}
        {role==='VOLUNTEER'&&r.task==='COLLECTED'&&action('deliver','Confirm delivery')}
      </div>
    </article>
  })
}
