// 1.82 : déposer un son ou une vidéo, avec la part envoyée (sorti de « Habillage des émissions », 1.75 ; sert au déroulé et aux décors).
import * as sons from '../sons.js'
export const SONS = '.mp3,.m4a,.ogg,.wav,audio/mpeg,audio/mp4,audio/x-m4a,audio/ogg,audio/wav,audio/x-wav', FILMS = '.mp4,.m4v,.webm,video/mp4,video/webm'
const SON_MAX = 5, VIDEO_MAX = 400          // Mo

const estFilm = (f) => /\.(mp4|m4v|webm)$/i.test(f.name) || (f.type.startsWith('video/') && !/\.(m4a|ogg)$/i.test(f.name))

/** `places` : { video?, son? }, où va chaque sorte. Rend { sorte, nom } ; lève une erreur en clair si rien n'est déposé. */
export async function deposer(places, fichier, onpart = () => {}) {
  const film = estFilm(fichier), sorte = film ? 'video' : 'son', nom = places[sorte], max = film ? VIDEO_MAX : SON_MAX
  if (!nom) throw new Error(film ? 'Il faut un son ici : mp3, m4a, ogg ou wav.' : 'Il faut une vidéo ici : mp4 ou webm.')
  if (fichier.size > max * 1048576) throw new Error(`Fichier trop lourd : ${max} Mo au plus pour ${film ? 'une vidéo' : 'un son'}.`)
  if (!film) try { await sons.decoder(await fichier.arrayBuffer()) } catch { throw new Error(`« ${fichier.name} » ne se lit pas dans ce navigateur : rien n'est envoyé.`) }
  await envoi(`/api/${film ? 'videos' : 'sons'}/${nom}`, fichier, onpart)
  return { sorte, nom }
}
function envoi(adresse, fichier, onpart = () => {}) {
  const titre = fichier.name.replace(/\.[a-z0-9]{2,4}$/i, '').replaceAll('_', ' ')
  return new Promise((ok, non) => {
    const x = new XMLHttpRequest()
    x.open('PUT', `${adresse}?${new URLSearchParams({ titre })}`)
    x.withCredentials = true
    x.setRequestHeader('Content-Type', fichier.type || 'application/octet-stream')
    x.upload.onprogress = (p) => { if (p.lengthComputable) onpart(Math.round((p.loaded / p.total) * 100)) }
    x.onload = () => {
      if (x.status >= 200 && x.status < 300) return ok()
      let d = ''; try { d = JSON.parse(x.responseText).detail } catch { /* pas du JSON */ }
      non(new Error(typeof d === 'string' && d ? d : `Le serveur a répondu ${x.status}.`))
    }
    x.onerror = () => non(new Error("L'envoi a échoué : rien n'est remplacé."))
    x.send(fichier)
  })
}
/** 1.84 : l'étiquette d'un film à assembler (une boîte « uuid » à la fin du mp4, voir app/assemblage.py), ou null : une vidéo ordinaire. */
export async function etiquette(fichier) {
  const SIGNE = '12points-films-1'
  for (let place = 0; place + 8 <= fichier.size;) {
    const t = new DataView(await fichier.slice(place, place + 32).arrayBuffer()), sorte = String.fromCharCode(...[4, 5, 6, 7].map((i) => t.getUint8(i)))
    let taille = t.getUint32(0), tete = 8
    if (taille === 1) { taille = Number(t.getBigUint64(8)); tete = 16 } else if (!taille) taille = fichier.size - place
    if (taille < tete || place + taille > fichier.size) return null
    if (sorte === 'uuid' && taille > tete + 16 && (await fichier.slice(place + tete, place + tete + 16).text()) === SIGNE) return fichier.slice(place + tete + 16, place + taille)
    place += taille
  }
  return null
}
/** Où ira ce film, et s'il en remplace un : { nom, sorte, dit, deja }. */
export async function annoncer(fichier) {
  const e = await etiquette(fichier).catch(() => null)
  if (!e) throw new Error("Ce fichier ne dit pas où il va : dépose-le dans la case de son émission.")
  const r = await fetch('/api/films/annonce', { method: 'POST', body: e, credentials: 'same-origin' }), d = await r.json().catch(() => ({}))
  if (!r.ok) throw new Error(typeof d.detail === 'string' ? d.detail : `Le serveur a répondu ${r.status}.`)
  return d
}
/** L'envoi d'un film : le serveur le range d'après son étiquette. */
export const ranger = (fichier, onpart) => envoi('/api/films', fichier, onpart)
export const duree = (s) => { const n = Math.round(s); return n < 1 ? '' : n < 60 ? `${n} s` : `${Math.floor(n / 60)} min ${String(n % 60).padStart(2, '0')}` }
export const decrit = (f) => [f.titre, duree(f.duree)].filter(Boolean).join(' · ')
