#!/usr/bin/python3
import json, os, socket, struct, sys, threading, queue, time, uuid
from pathlib import Path
import websocket
import artwork, catalog, phoenix_auth, subprocess

home = Path.home()
phoenix = home/'Documents/Phoenix/bin/discord-phoenix'
keys = {}
jobs = queue.Queue(32)
wake, notify = socket.socketpair()
notify.setblocking(False)
ready = threading.Event()
stop = threading.Event()
voice = {}
status = 'Connecting to Discord Phoenix…'
dialog = None
retry = threading.Event()


def account(context, command):
    global dialog
    pending = dialog is not None and dialog.poll() is None
    if command == 'authorise' and not ready.is_set() and not pending:
        try:
            dialog = subprocess.Popen([sys.executable, str(Path(__file__).with_name('authorize.py'))])
            pending = True
            def wait_for_window(process):
                process.wait()
                retry.set()
            threading.Thread(target=wait_for_window, args=(dialog,), daemon=True).start()
        except OSError:
            send('sendToPropertyInspector', context, accountStatus='Cannot open the authorisation window.')
            return
    label = 'Connected to Discord Phoenix' if ready.is_set() else status
    send('sendToPropertyInspector', context, accountStatus=label,
         pending=pending, connected=ready.is_set())

media_events = {'VIDEO_STATE_UPDATE':'video','SCREENSHARE_STATE_UPDATE':'screenshare'}
fields = {'togglemute':'mute','toggledeafen':'deaf','togglevideo':'video',
          'togglescreenshare':'screenshare'}

def send(event, context, **payload):
    ws.send(json.dumps(dict(event=event,context=context,payload=payload)))

def paint(context):
    action, _ = keys.get(context,('',{}))
    field = fields.get(action)
    if field and field in voice:
        send('setState',context,state=int(voice[field]))

def update(data):
    before=voice.copy()
    voice.update({k:data[k] for k in fields.values() if isinstance(data.get(k),bool)})
    if voice==before: return
    for context,(action,_) in list(keys.items()):
        field=fields.get(action)
        if before.get(field)!=voice.get(field): paint(context)

class Rejected(RuntimeError): pass

class RPC:
    def __init__(self,s):
        self.s = s
        self.pending = {}

    def write(self,op,data):
        raw=json.dumps(data).encode()
        self.s.sendall(struct.pack('<II',op,len(raw))+raw)

    def read(self):
        def exact(n):
            b=bytearray()
            while len(b)<n:
                chunk=self.s.recv(n-len(b))
                if not chunk: raise ConnectionError()
                b.extend(chunk)
            return b
        op,n=struct.unpack('<II',exact(8))
        if n>16777216: raise ValueError()
        d=json.loads(exact(n))
        if op==2: raise ConnectionError()
        if op==3: self.write(4,d)
        if op==1 and d.get('evt')=='VOICE_SETTINGS_UPDATE': update(d['data'])
        if op==1 and d.get('evt') in media_events:
            update({media_events[d['evt']]:(d.get('data') or {}).get('active')})
        if op==1 and d.get('nonce') in self.pending:
            ctx,_=self.pending.pop(d['nonce'])
            if d.get('evt')=='ERROR':
                print('Soundboard rejected', (d.get('data') or {}).get('code'), file=sys.stderr)
                if ctx: send('showAlert',ctx)
        return d if op==1 else {}

    def call(self,cmd,args=None,**extra):
        nonce=uuid.uuid4().hex
        self.write(1,dict(cmd=cmd,args=args or {},nonce=nonce,**extra))
        while True:
            d=self.read()
            if d.get('nonce')!=nonce: continue
            if d.get('evt')=='ERROR': raise Rejected(cmd,d['data'].get('code'))
            return d.get('data')

    def connect(self, client_id):
        self.s.settimeout(60)
        self.s.connect(os.environ['XDG_RUNTIME_DIR']+'/discord-ipc-0')
        pid,uid,_=struct.unpack('3i',self.s.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))
        if uid!=os.getuid() or not phoenix.samefile(f'/proc/{pid}/exe'):
            raise PermissionError()
        self.write(0,dict(v=1,client_id=client_id))
        if self.read().get('evt')!='READY': raise ConnectionError()

    def login(self):
        credentials = phoenix_auth.load()
        self.connect(credentials['client_id'])
        self.call('AUTHENTICATE',dict(access_token=credentials['access_token']))
        update(self.call('GET_VOICE_SETTINGS'))
        for event in ('VOICE_SETTINGS_UPDATE', *media_events):
            try: self.call('SUBSCRIBE',evt=event)
            except Rejected as exc: print('Subscription unavailable',event,exc,file=sys.stderr)

    def press(self,action,params,context=None):
        if action in ('togglemute','toggledeafen'):
            field='mute' if action=='togglemute' else 'deaf'
            current=self.call('GET_VOICE_SETTINGS')
            self.call('SET_VOICE_SETTINGS',{field:not current[field]})
            update(self.call('GET_VOICE_SETTINGS'))
        elif action=='soundboard':
            sound=params.get('sound') or {}
            args={'sound_id':str(sound['sound_id'])}
            if sound.get('guild_id'): args['guild_id']=str(sound['guild_id'])
            # Match replies in read(), including during unrelated blocking calls.
            now=time.monotonic()
            self.pending={k:v for k,v in self.pending.items() if now-v[1]<15}
            if len(self.pending)>=32: raise Rejected('Soundboard busy')
            nonce=uuid.uuid4().hex
            self.pending[nonce]=(context,now)
            self.write(1,dict(cmd='PLAY_SOUNDBOARD_SOUND',args=args,nonce=nonce))
            catalog.record(args['sound_id'])

        else:
            self.call({'togglevideo':'TOGGLE_VIDEO','togglescreenshare':'TOGGLE_SCREENSHARE'}[action])

def worker():
    global status
    import select
    while not stop.is_set():
        context=None
        try:
            with socket.socket(socket.AF_UNIX) as s:
                rpc=RPC(s)
                rpc.login()
                picker=catalog.Catalog()
                ready.set()
                print("Phoenix connected, visible keys",len(keys),file=sys.stderr)
                last=time.monotonic()
                while not stop.is_set():
                    active=select.select([s,wake],[],[],0 if not jobs.empty() else 1)[0]
                    if wake in active: wake.recv(4096)
                    if s in active: rpc.read()
                    if time.monotonic()-last>15:
                        update(rpc.call('GET_VOICE_SETTINGS'))
                        last=time.monotonic()
                    try: context,action,params,when=jobs.get_nowait()
                    except queue.Empty: continue
                    try:
                        if time.monotonic()-when>(0.25 if action=="soundboard" else 2): raise ValueError()
                        if action=='list':
                            payload=picker.get(rpc,keys,params.get('refresh',False))
                            send('sendToPropertyInspector',context,**payload)
                            print('Phoenix picker:',len(payload['sounds']),'sounds,',len(payload['guilds']),'servers',file=sys.stderr)
                        else:
                            rpc.press(action,params,context)
                    except (Rejected,KeyError,ValueError) as e:
                        print(e if isinstance(e,Rejected) else type(e).__name__,file=sys.stderr)
                        send('showAlert',context)
                    context=None
        except Exception as e:
            ready.clear()
            voice.clear()
            if context: send('showAlert',context)
            print(e if isinstance(e,Rejected) else type(e).__name__,file=sys.stderr)
            if isinstance(e, phoenix_auth.AuthError):
                status = str(e)
            elif isinstance(e, Rejected):
                status = 'Discord rejected the request. Authorise again.'
            else:
                status = 'Cannot reach Discord Phoenix. Check that it is running.'
            retry.wait(5)
            retry.clear()

def draw_sound(ctx,params):
    sound=(params or {}).get('sound') or {}
    try:
        image=artwork.icon(sound)
    except Exception as exc:
        print('Sound icon unavailable:',type(exc).__name__,file=sys.stderr)
        image=None
    # Ignore a late CDN response after a different sound or profile was selected.
    if keys.get(ctx,(None,None))[1] is not params: return
    send('setImage',ctx,image=image or 'soundboard0.svg',state=0)
    send('setTitle',ctx,title='' if image else (sound.get('name') or '')[:8],state=0)

def message(client,raw):
    d=json.loads(raw)
    event=d['event']
    ctx=d.get('context')
    if event=='willDisappear':
        keys.pop(ctx,None)
    elif event in ('willAppear','didReceiveSettings','keyDown','sendToPlugin'):
        action=d.get('action','').split('.')[-1]
        if event == 'sendToPlugin' and (d.get('payload') or {}).get('account'):
            account(ctx, d['payload']['account'])
            return
        if event=="keyDown": print("Pressed",action,file=sys.stderr)
        params=d.get('payload',{}).get('settings',keys.get(ctx,('',{}))[1])
        if event in ('willAppear','didReceiveSettings'):
            keys[ctx]=(action,params)
            paint(ctx)
            if action=="soundboard": artwork.pool.submit(draw_sound,ctx,params)
        elif event=='sendToPlugin' and (not ready.is_set() or jobs.full()):
            send('sendToPropertyInspector',ctx,waiting=True)
        elif ready.is_set() and not jobs.full():
            if event=='sendToPlugin': params=d.get('payload') or {}
            jobs.put_nowait((ctx,'list' if event=='sendToPlugin' else action,params,time.monotonic()))
            try: notify.send(b'x')
            except BlockingIOError: pass
        else: send('showAlert',ctx)

if __name__=='__main__':
    args=dict(zip(sys.argv[1::2],sys.argv[2::2]))
    def opened(client):
        client.send(json.dumps(dict(event=args['-registerEvent'],uuid=args['-pluginUUID'])))
        threading.Thread(target=worker,daemon=True).start()
    ws=websocket.WebSocketApp('ws://127.0.0.1:'+args['-port'],on_open=opened,on_message=message,on_error=lambda w,e: print("Deck",type(e).__name__,file=sys.stderr))
    ws.run_forever()
    stop.set()
