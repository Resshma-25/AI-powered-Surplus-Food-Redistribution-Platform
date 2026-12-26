import {useEffect,useRef,useState} from 'react'
import {Sparkles,Send,X} from 'lucide-react'
import {Link} from 'react-router-dom'
import {api} from './Accounts'
import './assistant.css'

export const prompts=['Which NGOs are suitable for my donation?','Which donations are expiring soon?','How many meals were distributed this month?','Which volunteers are available?','Show available donations near my location.']
const byRole={ADMIN:[0,1,2,3],FOOD_PROVIDER:[0,1,2,3],NGO:[4,1,2],VOLUNTEER:[1,2]}
const examples=['Matching considers distance, food category, service area and remaining capacity.','I can check pickup deadlines within the next 24 hours.','I count meals confirmed by NGOs this month.','I can check self-reported availability for open pickups.','NGOs can compare listings by distance from their registered location.']

export default function Assistant({role,open,setOpen,sample,clearSample}){
  const [history,save]=useState([]),[text,edit]=useState(''),[busy,wait]=useState(false)
  const end=useRef()
  useEffect(()=>{if(sample&&!role){ask(sample);clearSample()}},[sample])
  useEffect(()=>{end.current?.scrollIntoView({block:'nearest'})},[history,open,busy])
  useEffect(()=>{
    const escape=e=>{if(e.key==='Escape')setOpen(false)}
    window.addEventListener('keydown',escape)
    return ()=>window.removeEventListener('keydown',escape)
  },[setOpen])
  async function ask(question){
    if(!question.trim()||busy)return
    edit('');wait(true)
    save(h=>[...h,{question}])
    try{
      const result=role?(await api.post('/assistant',{question})).data:{answer:examples[prompts.indexOf(question)]}
      save(h=>[...h,result])
    }catch(e){
      const detail=e.response?.data?.detail
      save(h=>[...h,{answer:typeof detail==='string'?detail:'Unable to load your answer. Please retry.'}])
    }finally{wait(false)}
  }
  return <div className="fr-chat">
    {open&&<section aria-label="FoodRescue assistant">
      <header><Sparkles size={20}/>FoodRescue AI {role?'':'· Preview'}<button aria-label="Close chat" onClick={()=>setOpen(false)}><X/></button></header>
      <div className="conversation" aria-live="polite">
        <p>{role?'What would you like to check? You can include a donation number, such as #12.':'Try a sample question. Sign in to get answers from your dashboard.'}</p>
        {(byRole[role]||[0,1,2,3]).map(i=><button key={i} disabled={busy} onClick={()=>ask(prompts[i])}>{prompts[i]}</button>)}
        {history.map((message,i)=><div key={i} className={message.question?'mine':'reply'}>
          {message.question||message.answer}
          {message.rows?.map((row,j)=><p key={j}>{row}</p>)}
          {message.assisted===false&&<small>Direct database summary</small>}
        </div>)}
        {busy&&<p>Checking records…</p>}<div ref={end}/>
      </div>
      {role?<form onSubmit={e=>{e.preventDefault();ask(text)}}>
        <input aria-label="Ask FoodRescue" placeholder="Ask a question…" value={text} maxLength={400} onChange={e=>edit(e.target.value)}/>
        <button disabled={busy} aria-label="Send"><Send size={20}/></button></form>:<Link className="cta" to="/login">Login to ask about your account</Link>}
    </section>}
    {!open&&<button className="launcher" aria-label="Open AI assistant" onClick={()=>setOpen(true)}><Sparkles/></button>}
  </div>
}
