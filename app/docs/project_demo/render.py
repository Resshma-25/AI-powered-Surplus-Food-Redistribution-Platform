"""Frame-accurate 30-second FoodRescue edit. Sources are real captures in shots/."""
import os,json,subprocess,functools,math,wave
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps
os.chdir(Path(__file__).resolve().parent)
ff=str(next(Path("vendor").rglob("ffmpeg*.exe")).resolve())
W,H=1920,1080
fps=30
green='#093D2E'
mint='#C2F6A1'
paper='#F5F8F0'
output='FoodRescue_Demo_30sec.mp4'
captions=json.loads(Path('captions.json').read_text(encoding='utf-8'))
def stamp(t):
    return f"00:00:{int(t):02},{round(t*1000)%1000:03}"
Path('FoodRescue.srt').write_text(''.join(f"{i}\n{stamp(a)} --> {stamp(b)}\n{s}\n\n" for i,(a,b,s) in enumerate(captions,1)),encoding='utf8')

@functools.lru_cache(None)
def font(size,style):
    return ImageFont.truetype('C:/Windows/Fonts/'+{'b':'segoeuib','r':'segoeui','i':'georgiai'}[style]+'.ttf',size)
def write(im,x,y,s,size,color,style='b',anchor='lm'):
    ImageDraw.Draw(im).text((x,y),s,font=font(size,style),fill=color,anchor=anchor)
def soft(x):
    x=min(1,max(0,x))
    return x*x*(3-2*x)
def roundbox(im,rect,r,color):
    ImageDraw.Draw(im).rounded_rectangle(rect,r,fill=color)
@functools.lru_cache(36)
def source(name):
    return Image.open('shots/'+name+'.png').convert('RGB')
@functools.lru_cache(40)
def panel(name,width):
    im=source(name)
    if name=='receipt':im=im.crop((0,48,im.width,1010))
    if name.startswith(('provider','ngo')) or name in ['open','accepted','collected','delivered','track','requested','review','approved','published']:
        im=im.crop((85,125,1835,1055)) if not name.startswith(('provider','ngo')) else im.crop((85,0,1835,1055))
    im=im.resize((width,round(width*im.height/im.width)),Image.Resampling.LANCZOS)
    mask=Image.new('L',im.size)
    ImageDraw.Draw(mask).rounded_rectangle((0,0,width-1,im.height-1),24,fill=255)
    return im,mask
def place(im,name,x,y,w):
    screen,mask=panel(name,w)
    im.paste(screen,(int(x),int(y)),mask)
def logo(im,x,y,w):
    pic=source('logo')
    h=int(w*pic.height/pic.width)
    roundbox(im,(x-20,y-13,x+w+20,y+h+13),24,'#f5faef')
    im.paste(pic.resize((w,h),Image.Resampling.LANCZOS),(x,y))
def background():
    base=Image.new('RGB',(W,H),green)
    d=ImageDraw.Draw(base)
    for i in range(1200,0,-8):
        a=1-i/1200
        d.ellipse((1540-i,400-i,1540+i,400+i),fill=(9+int(a*21),61+int(a*65),46+int(a*39)))
    for r in (660,730,810):
        d.ellipse((1560-r,450-r,1560+r,450+r),outline='#37785A',width=2)
    return base
base=background()
food=ImageOps.fit(Image.open('harvest.png').convert('RGB'),(1140,1140))
problem=ImageOps.fit(Image.open('problem.png').convert('RGB'),(2080,1170))
def headline(im,lines,t,y=410,size=76,x=92):
    for j,line in enumerate(lines):
        change=1-soft((t-j*.06)/.45)
        write(im,x,int(y+j*(size+10)+change*22),line,size,mint if j==len(lines)-1 else 'white','i' if j==len(lines)-1 else 'b')
def intro(t):
    im=base.copy()
    offset=int(40*soft(t/4))
    pic=food.crop((offset,20,offset+1050,1100))
    mask=Image.new('L',pic.size)
    ImageDraw.Draw(mask).rounded_rectangle((0,-150,1280,1230),350,fill=255)
    im.paste(pic,(870,0),mask)
    logo(im,114,151,390)
    headline(im,['Good Food','Deserves a','Second Chance.'],t,406,96)
    write(im,100,795,'AI-POWERED FOOD REDISTRIBUTION',28,mint)
    return im
def problem_scene(t):
    dx=int(96*soft(t/4))
    im=problem.crop((dx,42,dx+W,42+H))
    write(im,96,214,'THE CHALLENGE',30,mint)
    headline(im,['Millions of meals','go to waste while','people need food.'],t,390,84)
    return im
def closing(t):
    im=base.copy()
    logo(im,701,213,518)
    write(im,960,535,'Save Food. Support Communities.',88,'white','b','mm')
    write(im,960,int(680+25*(1-soft(t/.5))),'Create Impact.',110,mint,'i','mm')
    return im
def slide(t,name,tag,lines,dur):
    im=base.copy()
    write(im,88,123,'FoodRescue',42,'white')
    write(im,90,312,tag,27,mint)
    headline(im,lines,t,432,64,86)
    write(im,89,845,'PRODUCT DEMO',22,'#C0DBC8')
    if name in ['provider','ngo']:
        name+=str(round(9*soft((t-.3)/(dur-.5))))
    if name in ['matching','expiry']:
        write(im,89,730,'LangGraph  /  Optional Gemini API',28,'white','r')
        screen=source(name)
        w=min(820,int(840*screen.width/screen.height))
        x=1290-w//2
    elif name=='receipt':
        w=990;x=758
    else:
        w=1240;x=615
    pic,_=panel(name,w)
    shift=round(50*(1-soft(t/.42))-16*soft(t/dur))
    y=round((962-pic.height)/2)
    roundbox(im,(x+shift-7,y-7,x+shift+w+7,y+pic.height+7),30,'#7DA88D')
    place(im,name,x+shift,y,w)
    return im

timeline=[
(0,'intro'),(4,'problem'),
(8,'provider','01   /   FOOD PROVIDER',['Share','surplus food.']),
(9.9,'published','01   /   FOOD PROVIDER',['Publish','a donation.']),
(10.9,'ngo','02   /   NGO',['Request','what fits.']),
(13.2,'accepted','03   /   VOLUNTEER',['Collect','the food.']),
(14.6,'collected','03   /   VOLUNTEER',['Confirm','delivery.']),
(16,'matching','04   /   AI ASSISTANT',['Find suitable','NGOs.']),
(18.25,'expiry','04   /   AI ASSISTANT',['Check pickup','deadlines.']),
(20.35,'open','VOLUNTEER DASHBOARD',['Find open','pickup tasks.']),
(22,'review','05   /   ADMIN',['Review and','approve.']),
(23.65,'track','05   /   ADMIN',['Track each','handover.']),
(25.15,'receipt','06   /   RECEIPTS',['Download','a receipt.']),
(27,'closing'),(30,'end')]
def shot(j,t):
    start,name,*args=timeline[j]
    if not args:return {'intro':intro,'problem':problem_scene,'closing':closing}[name](t-start)
    return slide(t-start,name,*args,timeline[j+1][0]-start)
def frame(t):
    j=max(i for i,row in enumerate(timeline) if row[0]<=t)
    im=shot(j,t)
    u=t-timeline[j][0]
    if j and u<.24:
        im=Image.blend(shot(j-1,timeline[j][0]-.001),im,soft(u/.24))
    for a,b,s in captions:
        if a<=t<b:
            w=int(font(43,'r').getlength(s))
            roundbox(im,(932-w//2,946,988+w//2,1026),22,'#061E18')
            write(im,960,983,s,43,'white','r','mm')
    fade=min(soft(t/.42),soft((29.967-t)/.48))
    if fade<1:im=Image.blend(Image.new('RGB',im.size),im,fade)
    return im
if __name__=='__main__':
    sheet=Image.new('RGB',(1440,812))
    for n,t in enumerate([2,5,9,10.55,12.5,15.4,17,19.4,21,22.9,24.5,26,28.6]):
        pic=frame(t).resize((360,203))
        sheet.paste(pic,((n%4)*360,(n//4)*203))
    sheet.save('storyboard.jpg',quality=94)
    mix='[1:a]volume=10dB[vo];[2:a]volume=-8dB,afade=t=in:d=0.4,afade=t=out:st=28.5:d=1.5[bed];[vo][bed]amix=inputs=2:normalize=0,alimiter=limit=0.93:latency=1,atrim=duration=30[sound]'
    # Use the clear first reading of the product name again in the sign-off.
    with wave.open('voice.wav','rb') as src:
        samples=bytearray(src.readframes(src.getnframes()))
        params=src.getparams()
        pos=lambda t:round(t*params.framerate)*params.nchannels*params.sampwidth
        samples[pos(25.91):pos(26.95)]=samples[pos(7.51):pos(8.55)]
    with wave.open('narration.wav','wb') as dst:
        dst.setparams(params)
        dst.writeframes(samples)
    cmd=[ff,'-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-framerate','30','-i','pipe:0','-i','narration.wav','-i','music.wav','-filter_complex',mix,'-map','0:v','-map','[sound]','-c:v','libx264','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-c:a','aac','-b:a','256k','-movflags','+faststart','-t','30',output]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    for i in range(900):
        proc.stdin.write(frame(i/30).tobytes())
    proc.stdin.close()
    assert proc.wait()==0
    subprocess.run([ff,'-v','error','-xerror','-i',output,'-f','null','-'],check=True)
    print(subprocess.run([ff,'-hide_banner','-i',output],capture_output=True,text=True).stderr)
