# Las dos muestras (tranquila y agitada) de cada uno, a partir de las voces crudas.
import json, os, numpy as np, librosa, soundfile as sf
os.makedirs('refs/juego', exist_ok=True)
for k, (v, tam, prisa, _) in json.load(open('bases.json')).items():
    for c in ('calma', 'grito'):
        w, _sr = librosa.load('refs/es_es_f1.wav' if v == 'f1' else f'refs/crudas/{v}-{c}.wav', sr=24000)
        if v == 'f1': w = w[:24000 * 10]
        w = librosa.resample(w, orig_sr=24000 * tam, target_sr=24000)
        # al remuestrear se alarga o se encoge: se deshace, y al gritar va con prisa
        r = (prisa * 1.05 if c == 'grito' else 1 + (prisa - 1) / 2) / tam
        if abs(r - 1) > .01: w = librosa.effects.time_stretch(w, rate=r)
        w = w / max(1e-6, np.abs(w).max()) * .9
        sf.write(f'refs/juego/{k}-{c}.wav', w, 24000)
        print(k, c, round(len(w) / 24000, 1), 's, tono', int(np.nanmedian(librosa.yin(w, fmin=60, fmax=450, sr=24000))))
