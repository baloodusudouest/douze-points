// 1.28 : le film de l'hymne d'ouverture : la scène de l'hymne image par image, et la musique adaptée au nombre de pays.
// 1.39 (demande du propriétaire du 23/12/2026) : sorti de Tournage.svelte pour se faire aussi tout seul (FilmAuto.svelte)
// quand la photo apéro arrive, le plus vite possible :
//   - la photo apéro ne se voit que dans « tous ensemble » (8 s sur 100) : si le film du NAS est à jour à part elle
//     (`film.raccord`), seul ce passage est dessiné et encodé, entre deux images clés ; le reste est repris tel quel ;
//   - sinon, ou si le raccord ne tient pas (autre taille, autre codec, fichier illisible), le film entier ;
//   - rien ici ne dépend d'une minuterie : un onglet à l'arrière-plan tourne à pleine vitesse (pas de carte en ligne).
import { police } from './habillage.js'
import { Muxer, ArrayBufferTarget } from 'webm-muxer'
import { chargerHymne } from './chargerHymne.js'
import { creerSceneHymne } from './sceneHymne.js'
import { lireWebm, passage } from './webm.js'

export const reglageFilm = () => ({ largeur: 1920, hauteur: 1080, fps: 30, debit: 8_000_000, ...(globalThis.__DOUZE_POINTS_TOURNAGE ?? {}) })
const CODECS = [['vp09.00.10.08', 'V_VP9'], ['vp8', 'V_VP8']]
const OPUS = { codec: 'opus', sampleRate: 48000, numberOfChannels: 2, bitrate: 160000 }

export async function codecVideo(reglage, piste = null) {
  for (const [codec, p] of CODECS) {
    if (piste && p !== piste) continue
    const config = { codec, width: reglage.largeur, height: reglage.hauteur, bitrate: reglage.debit, framerate: reglage.fps }
    try { if ((await VideoEncoder.isConfigSupported(config)).supported) return { config, piste: p } } catch { /* suivant */ }
  }
  return null
}

// rendre la main sans minuterie (un onglet caché les ralentit à une par seconde, puis une par minute)
const canal = new MessageChannel()
const suite = []
canal.port1.onmessage = () => suite.shift()?.()
const ceder = () => new Promise((ok) => { suite.push(ok); canal.port2.postMessage(0) })
const peinture = () => (document.hidden ? ceder() : new Promise((ok) => {
  const id = setTimeout(ok, 250)
  requestAnimationFrame(() => { clearTimeout(id); ok() })
}))

/** Dessine et encode les images [a, b[ ; rend [{ donnees, cle }] et les métadonnées du décodeur, ou null si arrêté. */
export async function encoder({ scene, config, reglage, a, b, cles, continuer, surImage, menager }) {
  const { largeur: L, hauteur: H, fps } = reglage
  const images = []
  let meta = null, erreur = null
  const encodeur = new VideoEncoder({
    output: (c, m) => {
      const donnees = new Uint8Array(c.byteLength)
      c.copyTo(donnees)
      images.push({ donnees, cle: c.type === 'key' })
      if (!meta && m?.decoderConfig) meta = m
    },
    error: (e) => { erreur = e },
  })
  try {
    encodeur.configure(config)
    const toile = document.createElement('canvas')
    toile.width = L; toile.height = H
    const g = toile.getContext('2d')
    for (let i = a; i < b; i++) {
      if (!(await continuer())) return null
      if (erreur) throw erreur
      scene.dessiner(g, (i * 1000) / fps, L, H, 1)
      const vf = new VideoFrame(toile, { timestamp: Math.round((i * 1e6) / fps), duration: Math.round(1e6 / fps) })
      encodeur.encode(vf, { keyFrame: i === a || i % (fps * 2) === 0 || cles.has(i) })
      vf.close()
      surImage(i - a + 1, b - a, toile)
      await (menager ? peinture() : ceder())
      while (encodeur.encodeQueueSize > 3 && !erreur) {
        if ('ondequeue' in encodeur) await new Promise((ok) => encodeur.addEventListener('dequeue', ok, { once: true }))
        else await ceder()
      }
    }
    await encodeur.flush()
    if (erreur) throw erreur
    if (images.length !== b - a) throw new Error('Des images manquent dans la vidéo.')
    return { images, meta }
  } finally { try { if (encodeur.state !== 'closed') encodeur.close() } catch { /* rien */ } }
}

/** La musique, encodée : { prive, blocs }, ou null (navigateur sans Opus). */
async function encoderSon(brut, d, duree) {
  if (typeof AudioEncoder === 'undefined' || !(await AudioEncoder.isConfigSupported(OPUS)).supported) return null
  const Hors = window.OfflineAudioContext || window.webkitOfflineAudioContext
  const lu = await new Hors(2, 1, 48000).decodeAudioData(brut.slice(0))
  const son = [lu.getChannelData(0), lu.getChannelData(Math.min(1, lu.numberOfChannels - 1))]
  const blocs = []
  let prive = null, erreur = null
  const encodeur = new AudioEncoder({
    output: (c, m) => {
      const donnees = new Uint8Array(c.byteLength)
      c.copyTo(donnees); blocs.push(donnees)
      const x = m?.decoderConfig?.description
      if (!prive && x) prive = new Uint8Array(ArrayBuffer.isView(x) ? x.buffer.slice(x.byteOffset, x.byteOffset + x.byteLength) : x.slice(0))
    },
    error: (e) => { erreur = e },
  })
  try {
    encodeur.configure(OPUS)
    const n = Math.min(son[0].length, Math.ceil(duree * 48000)), pas = 960
    for (let p = 0; p < n && !erreur; p += pas) {
      const k = Math.min(pas, n - p)
      const planaire = new Float32Array(k * 2)
      planaire.set(son[0].subarray(p, p + k), 0)
      planaire.set(son[1].subarray(p, p + k), k)
      const a = new AudioData({ format: 'f32-planar', sampleRate: 48000, numberOfFrames: k, numberOfChannels: 2,
        timestamp: Math.round((p * 1e6) / 48000), data: planaire })
      encodeur.encode(a)
      a.close()
      while (encodeur.encodeQueueSize > 20 && !erreur) await ceder()
    }
    await encodeur.flush()
    if (erreur) throw erreur
    return { prive, blocs }
  } finally { try { if (encodeur.state !== 'closed') encodeur.close() } catch { /* rien */ } }
}

export function monter({ reglage, piste, images, meta, son }) {
  const muxer = new Muxer({
    target: new ArrayBufferTarget(), firstTimestampBehavior: 'offset',
    video: { codec: piste, width: reglage.largeur, height: reglage.hauteur, frameRate: reglage.fps },
    ...(son ? { audio: { codec: 'A_OPUS', numberOfChannels: 2, sampleRate: 48000 } } : {}),
  })
  images.forEach((x, i) => muxer.addVideoChunkRaw(x.donnees, x.cle ? 'key' : 'delta', Math.round((i * 1e6) / reglage.fps), i === 0 ? meta : undefined))
  son?.blocs.forEach((x, i) => muxer.addAudioChunkRaw(x, 'key', i * 20000,
    i === 0 && son.prive ? { decoderConfig: { codec: 'opus', sampleRate: 48000, numberOfChannels: 2, description: son.prive } } : undefined))
  muxer.finalize()
  return new Blob([muxer.target.buffer], { type: 'video/webm' })
}

/** Le film du NAS avec « tous ensemble » refait, ou tout ce qui montre les invités (1.59.1 : `raccord` = « invites », une photo prise à l'arrivée) ; null si le raccord ne tient pas (le film entier est alors tourné). */
async function raccorder(donnees, reglage, outils) {
  const r = await fetch(`/api/soirees/${donnees.soiree_id}/ouverture/film?v=${donnees.film.version}`, { credentials: 'same-origin' })
  if (!r.ok) return null
  const invites = donnees.film.raccord === 'invites'
  const [ancien, tout] = await Promise.all([r.arrayBuffer().then(lireWebm), chargerHymne(donnees, { leger: !invites })])
  const { d } = tout, { fps } = reglage
  const v = ancien.video
  const rien = () => { tout.spectacle?.detruire(); return null }
  if (v.largeur !== reglage.largeur || v.hauteur !== reglage.hauteur || v.images.length !== Math.ceil((d.fin / 1000) * fps)) return rien()
  if (ancien.son && ancien.son.codec !== 'A_OPUS') return rien()
  const codec = await codecVideo(reglage, v.codec)
  if (!codec) return rien()
  // les images où la photo se voit : de « tous ensemble » au noir
  const p = passage(v.images, Math.floor(((invites ? d.invites.cartes : d.invites.ensemble) * fps) / 1000), Math.ceil((d.noir * fps) / 1000))
  // les cartes postales sont tirées au hasard : on ne redessine jamais une image qui en montre, sauf si toutes le sont
  if (!p || !invites && (p[0] * 1000) / fps < d.invites.finCartes) return rien()
  exigerApero(donnees, tout)
  const scene = creerSceneHymne({ donnees, d, drapeaux: tout.drapeaux, images: tout.images, famille: tout.famille, spectacle: tout.spectacle })
  // l'image d'avant, dessinée sans être gardée : une mise en scène en volume passe de l'une à l'autre
  if (tout.spectacle && p[0]) { const t = Object.assign(document.createElement('canvas'), { width: reglage.largeur, height: reglage.hauteur }); scene.dessiner(t.getContext('2d'), ((p[0] - 1) * 1000) / fps, t.width, t.height, 1) }
  const neuf = await encoder({ ...outils, scene, config: codec.config, reglage, a: p[0], b: p[1], cles: new Set() }).finally(() => tout.spectacle?.detruire())
  if (!neuf) return undefined                                // arrêté
  const images = [...v.images.slice(0, p[0]), ...neuf.images, ...v.images.slice(p[1])]
  return { film: monter({ reglage, piste: codec.piste, images, meta: neuf.meta, son: ancien.son }), d, partiel: true }
}

function exigerApero(donnees, tout) {
  if (donnees.apero && !tout.images.apero) throw new Error('La photo apéro ne se charge pas.')
}

async function entier(donnees, reglage, outils) {
  const tout = await chargerHymne(donnees)
  if (!tout.brut) throw new Error("Le fichier de l'hymne ne se lit pas (Habillage › Le déroulé).")
  exigerApero(donnees, tout)
  const { d } = tout, { fps } = reglage
  const duree = d.fin / 1000
  const codec = await codecVideo(reglage)
  if (!codec) throw new Error('Ce navigateur ne sait pas encoder en VP9 ni en VP8.')
  const scene = creerSceneHymne({ donnees, d, drapeaux: tout.drapeaux, images: tout.images, famille: tout.famille, spectacle: tout.spectacle })
  // 1.39 : une image clé au début et à la fin de « tous ensemble » : le raccord y tombera juste
  const cles = new Set([Math.floor((d.invites.ensemble * fps) / 1000), Math.ceil((d.noir * fps) / 1000)])
  const neuf = await encoder({ ...outils, scene, config: codec.config, reglage, a: 0, b: Math.ceil(duree * fps), cles }).finally(() => tout.spectacle?.detruire())
  if (!neuf) return undefined
  outils.surEtat('encodage')
  const son = await encoderSon(tout.brut, d, duree)
  return { film: monter({ reglage, piste: codec.piste, images: neuf.images, meta: neuf.meta, son }), d, partiel: false }
}

export function envoyerFilm(soireeId, film, params, surEnvoi = () => {}, quoi = 'ouverture') {
  return new Promise((ok, ko) => {
    const xhr = new XMLHttpRequest()
    xhr.open('PUT', `/api/soirees/${soireeId}/${quoi}/film?${new URLSearchParams(params)}`)
    xhr.withCredentials = true
    xhr.setRequestHeader('Content-Type', 'video/webm')
    xhr.upload.onprogress = (e) => { if (e.lengthComputable) surEnvoi(Math.round((e.loaded / e.total) * 100)) }
    xhr.onload = () => {
      if (xhr.status >= 200 && xhr.status < 300) ok(JSON.parse(xhr.responseText))
      else { let d = ''; try { d = JSON.parse(xhr.responseText).detail } catch { /* rien */ } ko(new Error(d || `Le serveur a répondu ${xhr.status}.`)) }
    }
    xhr.onerror = () => ko(new Error("L'envoi a échoué."))
    xhr.send(film)
  })
}

/** Tourne le film de l'hymne et l'envoie au NAS. `continuer()` (peut attendre) : faux pour arrêter ; `surImage(faites,
 * total, toile)` ; `surEtat('tournage' | 'encodage' | 'envoi')` ; `menager` : une image par rafraîchissement (écran
 * télé). Rend { etat, partiel, taille, duree }, ou null si arrêté. */
export async function tournerHymne(donnees, { continuer = async () => true, surImage = () => {}, surEtat = () => {}, surEnvoi, menager = false } = {}) {
  await police(donnees.habillage?.donnees)             // 1.51 : la scène se dessine dans l'habillage de sa soirée (lib/sceneHymne.js)
  const reglage = reglageFilm()
  const outils = { continuer, surImage, surEtat, menager }
  surEtat('tournage')
  let r = null
  if (donnees.film?.raccord) {
    try { r = await raccorder(donnees, reglage, outils) } catch (e) { console.warn('Raccord impossible, film entier :', e); r = null }
  }
  if (r === null) r = await entier(donnees, reglage, outils)
  if (!r || !(await continuer())) return null
  surEtat('envoi')
  const duree = r.d.fin / 1000
  const etat = await envoyerFilm(donnees.soiree_id, r.film, { empreinte: donnees.empreinte, base_film: donnees.empreinte_base, socle: donnees.empreinte_socle ?? '',
    duree: duree.toFixed(3), reperes: JSON.stringify(r.d.reperes), incompletes: 0 }, surEnvoi)
  return { etat, partiel: r.partiel, taille: r.film.size, duree }
}
