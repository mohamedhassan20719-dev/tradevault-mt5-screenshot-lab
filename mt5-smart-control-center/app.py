import os, secrets, subprocess
from pathlib import Path
from typing import Optional
import MetaTrader5 as mt5
from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException, Depends
from fastapi.responses import HTMLResponse
load_dotenv()
TOKEN=os.getenv('MT5_CONTROL_TOKEN','')
TERMINAL=Path(os.getenv('MT5_TERMINAL_PATH',r'C:\Program Files\MetaTrader 5\terminal64.exe'))
app=FastAPI(title='MT5 Smart Control Center',docs_url=None,redoc_url=None)
def auth(authorization: Optional[str]=Header(default=None)):
    if not TOKEN or TOKEN=='replace-with-a-long-random-secret': raise HTTPException(503,'Set MT5_CONTROL_TOKEN in .env first')
    if not authorization or not secrets.compare_digest(authorization,'Bearer '+TOKEN): raise HTTPException(401,'Unauthorized')
def connect():
    if not mt5.initialize(path=str(TERMINAL)): raise HTTPException(503,f'MT5 initialize failed: {mt5.last_error()}')
@app.get('/health')
def health(): return {'ok':True}
@app.get('/',response_class=HTMLResponse)
def home():
    return '''<!doctype html><html><meta name=viewport content='width=device-width,initial-scale=1'><title>MT5 Control</title><style>body{font:17px system-ui;background:#101827;color:white;max-width:650px;margin:auto;padding:18px}button,input{font:inherit;padding:13px;margin:6px 0;width:100%;box-sizing:border-box;border:0;border-radius:9px}button{background:#2563eb;color:white}.card{background:#1d2a3d;padding:14px;border-radius:13px;margin:12px 0}pre{white-space:pre-wrap;overflow-wrap:anywhere}</style><h2>MT5 Smart Control Center</h2><div class=card><input id=t type=password placeholder='API token'><button onclick=refresh()>Connect / Refresh</button></div><div class=card><h3>Account</h3><pre id=s>Not connected</pre></div><div class=card><h3>Open positions</h3><pre id=p>—</pre></div><div class=card><button onclick="post('/api/ea/pause')">Pause cooperating EA</button><button onclick="post('/api/ea/resume')">Resume cooperating EA</button><button onclick="post('/api/terminal/start')">Start MT5</button><button onclick="if(confirm('Stop MT5? This does not close trades.'))post('/api/terminal/stop')">Stop MT5</button></div><script>const h=()=>({'Authorization':'Bearer '+document.getElementById('t').value});async function req(u,m='GET'){let r=await fetch(u,{method:m,headers:h()});let j=await r.json();if(!r.ok)throw Error(j.detail||r.status);return j}async function refresh(){try{document.getElementById('s').textContent=JSON.stringify(await req('/api/status'),null,2);document.getElementById('p').textContent=JSON.stringify(await req('/api/positions'),null,2)}catch(e){document.getElementById('s').textContent=e.message}}async function post(u){try{alert(JSON.stringify(await req(u,'POST')));refresh()}catch(e){alert(e.message)}}</script></html>'''
@app.get('/api/status',dependencies=[Depends(auth)])
def status():
    connect()
    try:
        a=mt5.account_info(); t=mt5.terminal_info()
        if a is None: raise HTTPException(503,'Log in to an MT5 account on Windows first')
        return {'connected':t is not None,'login':a.login,'server':a.server,'currency':a.currency,'balance':a.balance,'equity':a.equity,'profit':a.profit,'trade_allowed':a.trade_allowed}
    finally: mt5.shutdown()
@app.get('/api/positions',dependencies=[Depends(auth)])
def positions():
    connect()
    try:
        rows=mt5.positions_get() or []
        return {'count':len(rows),'positions':[{'ticket':x.ticket,'symbol':x.symbol,'volume':x.volume,'profit':x.profit,'price_open':x.price_open,'price_current':x.price_current,'sl':x.sl,'tp':x.tp} for x in rows]}
    finally: mt5.shutdown()
@app.post('/api/terminal/start',dependencies=[Depends(auth)])
def start():
    if not TERMINAL.exists(): raise HTTPException(404,f'MT5 terminal not found: {TERMINAL}')
    subprocess.Popen([str(TERMINAL)],close_fds=True); return {'started':True}
@app.post('/api/terminal/stop',dependencies=[Depends(auth)])
def stop():
    r=subprocess.run(['taskkill','/IM','terminal64.exe'],capture_output=True,text=True)
    if r.returncode not in (0,128): raise HTTPException(500,r.stderr or 'Could not stop terminal')
    return {'stop_requested':True,'warning':'Open broker-side positions are not closed.'}
def switch(paused):
    connect()
    try:
        mt5.global_variable_set('MT5SCC_PAUSED',1.0 if paused else 0.0)
        return {'paused':paused,'note':'Only EAs coded to read MT5SCC_PAUSED will obey.'}
    finally: mt5.shutdown()
@app.post('/api/ea/pause',dependencies=[Depends(auth)])
def pause(): return switch(True)
@app.post('/api/ea/resume',dependencies=[Depends(auth)])
def resume(): return switch(False)