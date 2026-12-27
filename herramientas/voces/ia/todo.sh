# Graba todo lo que falte y repasa tres veces lo que salga mal. Se puede cortar y
# volver a lanzar: lo hecho no se repite.
cd "C:/Users/Isidro/Documents/apps isidro/Apps de claude/_voces-ia"
C=../z-resistance/herramientas/voces/chatterbox.mjs
export PYTHONUTF8=1
for v in 1 2 3 4; do
  node $C guion
  entorno/Scripts/python -I grabar.py guion.json juego 6 0/2 > j0.log 2>&1 & a=$!
  entorno/Scripts/python -I grabar.py guion.json juego 6 1/2 > j1.log 2>&1 & b=$!
  wait $a; ra=$?; wait $b; rb=$?
  echo "vuelta $v: $ra $rb, $(ls juego | wc -l) archivos"
  [ $ra$rb = 00 ] || { tail -n 5 j0.log j1.log; exit 1; }
  entorno/Scripts/python -I -W ignore medir-juego.py guion-todo.json > medida-$v.txt || { tail medida-$v.txt; exit 1; }
  grep medidas medida-$v.txt; node $C repasar
done
# Tras el último repaso puede haber cambiado la toma elegida, pero ya está grabada.
node $C guion
