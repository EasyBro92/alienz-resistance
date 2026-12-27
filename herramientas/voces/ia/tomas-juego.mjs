import fs from 'fs'
const m=await import('../z-resistance/herramientas/voces/chatterbox.mjs')
fs.writeFileSync('tomas-juego.json',JSON.stringify(m.lineasIA().map(l=>({id:l.id,s:l.semillas[0],quien:l.quien,momento:l.momento,texto:l.texto,wav:m.tomaDe(l)}))))
