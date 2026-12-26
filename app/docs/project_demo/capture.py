"""Isolated demo capture. Run from backend via the included capture runner."""
from pathlib import Path
import sys,os,time,shutil
from threading import Thread
from datetime import datetime,timedelta
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parents[1]/'backend'))
os.environ["GEMINI_API_KEY"]=""
from test_accounts import test_accounts
from db import Session,engine
from main import app
from models import Organization,User,NgoPreference
from sqlalchemy import select
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from playwright.sync_api import sync_playwright
import uvicorn,documents,pymupdf
from PIL import Image,ImageOps
assert engine.url.port==33791 and engine.url.host=="127.0.0.1"
test_accounts()
documents.ROOT=root/'uploads'
documents.ROOT.mkdir(exist_ok=True)
out=root/'shots'
out.mkdir(exist_ok=True)
dist=root.parents[1]/'frontend'/'dist'
shutil.copy(root.parents[1]/'frontend'/'src'/'harvest.png',root/'harvest.png')
with Session.begin() as db:
    for org in db.scalars(select(Organization)):
        org.name='Orchard Kitchen' if org.owner.role=='FOOD_PROVIDER' else 'Community Pantry'
        org.address='Market Square' if org.owner.role=='FOOD_PROVIDER' else 'Garden Avenue'
        org.owner.full_name='Demo coordinator'
    db.scalar(select(User).where(User.role=='VOLUNTEER')).full_name='Demo volunteer'
    db.scalar(select(NgoPreference)).categories=['Produce']
app.mount('/assets',StaticFiles(directory=dist/'assets'))
@app.get('/{route:path}')
def spa(route:str):
    return FileResponse(dist/'index.html')
server=uvicorn.Server(uvicorn.Config(app,port=18784,log_level='error'))
Thread(target=server.run,daemon=True).start()
url='http://127.0.0.1:18784'
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel='msedge',headless=True)
    p=browser.new_page(viewport={'width':1280,'height':800},device_scale_factor=1.5)
    p.set_default_timeout(14000)
    p.on("dialog",lambda d:d.accept())
    p.goto(url)
    p.wait_for_timeout(900)
    p.locator('header .fr-logo').screenshot(path=out/'logo.png')
    p.screenshot(path=out/'home.png')
    def login(role):
        res=p.request.post(url+'/api/login',headers={'X-FoodRescue':'web'},data=dict(email=role.lower()+'@example.com',password='A test phrase 123'))
        assert res.ok
        p.goto(url+'/dashboard/'+role)
        p.locator('.metrics').wait_for()
    def click(name):
        p.get_by_role('button',name=name,exact=True).first.click()
        p.wait_for_timeout(450)
        p.locator('fieldset:enabled').wait_for(state='attached')
    def snap(name):
        p.wait_for_timeout(120)
        masks=[p.locator('.panel p').filter(has_text='@'),p.locator('.panel p').filter(has_text='Provider / NGO')]
        p.screenshot(path=out/(name+'.png'),mask=masks,mask_color='#ffffff')
        print(name,flush=True)
    def scroll(name,end):
        # Sample the actual browser at successive scroll positions.
        start=p.evaluate('window.scrollY')
        for j in range(10):
            p.evaluate('(y)=>window.scrollTo(0,y)',start+(end-start)*(j/9)**2*(3-2*j/9))
            snap(name+str(j))
    login('ADMIN')
    click('Organizations')
    snap('review')
    click('APPROVED')
    click('APPROVED')
    snap('approved')
    login('FOOD_PROVIDER')
    click('New donation')
    t=datetime.now().replace(second=0,microsecond=0)
    for k,v in dict(name='Fresh produce box',description='Tomatoes, peppers, oranges and fresh greens',category='Produce',quantity='12',storage='Cool and covered',allergens='None declared',prepared_at=t-timedelta(minutes=15),pickup_deadline=t+timedelta(hours=3),use_by=t+timedelta(hours=6)).items():
        p.locator('[name='+k+']').fill(v.isoformat(timespec='minutes') if isinstance(v,datetime) else v)
    p.locator('[name=image]').set_input_files(str(root/'harvest.png'))
    p.locator('input[type=checkbox]').check()
    p.evaluate('scrollTo(0,0)')
    scroll('provider',320)
    click('Publish donation')
    p.get_by_text('Fresh produce box',exact=True).wait_for()
    p.evaluate('scrollTo(0,0)')
    snap('published')
    def chat(q,name):
        click('Open AI assistant')
        click(q)
        p.locator('.reply').last.wait_for()
        p.wait_for_timeout(500)
        p.locator('.fr-chat section').screenshot(path=out/(name+'.png'))
        click('Close chat')
    chat('Which NGOs are suitable for my donation?','matching')
    chat('Which donations are expiring soon?','expiry')
    login('NGO')
    click('Find food')
    p.locator('[name=quantity]').fill('12')
    p.evaluate('scrollTo(0,0)')
    scroll('ngo',240)
    click('Request food')
    p.evaluate('scrollTo(0,0)')
    snap('requested')
    login('FOOD_PROVIDER')
    click('Requests')
    click('Approve')
    login('VOLUNTEER')
    click('Pickups')
    snap('open')
    click('Accept pickup')
    snap('accepted')
    click('Confirm collection')
    snap('collected')
    click('Confirm delivery')
    snap('delivered')
    login('NGO')
    click('Requests')
    click('Confirm receipt')
    snap('received')
    with p.expect_download() as download:
        p.get_by_text('Download bill (PDF)').click()
    download.value.save_as(root/'receipt.pdf')
    pdf=pymupdf.open(root/'receipt.pdf')
    pdf[0].get_pixmap(matrix=pymupdf.Matrix(2,2)).save(out/'receipt.png')
    login('ADMIN')
    click('Requests')
    snap('track')
    browser.close()
    server.should_exit=True
thumb=Image.new('RGB',(1200,1100),'#888888')
for j,n in enumerate(['home','provider0','provider9','published','ngo9','requested','open','delivered','matching','expiry','review','track']):
    im=Image.open(out/(n+'.png'))
    im.thumbnail((398,270))
    thumb.paste(im,(400*(j%3),275*(j//3)))
thumb.save(root/'proof.jpg')
