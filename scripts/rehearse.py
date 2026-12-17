"""Run a disposable browser rehearsal on prepared pilot inputs."""
import csv
import io
import os
from pathlib import Path
import secrets
import sqlite3
import shutil
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SERVER = """
import accounts, socket, uvicorn
from api import app
with socket.socket() as sock:
    sock.bind(('127.0.0.1',0))
    print(sock.getsockname()[1],accounts.enable_setup() or '-',flush=True)
    uvicorn.Server(uvicorn.Config(app,log_level='error',proxy_headers=False)).run(sockets=[sock])
"""


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def stage(work):
    for pattern in ('*.py','events.csv','reports.csv','cover.bin','channel-source.json',
                    'ui/index.html','dist/main.js','dist/main.css','data/*.geojson','data/rain_*.csv'):
        for source in ROOT.glob(pattern):
            dest = work/source.relative_to(ROOT)
            dest.parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(source,dest)
    for name in ('dist/main.js','dist/main.css','data/Velachery.geojson'):
        require((work/name).is_file(), 'Run the pilot setup first. Missing '+name)
    subprocess.run([os.environ.get("PILOT_PYTHON",sys.executable),'-c','from dashboard import prepare_features; prepare_features()'],
                   cwd=work,check=True)


def visit(browser,work,password,width,first):
    server=subprocess.Popen([os.environ.get("PILOT_PYTHON",sys.executable),'-c',SERVER],cwd=work,stdout=subprocess.PIPE,text=True)
    try:
        port,code=server.stdout.readline().split()
        base='http://127.0.0.1:'+port
        for attempt in range(100):
            try:
                with urlopen(base+'/health',timeout=2) as r:
                    if r.status==200:
                        break
            except OSError:
                time.sleep(.1)
        else:
            raise RuntimeError('Local server unavailable')
        page=browser.new_page(viewport={'width':width,'height':900})
        page.set_default_timeout(15000)
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        feed=dict(mm=15,time='2026-01-01T02:00:00Z',fetched='2026-01-01T02:00:00Z',
                  refresh_ms=300000,hours=[dict(mm=60,end=f'2026-01-01T0{i}:00:00Z') for i in range(3,9)])
        page.route('**/api/weather/*',lambda route:route.fulfill(json=feed))
        page.goto(base)
        def button(label):
            return page.get_by_role('button',name=label,exact=True)
        if first:
            page.locator('input[name=code]').fill(code)
            for field in ('password','confirm'):
                page.locator('input[name='+field+']').fill(password)
            button('Create administrator').click()
        else:
            require(code=='-', 'Setup unexpectedly repeated')
        page.locator('input[name=name]').fill('admin')
        page.locator('.login input[name=password]').fill(password)
        button('Sign in').click()
        def navigate(name,selector):
            button(name).click()
            page.locator(selector).first.wait_for()
            require(page.evaluate('document.documentElement.scrollWidth')<=width,name+' overflows')
            print(width,name,flush=True)
        page.locator('.atlas').wait_for()
        navigate('Overview','.stats')
        navigate('Simulation','.stormCompare')
        if first:
            page.get_by_placeholder('Evening rain').fill('Rehearsal')
            button('Save current settings').click()
            page.get_by_text('Saved Rehearsal.',exact=True).wait_for()
        else:
            require(page.request.get(base+'/api/scenarios').json()[0]['name']=='Rehearsal','Saved scenario missing')
        navigate('GIS map','.stormClock')
        button('50 mm · minute 50').click()
        with sqlite3.connect(work/'data/features.sqlite') as db:
            expected=db.execute('''SELECT count(*) FROM streets WHERE area='Velachery'
                AND edge_window=0 AND channels_missing=0 AND relative_m<=-2
                AND channel_distance_m>250''').fetchone()[0]
        db.close()
        require(f'Review first ({expected})' in page.locator('.atlas .legend').last.inner_text(),
                'Screening differs from the rebuilt street database')
        button('Compare repair options').click()
        page.locator('.repairPick').wait_for()
        navigate('Optimization','.planner .choice')
        require('5,000' in page.locator('.planner .choice b').inner_text(),'Unexpected intervention')
        navigate('Municipal','.decisionGrid')
        with page.expect_download() as download:
            button('Download action plan CSV').click()
        report=download.value.path().read_text(encoding='utf-8-sig')
        rows=list(csv.DictReader(io.StringIO(report)))
        areas={'Velachery','Madipakkam','Pallikaranai'}
        require(len(rows)==3 and {r['Area'] for r in rows}==areas,'Missing municipal area')
        require(all(r['Cost (INR)']=='5000' and r['Intervention']=='Cleaning'
                    and r['Allocated total (INR)']=='15000' for r in rows),'Unexpected cost')
        require(all('Channel ID' in r and r['Coverage']!='Map unavailable' for r in rows),
                'Missing municipal map coverage')
        with page.expect_download() as printable:
            button('Download printable action plan').click()
        html=printable.value.path().read_text(encoding='utf-8-sig')
        require('Inspection locations' in html and '₹15,000 allocated' in html,'Incomplete printable plan')
        page.unroute('**/api/weather/*')
        page.route('**/api/weather/*',lambda route:route.fulfill(status=503,json={'detail':'Offline'}))
        page.reload()
        navigate('Municipal','.decisionGrid')
        button('Retry Velachery').wait_for()
        require(not button('Download action plan CSV').count(),'Incomplete forecast allowed export')
        navigate('Data quality','.qcStats')
        page.get_by_text('Training blocked',exact=True).first.wait_for()
        for name,selector in [('Reports','.pager'),('Observations','.field'),('Inspections','.orders'),
                              ('Notifications','.notices'),('Administration','.accounts')]:
            navigate(name,selector)
        button('Sign out').click()
        page.locator('.login').wait_for()
        require(not errors,str(errors))
        page.close()
    finally:
        server.terminate()
        server.wait(timeout=15)


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as folder, sync_playwright() as playwright:
        work=Path(folder)
        stage(work)
        password=secrets.token_urlsafe(24)
        browser=playwright.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'))
        try:
            visit(browser,work,password,1280,True)
            visit(browser,work,password,390,False)
        finally:
            browser.close()
        print('Rehearsal passed using simulated weather and a temporary database.')
