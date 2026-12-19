# A blank Legcord (no account) driven through the DevTools protocol: a page of icons, compared with the first run that works (normally the CPU drawing).
import base64,json,os,random,shutil,signal,socket,struct,subprocess,sys,time,urllib.request
import gi; gi.require_version('GdkPixbuf','2.0')
from gi.repository import GdkPixbuf
B='/tmp/ffx'; random.seed(5); C=['M12 2 C6 2 2 6 2 12 S6 22 12 22 22 18 22 12 18 2 12 2 Z M8 9 a2 2 0 1 0 .1 0 Z M16 9 a2 2 0 1 0 .1 0 Z','M8 5 v14 l11 -7 Z','M12 14 a3 3 0 0 0 3 -3 V5 a3 3 0 0 0 -6 0 v6 a3 3 0 0 0 3 3 Z M5 11 a7 7 0 0 0 14 0 h-2 a5 5 0 0 1 -10 0 Z','M10 4 H4 a2 2 0 0 0 -2 2 v12 a2 2 0 0 0 2 2 h16 a2 2 0 0 0 2 -2 V8 a2 2 0 0 0 -2 -2 h-8 Z','M5 3 L4 8 H1 v2 h3 l-1 4 H0 v2 h3 l-1 5 h2 l1 -5 h5 l-1 5 h2 l1 -5 h4 v-2 h-4 l1 -4 h4 V8 h-3 l1 -5 h-2 l-1 5 H7 l1 -5 Z']
N=40*14
open(B+'/icons.html','w').write('<!doctype html><meta charset=utf-8><body style="margin:0;background:#202024"><div style="width:1280px">'+''.join(f'<svg style="position:absolute;left:{(i%40)*32+4}px;top:{i//40*32+4}px" width=24 height=24 viewBox="0 0 24 24"><path fill="#dde" fill-rule="evenodd" d="{C[i%5]}"/></svg>' for i in range(N))+'<script>let k=0;setInterval(()=>{k++;document.querySelectorAll("svg").forEach((s,i)=>{if((i+k)%3==0)s.style.color="rgb("+(k%9)+",0,0)",s.firstChild.setAttribute("fill",k%2?"#dde":"#dddeee")})},60)</script>')
class CDP:
    def __init__(s,u):
        h,p=u[5:].split('/',1); a,b=h.split(':'); s.k=socket.create_connection((a,int(b)),10); s.k.sendall(f'GET /{p} HTTP/1.1\r\nHost: {h}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\nSec-WebSocket-Version: 13\r\n\r\n'.encode()); r=b''
        while b'\r\n\r\n' not in r: r+=s.k.recv(1)
        s.n=0
    def recv(s,n):
        d=b''
        while len(d)<n: d+=s.k.recv(n-len(d))
        return d
    def __call__(s,m,**p):
        s.n+=1; d=json.dumps({'id':s.n,'method':m,'params':p}).encode(); q=os.urandom(4); l=len(d); s.k.sendall(b'\x81'+(bytes([128|l]) if l<126 else b'\xfe'+struct.pack('>H',l))+q+bytes(c^q[i%4] for i,c in enumerate(d)))
        while True:
            t=b''
            while True:
                a,b=s.recv(2); l=b&127; l=struct.unpack('>H',s.recv(2))[0] if l==126 else struct.unpack('>Q',s.recv(8))[0] if l==127 else l; t+=s.recv(l)
                if a&128: break
            r=json.loads(t)
            if r.get('id')==s.n: return r.get('result',r)
def image(name,env,flags):
    P=f'{B}/l-{name}'; shutil.rmtree(P,ignore_errors=True); os.makedirs(P+'/c/legcord/storage'); shutil.copy(B+'/settings.json',P+'/c/legcord/storage/settings.json'); port=9300+random.randrange(600)
    e={**os.environ,'HOME':P,'XDG_CONFIG_HOME':P+'/c','XDG_CACHE_HOME':P+'/k'}; e.pop('FD_MESA_DEBUG',None); e.update(env)
    f=subprocess.Popen(['/home/user/Legcord/legcord.bin','--no-sandbox',f'--user-data-dir={P}/c/legcord',f'--remote-debugging-port={port}','--remote-allow-origins=*',*flags],env=e,stdout=open(P+'.log','w'),stderr=subprocess.STDOUT,start_new_session=True)
    try:
        t=time.time(); u=None
        while not u and time.time()-t<30:
            try: u=next((x['webSocketDebuggerUrl'] for x in json.load(urllib.request.urlopen(f'http://127.0.0.1:{port}/json',timeout=2)) if x['type']=='page'),None)
            except OSError: pass
            time.sleep(.2)
        c=CDP(u); c('Page.enable'); c('Emulation.setDeviceMetricsOverride',width=1280,height=448,deviceScaleFactor=1,mobile=False); c('Page.navigate',url=f'file://{B}/icons.html'); time.sleep(2.5)
        d=base64.b64decode(c('Page.captureScreenshot',format='png')['data']); open(f'{B}/i-{name}.png','wb').write(d); g=c('Runtime.evaluate',expression='(()=>{const g=document.createElement("canvas").getContext("webgl");const x=g&&g.getExtension("WEBGL_debug_renderer_info");return g?g.getParameter(x.UNMASKED_RENDERER_WEBGL):"none"})()',returnByValue=True)['result'].get('value','?'); return f'{B}/i-{name}.png',g
    finally:
        try: os.killpg(f.pid,signal.SIGKILL)
        except ProcessLookupError: pass
        f.wait(); shutil.rmtree(P,ignore_errors=True)
def pix(p):
    b=GdkPixbuf.Pixbuf.new_from_file(p); return b.get_pixels(),b.get_rowstride(),b.get_n_channels()
R=None
for name,env,flags in (('cpu',{},['--disable-gpu']),('sysmem',{'FD_MESA_DEBUG':'sysmem'},[]),('none',{},[]),('sysmem-notile',{'FD_MESA_DEBUG':'sysmem,notile'},[]),('sysmem-noubwc',{'FD_MESA_DEBUG':'sysmem,noubwc'},[]),('sysmem-noblit',{'FD_MESA_DEBUG':'sysmem,noblit'},[]),('cpu-raster',{'FD_MESA_DEBUG':'sysmem'},['--disable-gpu-rasterization'])):
    try: p,g=image(name,env,flags)
    except Exception as x: print('icons',name,'FAILED',repr(x)[:160]); continue
    a=pix(p)
    if R is None: R=a; print('icons reference:',g[:60]); continue
    bad=0
    for i in range(N):
        x0,y0=(i%40)*32+4,i//40*32+4; s=0
        for y in range(y0,y0+24):
            for x in range(x0,x0+24): s+=abs(a[0][y*a[1]+x*a[2]+1]-R[0][y*R[1]+x*R[2]+1])
        bad+=s/576>22
    print(f'icons {name:14} {bad}/{N} different | {g[:70]}',flush=True)
