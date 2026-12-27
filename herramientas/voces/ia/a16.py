import json, librosa, soundfile as sf
from concurrent.futures import ThreadPoolExecutor
t=json.load(open('tomas-juego.json',encoding='utf8'))
def f(x):
    w,_=librosa.load(x['wav'],sr=16000); sf.write(f"oir/{x['id']}-{x['s']}.wav",w,16000)
with ThreadPoolExecutor(6) as p: list(p.map(f,t))
print(len(t))
