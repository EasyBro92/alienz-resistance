# ¿Se confunden dos personajes? Compara la huella de voz de lo grabado de cada uno.
import json, sys, itertools, numpy as np, torch, librosa
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from safetensors.torch import load_file
from chatterbox.src.chatterbox.models.voice_encoder import VoiceEncoder
torch.set_num_threads(4)
ve = VoiceEncoder(); ve.load_state_dict(load_file('modelo/ve.safetensors')); ve.eval()
g = {}
for r in json.load(open('medidas.json', encoding='utf8')):
    if len(g.setdefault(r['quien'], [])) < 8: g[r['quien']].append(librosa.load(f"juego/{r['id']}-{r['s']}.wav", sr=16000)[0])
e = {}
for q, l in g.items():
    x = ve.embeds_from_wavs(l, sample_rate=16000); x = np.asarray(x).mean(0); e[q] = x / np.linalg.norm(x)
p = sorted(((float(e[a] @ e[b]), a, b) for a, b in itertools.combinations(e, 2)), reverse=True)
print('los más parecidos:'); [print(' ', round(s, 3), a, b) for s, a, b in p[:14]]
