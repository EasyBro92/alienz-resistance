# Graba frases con Chatterbox (español de España), solo con el procesador.
#   entorno/Scripts/python -I grabar.py <guion.json> <carpeta> [hilos] [parte/total]
# guion.json: [{ "id", "ref", "texto", "emocion", "cfg", "temp", "semillas": [..] }]
import json, sys, time, random
from pathlib import Path
AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import numpy as np, torch, soundfile as sf
from safetensors.torch import load_file
from chatterbox.src.chatterbox import tts as T

guion, salida = json.loads(Path(sys.argv[1]).read_text('utf-8')), Path(sys.argv[2])
torch.set_num_threads(int(sys.argv[3]) if len(sys.argv) > 3 else 6)
if len(sys.argv) > 4:
    p, n = map(int, sys.argv[4].split('/')); guion = guion[p::n]
salida.mkdir(parents=True, exist_ok=True)
M = AQUI / 'modelo'
# Con los pesos leídos del disco sin copiarlos (`assign`): el PC tiene
# 16 GB y suele haber otra sesión trabajando. Primero las voces base y luego frase a frase.
import gc
def di(*a): print(f'[{time.time()-t0:.0f} s]', *a, flush=True)
t0 = time.time()
quedan = [(f, s) for f in guion for s in f.get('semillas', [1]) if not (salida / f"{f['id']}-{s}.wav").exists()]
if not quedan: sys.exit()
ve = T.VoiceEncoder(); ve.load_state_dict(load_file(M / 've.safetensors')); ve.eval()
g = T.S3Gen(); g.load_state_dict(load_file(M / 's3gen_v3.safetensors'), strict=False, assign=True); g.eval()
tok = T.MTLTokenizer(str(M / T.TOKENIZER_FILENAME))
class Hueco: pass
h = Hueco(); h.hp = T.T3ConfigMultilingual()
m = T.ChatterboxTTS(h, g, ve, tok, 'cpu')
voz = {}
with torch.inference_mode():
    for r in sorted({f['ref'] for f, _ in quedan}):
        m.prepare_conditionals(str(AQUI / r)); voz[r] = m.conds
di('voces base')
c = T.T3ConfigMultilingual(); c.text_tokens_dict_size = T.T3_TEXT_VOCAB_SIZE
t3 = T.T3(c); t3.load_state_dict(load_file(M / T.T3_FILENAME), assign=True); t3.eval(); gc.collect()
di('modelo de habla')
F = torch.nn.functional
for f, s in quedan:
    torch.manual_seed(s); random.seed(s); np.random.seed(s)
    b = voz[f['ref']].t3
    cond = T.T3Cond(speaker_emb=b.speaker_emb, cond_prompt_speech_tokens=b.cond_prompt_speech_tokens, emotion_adv=f['emocion'] * torch.ones(1, 1, 1))
    x = tok.text_to_tokens(T.punc_norm(f['texto']), language_id='es')
    x = torch.cat([x, x]); x = F.pad(F.pad(x, (1, 0), value=c.start_text_token), (0, 1), value=c.stop_text_token)
    with torch.inference_mode():
        y = t3.inference(t3_cond=cond, text_tokens=x, max_new_tokens=300, temperature=f.get('temp', .8), cfg_weight=f['cfg'])[0]
    y = T.drop_invalid_tokens(y); di('habla', f['id'], s, len(y), 'trozos')
    with torch.inference_mode(): w, _ = g.inference(speech_tokens=y, ref_dict=voz[f['ref']].gen)
    w = w.squeeze(0).cpu().numpy()[:max(1, len(y) - 1) * (T.S3GEN_SR // T.S3_TOKEN_RATE)]
    w = m.watermarker.apply_watermark(w, sample_rate=m.sr)
    w = w * min(1, .95 / max(1e-6, np.abs(w).max()))  # los gritos pasan de 1 y el .wav los cortaría
    sf.write(salida / f"{f['id']}-{s}.wav", w, m.sr); di('sonido', f"{len(w)/m.sr:.1f} s, pico {np.abs(w).max():.2f}")
