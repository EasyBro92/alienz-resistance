# Repasa las grabaciones del juego y señala las que hay que repetir.
#   entorno/Scripts/python -I medir-juego.py          usa guion-todo.json y juego/
# Mira: ritmo (letras por segundo: muy lento = balbuceo o cola inventada; muy rápido =
# se ha comido palabras), silencios de dentro, y que el tono sea el de ESE personaje.
import json, os, sys, numpy as np, librosa, soundfile as sf
from concurrent.futures import ProcessPoolExecutor
D = 'juego'
def mide(f):
    p = f"{D}/{f['id']}-{f['semillas'][0]}.wav"
    if not os.path.exists(p): return None
    w, sr = librosa.load(p, sr=16000)
    r = librosa.feature.rms(y=w, hop_length=160)[0]; suena = r > r.max() * .06
    i = np.where(suena)[0]; dur = max(.05, (i[-1] - i[0]) / 100); hueco = n = 0
    for v in suena[i[0]:i[-1]]: n = 0 if v else n + 1; hueco = max(hueco, n)
    f0, vz, _ = librosa.pyin(w, fmin=60, fmax=600, sr=16000, frame_length=1024, hop_length=320)
    f0 = f0[vz]; tono = float(np.median(f0)) if len(f0) > 3 else 0
    semis = 12 * np.log2(np.percentile(f0, 90) / np.percentile(f0, 10)) if len(f0) > 3 else 0
    letras = sum(c.isalpha() for c in f['texto'])
    return dict(id=f['id'], s=f['semillas'][0], quien=f['quien'], ref=f['ref'].split('/')[-1][:-4], texto=f['texto'], letras=letras, dur=round(dur, 2), ritmo=round(letras / dur, 1), hueco=hueco / 100, tono=round(tono), semis=round(float(semis), 1))
if __name__ == '__main__':
    g = json.load(open(sys.argv[1] if len(sys.argv) > 1 else 'guion-todo.json', encoding='utf8'))
    with ProcessPoolExecutor(6) as p: R = [r for r in p.map(mide, g, chunksize=8) if r]
    med = {}
    for r in R: med.setdefault(r['ref'], []).append(r['tono'] or np.nan)
    med = {k: float(np.nanmedian(v)) for k, v in med.items()}
    malas = 0
    for r in R:
        m = []
        # una frase corta ("Uno.") va siempre lenta: se le perdona
        minimo = 7.5 if r['letras'] > 14 else 5 if r['letras'] > 7 else 2.2
        if r['ritmo'] < minimo: m.append('lenta')
        if r['ritmo'] > 21: m.append('corta')
        if r['hueco'] > .75: m.append('silencio')
        if not r['tono'] and r['letras'] > 7: m.append('sin voz')
        if r['tono'] and abs(12 * np.log2(r['tono'] / med[r['ref']])) > 6: m.append('tono')
        r['mal'] = m; r['falta'] = len(m) + 2 * ('tono' in m) + ('corta' in m); malas += bool(m)
    med = {k: v if v == v else 1 for k, v in med.items()}
    for k in sorted(med): print(k, round(med[k]), 'Hz ·', len([1 for r in R if r['ref'] == k]), '· semis', round(float(np.mean([r['semis'] for r in R if r['ref'] == k])), 1), '· ritmo', round(float(np.mean([r['ritmo'] for r in R if r['ref'] == k])), 1))
    print(len(R), 'medidas,', malas, 'a repetir')
    for r in R:
        if r['mal']: print(' ', ','.join(r['mal']), r['id'], r['dur'], 's', r['ritmo'], 'l/s', r['tono'], 'Hz ·', r['texto'])
    json.dump(R, open('medidas.json', 'w', encoding='utf8'), ensure_ascii=False)
