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
  const titre = fichier.name.replace(/\.[a-z0-9]{2,4}$/i, '').replaceAll('_', ' ')
  await new Promise((ok, non) => {
    const x = new XMLHttpRequest()
    x.open('PUT', `/api/${film ? 'videos' : 'sons'}/${nom}?${new URLSearchParams({ titre })}`)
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
  return { sorte, nom }
}
export const duree = (s) => { const n = Math.round(s); return n < 1 ? '' : n < 60 ? `${n} s` : `${Math.floor(n / 60)} min ${String(n % 60).padStart(2, '0')}` }
export const decrit = (f) => [f.titre, duree(f.duree)].filter(Boolean).join(' · ')
