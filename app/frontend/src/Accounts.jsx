import Location from './Location'
import {useState} from 'react'
import {Link, useNavigate, useSearchParams} from 'react-router-dom'
import axios from 'axios'
import {ArrowRight} from 'lucide-react'

export const api = axios.create({baseURL:'/api', headers:{'X-FoodRescue':'web'}})
export const roles = {FOOD_PROVIDER:'Food provider', NGO:'NGO', VOLUNTEER:'Volunteer'}
const fields = {
  FOOD_PROVIDER:[['kind','Business type'],['fssai_number','FSSAI number (optional)','text',{required:false,pattern:'[0-9]{14}'}]],
  NGO:[['kind','Registration type'],['registration_number','Registration number'],['service_areas','Service areas (comma separated)'],['categories','Accepted foods (comma separated)'],['daily_capacity','Daily capacity','number',{min:0.001,step:0.001}]],
  VOLUNTEER:[['service_area','Service area'],['availability','Availability'],['transport','Transport available (or none)']]
}
function message(error) {
  return error.response?.data?.detail || 'Unable to reach FoodRescue. Please try again.'
}

export function AccountForm({signup=false}) {
  const [query] = useSearchParams()
  const [role,setRole] = useState(Object.hasOwn(roles,query.get('role')) ? query.get('role') : 'FOOD_PROVIDER')
  const [error,setError] = useState('')
  const [busy,setBusy] = useState(false)
  const navigate = useNavigate()
  const partner = role !== 'VOLUNTEER'
  function field(name,label,type='text',options={}) {
    return <label key={name}>{label}<input name={name} type={type} required maxLength={100} {...options}/></label>
  }
  async function submit(event) {
    event.preventDefault()
    setBusy(true)
    setError('')
    const form = new FormData(event.currentTarget)
    const profile = Object.fromEntries(form)
    try {
      let body = profile
      if (signup) {
        profile.role = role
        delete profile.document
        if (!profile.fssai_number) delete profile.fssai_number
        if (role==='NGO') for (const key of ['service_areas','categories'])
          profile[key]=profile[key].split(',').map(s=>s.trim()).filter(Boolean)
        body = new FormData()
        body.set('profile',JSON.stringify(profile))
        if (partner) {
          const file = form.get('document')
          if (file.size>5242880) {setError('Choose a document up to 5 MiB.');return}
          body.set('document',file)
        }
      }
      const {data} = await api.post(signup?'/register':'/login',body)
      navigate('/dashboard/'+data.role,{replace:true})
    } catch (e) {setError(message(e))} finally {setBusy(false)}
  }
  return <main className={'sheet '+(signup?'':'compact')}>
    <h1>{signup?'Join FoodRescue':'Welcome back'}</h1>
    <p>{signup?'Choose your role to get started.':'Sign in to your account.'}</p>
    {signup && <div className="tabs">{Object.entries(roles).map(([id,name])=>
      <button key={id} aria-pressed={id===role} onClick={()=>{setRole(id);setError('')}}>{name}</button>)}</div>}
    <form onSubmit={submit}>
      {signup && <div className="pair">
        {field('full_name',partner?(role==='NGO'?'Contact person':'Owner or manager'):'Full name')}
        {field('phone','Phone','tel',{pattern:'[+]?[0-9]{7,15}',placeholder:'+919876543210'})}
      </div>}
      {field('email','Email','email',{autoComplete:'email',maxLength:254})}
      {field('password',signup?'Password (12–128 characters)':'Password','password',{autoComplete:signup?'new-password':'current-password',minLength:signup?12:1,maxLength:128})}
      {signup && <section key={role}>
        <h2>{roles[role]} details</h2>
        {partner && field('name','Organization name')}
        {field('address',partner?'Organization address':'Address','text',{maxLength:500})}
        <div className="pair">
          {fields[role].map(args=>field(...args))}
          {role==='NGO' && <label>Capacity unit<select name="unit"><option>kg</option><option>meals</option><option>litres</option></select></label>}

        </div>
        {partner && <><Location/>{field('document','Supporting document · PDF, JPEG or PNG up to 5 MiB','file',{accept:'.pdf,.jpg,.jpeg,.png'})}
          <p>Your organization needs approval before it can {role==='NGO'?'request':'offer'} food.</p></>}
      </section>}
      {error && <p role="alert">{error}</p>}
      <button className="cta" disabled={busy}>{busy?'Please wait…':signup?'Create account':'Sign in'}<ArrowRight size={18}/></button>
    </form>
    <Link className="underline" to={signup?'/login':'/register'}>{signup?'Already registered? Sign in':'Create a new account'}</Link>
  </main>
}


