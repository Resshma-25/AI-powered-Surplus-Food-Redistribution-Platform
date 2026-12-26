from render import ff, output, Path, subprocess, json
from playwright.sync_api import sync_playwright
target=Path(output).resolve()
assert target.stat().st_size > 0
subprocess.run([ff,'-loglevel','error','-xerror','-i',output,'-f','null','-'],check=True)
with sync_playwright() as p:
    browser=p.chromium.launch(channel="msedge",headless=True)
    page=browser.new_page()
    page.goto(target.as_uri(),wait_until="domcontentloaded")
    page.wait_for_function("document.querySelector('video')?.readyState>=2")
    metadata=page.evaluate("""async ()=>{
        const v=document.querySelector('video')
        v.muted=true
        v.currentTime=0
        v.playbackRate=2
        await v.play()
        await new Promise((resolve,reject)=>{
          v.onended=resolve
          v.onerror=reject
          setTimeout(()=>reject('Playback timeout'),70000)
        })
        return {duration:v.duration,width:v.videoWidth,height:v.videoHeight,ended:v.ended,frames:v.getVideoPlaybackQuality().totalVideoFrames}
    }""")
    browser.close()
assert metadata['duration']==30 and metadata['width']==1920 and metadata['height']==1080 and metadata['ended']
metadata['bytes']=target.stat().st_size
Path('verification.json').write_text(json.dumps(metadata,indent=2))
print(metadata)
subprocess.run([ff,'-loglevel','error','-y','-i',output,'-ac','1','-ar','16000','-f','segment','-segment_time','10','mix%01d.wav'],check=True)
