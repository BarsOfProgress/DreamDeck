"""Shared sound picker data for OpenDeck's per-key inspectors."""
import json, time, os, sys
from pathlib import Path

usage=Path(os.getenv('XDG_STATE_HOME',Path.home()/'.local/state'))/'discord-phoenix-deck'/'usage.json'
try:
    counts=json.loads(usage.read_text())
    if not isinstance(counts,dict): counts={}
except (OSError,ValueError):
    counts={}

def record(sid):
    counts[sid]=counts.get(sid,0)+1
    try:
        usage.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
        tmp=usage.with_suffix('.tmp')
        tmp.write_text(json.dumps(counts))
        tmp.replace(usage)
    except OSError:
        print('Cannot save local sound counts',file=sys.stderr)

class Catalog:
    def __init__(self):
        self.updated=None

    def get(self,rpc,keys,refresh=False):
        age=time.monotonic()-self.updated if self.updated is not None else float('inf')
        if age>(0 if refresh else 30):
            self.sounds=rpc.call('GET_SOUNDBOARD_SOUNDS') or []
            ids={s.get('guild_id') for s in self.sounds}
            try:
                guilds=rpc.call('GET_GUILDS')['guilds']
            except (RuntimeError,KeyError,TypeError):
                guilds=[]
            self.guilds=[{k:g.get(k) for k in ('id','name','icon_url')} for g in guilds if g.get('id') in ids]
            self.updated=time.monotonic()
        present={str(s['sound_id']) for s in self.sounds}
        frequent=[i for i in sorted(counts,key=counts.get,reverse=True) if i in present][:6]
        assigned=[str(((p or {}).get('sound') or {}).get('sound_id')) for a,p in list(keys.values()) if a=='soundboard']
        return dict(sounds=self.sounds,guilds=self.guilds,frequent=frequent,
                    assigned=list(dict.fromkeys(i for i in assigned if i in present))[:6])
