import {useState, useEffect} from 'react'
import {createRoot} from 'react-dom/client'
import {BrowserRouter, Routes, Route, Link} from 'react-router-dom'
import {lazy,Suspense} from 'react'
import {useLocation} from 'react-router-dom'
import {AccountForm} from './Accounts'
import {ArrowRight} from 'lucide-react'
import Landing from './Landing'
import {Sprout, RefreshCw, ArrowUpRight, Database} from 'lucide-react'
import axios from 'axios'
import './style.css'

function Status() {
  const [result, setResult] = useState(null)
  async function refresh() {
    setResult(null)
    try {
      const {data} = await axios.get('/api/health', {timeout: 8000})
      if (!data.database) throw Error()
      setResult({ok:true, message:data.database + ' connected · ' + data.tables + ' application tables'})
    } catch (error) {
      setResult({message:error.response?.data?.detail || 'Unable to reach FastAPI. Check port 8000.'})
    }
  }
  useEffect(() => {refresh()}, [])
  return <main className="mx-auto max-w-5xl px-6 py-10">
    <header className="flex items-center justify-between">
      <div className="flex items-center gap-2 font-bold text-xl"><Sprout/>FoodRescue</div>
      <a className="flex gap-1 text-sm items-center hover:underline" href="/docs">API docs <ArrowUpRight size={16}/></a>
    </header>
    <section className="mt-16 rounded-3xl bg-emerald-950 p-8 sm:p-16 text-white">
      <p className="text-lime-300 uppercase text-xs tracking-widest">Local development</p>
      <h1 className="mt-6 text-4xl sm:text-6xl font-semibold tracking-tight">Service status</h1>
      <p className="mt-5 text-emerald-100">Check the connection between FoodRescue, FastAPI and MySQL.</p>
      <div className="mt-10 flex flex-wrap items-center gap-5 rounded-2xl p-6 bg-white text-emerald-950">
        <Database/>
        <div className="flex-1 min-w-40" role="status">
          <h2 className="font-bold">{!result?'Checking services…':result.ok?'Connected':'Connection issue'}</h2>
          <p className="mt-1 text-sm text-slate-600">{result?.message}</p>
        </div>
        <button disabled={!result} onClick={refresh} className="cursor-pointer rounded-full bg-lime-300 hover:bg-lime-400 px-5 py-3 flex gap-2 items-center text-sm font-semibold">
          <RefreshCw size={16} className={!result?'animate-spin':''}/>Check again
        </button>
      </div>
    </section>
  </main>
}

const Dashboard=lazy(()=>import('./Workspace').then(m=>({default:m.Dashboard})))

function Header(){
  const {pathname}=useLocation()
  return <nav><Link className="brand" to="/"><Sprout/>FoodRescue</Link>
    {pathname.startsWith('/dashboard/')?<Link to="/status">Service status</Link>:<>
      <Link to="/login">Sign in</Link><Link className="cta" to="/register">Join us</Link></>}</nav>
}
function Guide({about=false}){
  return <main className="sheet">
    <h1>{about?'About FoodRescue':'How it works'}</h1>
    {about?<><p>FoodRescue connects restaurants, hotels and bakeries with local NGOs and volunteers. Providers enter surplus food by hand. Organizations submit their documents for review before sharing or requesting food.</p>
      <h2>Food safety</h2><p>Providers record ingredients, allergens, storage conditions and use-by times. A photo suggestion can help name a food category. It cannot determine whether a meal is safe.</p>
      <Link className="cta" to="/how-it-works">Explore the process</Link></>:<>
      <h2>1. Offer food</h2><p>After approval, enter the quantity, preparation time, storage, pickup location and deadline. Check the food and its labels before publishing.</p>
      <h2>2. Request a quantity</h2><p>NGOs can filter nearby listings and request food within their daily capacity. The provider approves or rejects each request.</p>
      <h2>3. Arrange collection</h2><p>NGOs can collect directly. Otherwise a volunteer accepts the pickup, follows directions and confirms collection and delivery.</p>
      <h2>4. Confirm receipt</h2><p>The NGO records receipt. Completed handovers update the impact report.</p>
      <Link className="cta" to="/register">Join FoodRescue</Link></>}
  </main>
}
function App(){
  if(useLocation().pathname==="/") return <Landing/>
  return (
  <div className="shell">
    <Header/>
    <Routes>

      <Route path="/about" element={<Guide about/>}/>
      <Route path="/how-it-works" element={<Guide/>}/>
      <Route path="/status" element={<Status/>}/>
      <Route path="/register" element={<AccountForm key="register" signup/>}/>
      <Route path="/login" element={<AccountForm key="login"/>}/>
      <Route path="/dashboard/:role" element={<Suspense fallback={<p>Loading dashboard…</p>}><Dashboard/></Suspense>}/>
      <Route path="*" element={<Link to="/">Page unavailable · Return home</Link>}/>
    </Routes>
    <footer className="flex flex-wrap gap-6"><Link to="/about">About</Link><Link to="/how-it-works">How it works</Link><Link to="/status">Service status</Link></footer>
  </div>
)


}
createRoot(document.getElementById("root")).render(<BrowserRouter><App/></BrowserRouter>)
