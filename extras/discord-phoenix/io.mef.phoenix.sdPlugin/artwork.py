"""Render each sound's custom or Unicode emoji independently of audio playback."""
import base64, hashlib, io, os, tempfile, urllib.request
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

pool=ThreadPoolExecutor(3)
cache=Path(os.getenv('XDG_CACHE_HOME',Path.home()/'.cache'))/'discord-phoenix-deck'/'icons'

def render(sound):
    eid=str(sound.get('emoji_id') or '')
    name=sound.get('emoji_name') or ''
    key=hashlib.sha256(('v1:'+eid+':'+name).encode()).hexdigest()
    path=cache/(key+'.png')
    if path.exists(): return path.read_bytes()
    from PIL import Image, ImageDraw, ImageFont, ImageOps
    if eid.isascii() and eid.isdigit() and len(eid)<=20:
        req=urllib.request.Request('https://cdn.discordapp.com/emojis/'+eid+'.png?size=128',
                                   headers={'User-Agent':'Discord-Phoenix-Deck/0.1.6'})
        with urllib.request.urlopen(req,timeout=5) as response:
            data=response.read(1024*1024)
        im=Image.open(io.BytesIO(data),formats=['PNG'])
        if max(im.size)>1024: raise ValueError('oversized image')
        im=im.convert('RGBA')
    elif name and not eid:
        font=ImageFont.truetype('NotoColorEmoji.ttf',109)
        im=Image.new('RGBA',(320,180))
        ImageDraw.Draw(im).text((0,0),name[:32],font=font,embedded_color=True)
    else: return None
    if not im.getbbox(): return None
    glyph=ImageOps.contain(im.crop(im.getbbox()),(104,104),Image.Resampling.LANCZOS)
    tile=Image.new('RGB',(144,144),'#5865F2')
    tile.paste(glyph,((144-glyph.width)//2,(144-glyph.height)//2),glyph)
    cache.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=cache,delete=False) as f:
        tile.save(f,'PNG')
    os.replace(f.name,path)
    return path.read_bytes()

def icon(sound):
    data=render(sound)
    return 'data:image/png;base64,'+base64.b64encode(data).decode() if data else None
