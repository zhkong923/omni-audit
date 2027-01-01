import hashlib,json,io,itertools,random,wave,base64,re
import numpy as np


def sha(b):return hashlib.sha256(b).hexdigest()


def require(ok,msg):
    if not ok:raise ValueError(msg)


def designs():
    rng=random.Random(26122701)
    out=[]
    for target,letter in itertools.product(range(4),repeat=2):
        variants=[x for x in itertools.permutations(range(4)) if x[letter]==target]
        rng.shuffle(variants)
        for duration in (6,8,10):
            for near in (0,1):
                right=1 if target==0 else 0 if target==3 else rng.randrange(2)
                margin=rng.randint(*( (300,420) if near else (600,720) ))
                center=(target+right)*duration*4000 + (-16 if right else 16)*margin
                out.append(dict(q=target,letter=letter,seconds=duration,near=near,order=list(variants.pop()),
                                center=center,hz=rng.randint(400,1100),first=(target+letter+(duration-6)//2+near)%2))
    rng.shuffle(out)
    return out


def audio(x):
    data=np.zeros(16000*x['seconds'],dtype='<i2')
    t=np.arange(6400)
    y=6000*np.sin(2*np.pi*x['hz']*t/16000)
    y[:160]*=np.linspace(0,1,160)
    y[-160:]*=np.linspace(1,0,160)
    data[x['center']-3200:x['center']+3200]=np.rint(y).astype('<i2')
    b=io.BytesIO()
    with wave.open(b,'wb') as f:
        f.setparams((1,2,16000,0,'NONE',''));f.writeframes(data.tobytes())
    return b.getvalue()


def answer(raw):
    require(raw['status_code']==200,'http')
    text=''
    for line in base64.b64decode(raw['raw_response_base64']).splitlines():
        if line.startswith(b'data:') and line[5:].strip()!=b'[DONE]':
            for c in json.loads(line[5:])['choices']:text+=c['delta'].get('content') or ''
    match=re.fullmatch(r'\s*(?:\(([A-D])\)|([A-D]))[.)]?\s*',text)
    require(match,'answer')
    return match[1] or match[2]
