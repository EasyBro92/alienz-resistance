cd "C:/Users/Isidro/Documents/apps isidro/Apps de claude/_voces-ia"
export PYTHONUTF8=1
for k in 0 1; do entorno/Scripts/python -I grabar.py guion.json juego 6 $k/2 > j$k.log 2>&1 & done; wait
tail -qn 1 j0.log j1.log
# la mediana de tono de cada voz hay que sacarla con todas, no solo con las dudosas
node -e "const f=require('fs');f.writeFileSync('guion-m2.json',JSON.stringify([...JSON.parse(f.readFileSync('guion-todo.json')),...JSON.parse(f.readFileSync('guion-medir.json'))]))"
entorno/Scripts/python -I -W ignore medir-juego.py guion-m2.json | grep medidas
LISTA=1 bash oir.sh
node rehacer.mjs elegir
