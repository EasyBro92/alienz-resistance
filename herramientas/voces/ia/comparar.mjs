import fs from "fs"
export const _=0
// Lo que se oye contra lo que debía decir: letras cambiadas sobre el total.

const NUM={1:'uno',2:'dos',3:'tres',4:'cuatro',6:'seis',8:'ocho',10:'diez',20:'veinte',200:'doscientos',2012:'dosmildoce'}
const n=s=>s.toLowerCase().replace(/\d+/g,d=>NUM[d]??d).replace(/boom|bom\b/g,'bum').replace(/hood/g,'jud').replace(/drone/g,'dron').normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/[^a-z0-9]/g,'').replace(/h/g,'').replace(/v/g,'b').replace(/z|c(?=[ei])/g,'s').replace(/qu|k/g,'c').replace(/y|ll/g,'i').replace(/g(?=[ei])/g,'j')
const dist=(a,b)=>{let p=[...Array(b.length+1).keys()];for(let i=1;i<=a.length;i++){const q=[i];for(let j=1;j<=b.length;j++)q[j]=Math.min(p[j]+1,q[j-1]+1,p[j-1]+(a[i-1]!==b[j-1]));p=q}return p[b.length]}
export const error=(texto,o)=>{const a=n(texto);return dist(a,n(o))/a.length}
if(process.argv[1].endsWith('comparar.mjs')){
const R=[]
for(const t of JSON.parse(fs.readFileSync('tomas-juego.json'))){const p=`oir/${t.id}-${t.s}.wav.txt`;if(!fs.existsSync(p))continue
 const o=fs.readFileSync(p,'utf8').trim().replace(/\s+/g,' ');const a=n(t.texto),b=n(o);R.push({...t,oido:o,err:+(dist(a,b)/a.length).toFixed(2),dif:dist(a,b)})}
fs.writeFileSync('oidas.json',JSON.stringify(R));R.sort((a,b)=>b.err-a.err)
const m=R.filter(r=>r.dif>=3&&r.err>.13);console.log(R.length,'oídas ·',R.filter(r=>!r.dif).length,'clavadas ·',m.length,'dudosas')
for(const r of m)console.log(r.err,r.id,'|',r.texto,'→',r.oido)

fs.writeFileSync('dudosas.json',JSON.stringify(m.map(r=>r.id)))
}
