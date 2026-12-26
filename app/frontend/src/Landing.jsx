import {useState,useEffect} from 'react'
import {Link} from 'react-router-dom'
import axios from 'axios'
import {Leaf,ArrowRight,ArrowUpRight,Menu,X,Store,Bike,HeartHandshake,Sparkles,Utensils,PackageCheck,Truck,Users,ClipboardList,Route,MapPin,ChartNoAxesCombined,HandHeart,Check,Boxes,Plus} from 'lucide-react'
import harvest from './harvest.png'
import illustration from './rescue.png'
import Assistant,{prompts} from './Assistant'
import './landing.css'

const links=[['Home','home'],['About Us','about-us'],['How It Works','how'],['Our Impact','impact'],['AI Assistant','assistant'],['Contact','contact']]
const groups=[
  ['FOOD_PROVIDER','Food Providers','Share surplus food and reduce waste.',Store,'Donate Food'],
  ['NGO','NGOs','Discover available food and support communities.',HeartHandshake,'Find Food'],
  ['VOLUNTEER','Volunteers','Help collect and deliver food to people in need.',Bike,'Join as Volunteer']
]
const steps=[['Share Surplus Food','Hotels and restaurants publish available food, portions and pickup times.',Boxes],
 ['Connect with NGOs','Nearby NGOs discover listings and request food they can distribute.',HeartHandshake],
 ['Collect and Deliver','Volunteers coordinate pickup and delivery, then the NGO confirms receipt.',Truck]]
const features=[
  ['Smart NGO matching','Compare distance, service areas, food preferences and capacity.',MapPin],
  ['Donation management','Record food details, photos, allergens and collection times.',ClipboardList],
  ['Volunteer coordination','Choose a pickup and get directions to the receiving NGO.',Bike],
  ['Donation tracking','Follow each request through handover and download a receipt.',Route],
  ['AI-powered insights','Explore patterns by category and day, with forecasts as records grow.',ChartNoAxesCombined]]
const faq=[
  ['How can a hotel register?','Choose Donate Food, enter the hotel and manager details, set your pickup location and attach a supporting document.'],
  ['How can an NGO join?','Choose Find Food. Enter your registration number, service areas, food preferences and capacity, then upload proof of registration.'],
  ['Is registration free?','Yes. FoodRescue has no registration fee.'],
  ['How are organizations verified?','An administrator reviews registration details and documents. You can check progress or submit requested corrections on your dashboard.'],
  ['How does food pickup work?','After approval, the NGO can collect directly or a volunteer can accept the pickup. The NGO confirms receipt at the end.'],
  ['How can volunteers participate?','Register with your service area, transport and availability. Open Pickups on your dashboard to accept an available task.']]
const contact=import.meta.env.VITE_CONTACT_EMAIL
function Logo(){
  return <a className="fr-logo" href="#home"><span><Leaf size={22} strokeWidth={2.4}/></span>FoodRescue</a>
}
function Actions(){
  return <div className="fr-actions">{groups.map(([key,,,Icon,cta])=>
    <Link key={key} to={'/register?role='+key}><Icon size={18}/>{cta}</Link>)}</div>
}
function Impact(){
  const [stats,set]=useState(null)
  useEffect(()=>{axios.get('/api/impact',{timeout:9000}).then(({data})=>set(data.food?data:false)).catch(()=>set(false))},[])
  const fmt=n=>Number(n).toLocaleString('en-IN',{maximumFractionDigits:3})
  const amounts=stats?Object.entries(stats.food).map(([unit,n])=>fmt(n)+' '+unit).join(' · '):''
  return <section id="impact" aria-label="Our impact" className="fr-impact">
    {[[PackageCheck,'Total food donated',amounts||'0'],[Utensils,'Meals distributed',stats?.meals],[Users,'Active NGOs',stats?.ngos],[Truck,'Successful deliveries',stats?.deliveries]].map(([Icon,name,value],index)=>
      <div key={name}><i><Icon/></i><div><strong>{stats?(index?fmt(value):value):'—'}</strong><span>{name}</span></div></div>)}
    {stats===false&&<p role="status">Impact figures are temporarily unavailable.</p>}
  </section>
}
function Cards({items}){
  return <div className="fr-cards">{items.map(([name,description,Icon],i)=><article key={name}>
    <i><Icon/></i>{items===steps&&<small>0{i+1}</small>}<h3>{name}</h3><p>{description}</p>
  </article>)}</div>
}
export default function Landing(){
  const [menu,toggle]=useState(false),[open,show]=useState(false)
  const [sample,choose]=useState(null)
  const [info,setInfo]=useState('')
  const nav=links.map(([label,id])=><a key={id} href={'#'+id} onClick={()=>toggle(false)}>{label}</a>)
  return <div className="landing" id="home">
    <header className="fr-nav">
      <Logo/>
      <button className="fr-toggle" aria-expanded={menu} aria-label="Menu" onClick={()=>toggle(!menu)}>{menu?<X/>:<Menu/>}</button>
      <div className={'fr-links '+(menu?'visible':'')}>{nav}<Link to="/login">Login</Link>
        <Link className="fr-btn" to="/register">Join FoodRescue <ArrowUpRight size={17}/></Link>
      </div>
    </header>
    <main>
      <section className="fr-hero">
        <div>
          <div className="fr-tag"><HandHeart size={17}/> Community food rescue</div>
          <h1>Good Food<br/>Deserves a<br/><em>Second Chance.</em></h1>
          <p>FoodRescue connects food providers, NGOs and volunteers to turn surplus food into meaningful support for communities in need.</p>
          <Actions/>
        </div>
        <div className="fr-photo">
          <img src={harvest} alt="A box of fresh bread, vegetables and fruit held out for sharing" fetchPriority="high"/>
          <div className="fr-chip"><i><PackageCheck/></i><div><small>Example donation</small>Food listed</div></div>
          <div className="fr-chip"><i><Check/></i><div><small>Example handover</small>Delivery confirmed</div></div>
        </div>
      </section>
      <Impact/>
      <section id="how" className="fr-block"><div className="fr-kicker">From kitchen to community</div><h2>How it works</h2><Cards items={steps}/></section>
      <section className="fr-block"><div className="fr-kicker">FoodRescue features</div><h2>Tools for every handover</h2><Cards items={features}/></section>
      <section id="assistant" className="fr-split">
        <div><Sparkles size={32}/><h2>Meet Your FoodRescue AI Assistant</h2>
          <p>Get intelligent insights about food donations, NGO matching, volunteer availability and food redistribution.</p>
          <button className="fr-btn" onClick={()=>show(true)}>Explore AI Assistant <ArrowRight size={18}/></button></div>
        <div className="fr-preview"><strong>Example questions</strong>{prompts.slice(0,4).map(q=><button key={q} onClick={()=>{choose(q);show(true)}}>{q}<ArrowUpRight size={16}/></button>)}</div>
      </section>
      <section className="fr-block" id="join"><h2>Who can join?</h2>
        <div className="fr-cards">{groups.map(([key,name,copy,Icon,cta])=><article key={key}><i><Icon/></i><h3>{name}</h3><p>{copy}</p><Link to={'/register?role='+key}>{cta} <ArrowRight size={17}/></Link></article>)}</div>
      </section>
      <section id="about-us" className="fr-split about">
        <img src={illustration} loading="lazy" alt="A chef sharing surplus produce with a volunteer"/>
        <div><div className="fr-kicker">About FoodRescue</div><h2>Keep good food in the community.</h2>
          <p>A kitchen can have extra meals at closing time while a nearby community group is looking for food. The challenge is finding each other before the pickup window closes.</p>
          <p>FoodRescue helps kitchens share what’s available, matches it with local capacity and gives volunteers a clear route. Confirmed handovers show how much food reached NGOs.</p>
          <Link to="/about">Learn about our mission <ArrowRight size={16}/></Link></div>
      </section>
      <section className="fr-block fr-faq"><h2>Frequently asked questions</h2>
        {faq.map(([q,a])=><details key={q}><summary>{q}<Plus size={20}/></summary><p>{a}</p></details>)}
      </section>
      <section className="fr-final"><h2>Be Part of the Change. Save Food. Support Communities.</h2><Actions/></section>
    </main>
    <footer id="contact">
      <div><Logo/><p>Connecting local kitchens, NGOs and volunteers to share surplus food.</p></div>
      <div>{nav}</div>
      <div><b>Contact</b>{contact?<a href={'mailto:'+contact}>{contact}</a>:<p>For pickup coordination, approved requests include contact details.</p>}
        {['Privacy policy','Terms and conditions'].map(label=><button key={label} onClick={()=>setInfo(info===label?'':label)}>{label}</button>)}
      </div>
      {info&&<p className="fr-info"><b>{info}</b> · {info==='Privacy policy'?'FoodRescue uses account, location and verification details to review registrations and coordinate pickups. The signed-in session uses a cookie. Maps use OpenStreetMap. Optional photo analysis sends your selected photo and description to Gemini.':'Provide accurate information, protect contact details and confirm handovers honestly. Providers are responsible for food checks and labels. Follow the listed storage and collection instructions.'}</p>}
      <small>© {new Date().getFullYear()} FoodRescue</small>
    </footer>
    <Assistant open={open} setOpen={show} sample={sample} clearSample={()=>choose(null)}/>
  </div>
}
