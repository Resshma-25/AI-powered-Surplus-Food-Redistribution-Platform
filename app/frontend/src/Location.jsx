import {useEffect,useRef,useState} from 'react'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'

export default function Location({initial={}}){
  const [point,setPoint]=useState([initial.latitude??'',initial.longitude??''])
  const box=useRef(), map=useRef(), pin=useRef()
  useEffect(()=>{
    const m=map.current=L.map(box.current,{scrollWheelZoom:false}).setView([21,78],4)
    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:19,attribution:'© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'}).addTo(m)
    m.on('click',({latlng})=>setPoint([latlng.lat.toFixed(6),latlng.wrap().lng.toFixed(6)]))
    return ()=>{m.remove();pin.current=null}
  },[])
  useEffect(()=>{
    if(point.some((n,i)=>n===''||Math.abs(+n)>[90,180][i]))return
    if(pin.current)pin.current.setLatLng(point)
    else pin.current=L.circleMarker(point,{color:'#094832',fillOpacity:.9}).addTo(map.current)
    map.current.setView(point,Math.max(13,map.current.getZoom()))
  },[point])
  return <div><p>Click the map to place the pin or enter coordinates.</p>
    <div ref={box} style={{height:225,borderRadius:14,zIndex:0,marginTop:12}}/>
    <div className="pair">{['latitude','longitude'].map((name,i)=><label key={name}>{i?'Longitude':'Latitude'}
      <input type="number" required name={name} step="0.000001" min={i?-180:-90} max={i?180:90} value={point[i]}
        onChange={e=>setPoint(point.map((v,j)=>i===j?e.target.value:v))}/></label>)}</div></div>
}

export function Directions({pickup,destination}){
  const coords=p=>[p.latitude,p.longitude].join(',')
  return <a className="underline" target="_blank" rel="noreferrer" href={'https://www.openstreetmap.org/directions?engine=fossgis_osrm_car&route='+encodeURIComponent(coords(pickup)+';'+coords(destination))}>Get directions ↗</a>
}
