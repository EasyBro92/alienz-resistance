// node rehacer.mjs pedir <semilla...>  → guion.json y tomas-juego.json con las dudosas
// node rehacer.mjs elegir              → tomas.json: la toma que mejor se entiende y sin fallos de medida
import fs from 'fs'
const J=p=>JSON.parse(fs.readFileSync(p)),W=(p,x)=>fs.writeFileSync(p,JSON.stringify(x))
const [,,q,...s]=process.argv
if(q==='pedir'){const d=new Set(J('dudosas.json')),sem=s.map(Number)
 const g=J('guion-todo.json').filter(f=>d.has(f.id));W('guion.json',g.map(f=>({...f,semillas:sem})))
 W('tomas-juego.json',g.flatMap(f=>sem.map(x=>({id:f.id,s:x,quien:f.quien,momento:f.momento,texto:f.texto,wav:`juego/${f.id}-${x}.wav`}))))
 W('guion-medir.json',g.flatMap(f=>sem.map(x=>({...f,semillas:[x]}))));console.log(g.length,'frases')
}else{const {error}=await import('./comparar.mjs');const v=J('intentos.json');for(const m of J('medidas.json'))(v[m.id]??={})[m.s]=m.falta;W('intentos.json',v)
 const T='../z-resistance/herramientas/voces/tomas.json',t=J(T);const tx=Object.fromEntries(J('guion-todo.json').map(f=>[f.id,f.texto]))
 for(const id of J('dudosas-1.json')){const c=[]
  for(const f of fs.readdirSync('oir')){const r=f.match(/^(.*)-(\d+)\.wav\.txt$/);if(!r||r[1]!==id)continue
   const o=fs.readFileSync('oir/'+f,'utf8').trim();c.push({s:+r[2],e:error(tx[id],o)+.12*(v[id]?.[r[2]]??1),o})}
  c.sort((a,b)=>a.e-b.e);if(c[0].s===1)delete t[id];else t[id]=c[0].s;if(c[0].e>.15)console.log(c[0].e.toFixed(2),tx[id],'→',c[0].o)}
 fs.writeFileSync(T,JSON.stringify(Object.fromEntries(Object.entries(t).sort()))+'\n')}
