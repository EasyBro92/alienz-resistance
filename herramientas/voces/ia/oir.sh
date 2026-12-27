# Transcribe lo de tomas-juego.json que aún no esté oído (oir/<id>-<toma>.wav.txt).
cd "C:/Users/Isidro/Documents/apps isidro/Apps de claude/_voces-ia"
[ -n "$LISTA" ] || node tomas-juego.mjs
PYTHONUTF8=1 entorno/Scripts/python -I a16.py
W=../maga-taco-dash/herramientas/_trump/programa/bin/Release/whisper-cli.exe
node -e "const f=require('fs');const l=JSON.parse(f.readFileSync('tomas-juego.json')).map(t=>'oir/'+t.id+'-'+t.s+'.wav').filter(p=>!f.existsSync(p+'.txt'));for(const k of [0,1])f.writeFileSync('oir'+k+'.txt',l.filter((_,i)=>i%2==k).join('\n'))"
for k in 0 1; do [ -s oir$k.txt ] && xargs -n 60 $W -m whisper/ggml-small.bin -l es -t 6 -nt -otxt < oir$k.txt > oir$k.log 2>&1 & done; wait
ls oir/*.txt | wc -l
