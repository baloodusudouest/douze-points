<script>
  import { Button } from '$lib/components/ui/button/index.js'
  // 1.22 : le tournage du film de l'ouverture, dans le navigateur du PC, avant la soirée (choix du propriétaire du
  // 12/12/2026, dossier douze-points-1.22.0-film-dossier.md). Image par image, à 30 images par seconde en 1920 × 1080 :
  //   - les faisceaux (scène de la carte embarquée, lib/sceneFaisceaux.js) ;
  //   - puis la carte en ligne (MapLibre) : la caméra de chaque image est calculée (lib/ouverture.js : planFilm,
  //     cameraA, même vol que MapLibre), posée, et l'image n'est prise qu'une fois la carte calme (tuiles chargées,
  //     10 s au plus) ; les photos, les traits et le repère « chez nous » sont dessinés par-dessus (lib/dessinPhotos.js) ;
  //   - la plongée sur la maison et le fondu final.
  // La musique de la carte (son « carte » de l'hôte) est mélangée au film. Encodage WebCodecs (VP9, repli VP8 ; Opus),
  // conteneur WebM (webm-muxer), puis envoi au NAS avec l'empreinte des données, la durée et les repères des étapes.
  // Ultron : onglet caché → la carte ne se dessine plus : le tournage attend que l'onglet revienne au premier plan.
  // 1.24 : la vue de la France (même cadre que la fin des faisceaux, fondu enchaîné de FONDU_FRANCE, adresses allumées
  // une à une pendant VUE_FRANCE), comme l'animation en direct.
  // 1.27 (choix du propriétaire du 18/12/2026) : « La Terre la nuit », une minute pile, le 12 doré compris (plus de coupure du
  // son entre le film et le 12) : le globe (lib/sceneGlobe.js) jusqu'au zoom sur la France, puis la carte en ligne en
  // nuit (planNuit : zooms un par un selon Réglages, toutes les maisons, faisceaux, tour avec drapeaux et visages,
  // mélange en 12 doré, lib/douze12.js).
  import { onMount, onDestroy } from 'svelte'
  import maplibregl from 'maplibre-gl'
  import 'maplibre-gl/dist/maplibre-gl.css'
  import { Muxer, ArrayBufferTarget } from 'webm-muxer'
  import { api } from './api.js'
  import { cadre, arrivee, cameraA, invitesDu, doux, FONDU_FRANCE, cameraFrance, couronne, echelleDrapeau, deroule,
           paysDuPlusLoin, planNuit, cercleVisages, rvb } from './ouverture.js'
  import { urlDrapeau, chargerDrapeaux, dessinerDrapeau } from './drapeaux.js'
  import { styleCarte, creditSatellite, nuitDe } from './satellite.js'
  import { creerSceneGlobe } from './sceneGlobe.js'
  import { chargerPortraits, groupe, maison as dessinerMaison, trait, attribution } from './dessinPhotos.js'
  import { dessinerMelange, dessinerDouze } from './douze12.js'
  import { morceaux, assembler } from './hymne.js'
  import { chargerHymne } from './chargerHymne.js'
  import { creerSceneHymne } from './sceneHymne.js'

  // `onpret` : le film est arrivé au NAS (la page relit son état) ; `onfini` : la fenêtre se ferme
  let { soireeId, onpret = () => {}, onfini = () => {} } = $props()

  // réglages du film (les tests d'écran tournent en petit : window.__DOUZE_POINTS_TOURNAGE)
  const reglage = { largeur: 1920, hauteur: 1080, fps: 30, debit: 8_000_000, ...(globalThis.__DOUZE_POINTS_TOURNAGE ?? {}) }
  const L = reglage.largeur, H = reglage.hauteur, FPS = reglage.fps

  let etat = $state('preparation')     // preparation | tournage | encodage | envoi | fini | erreur | annule
  let message = $state('Préparation…')
  let image = $state(0), total = $state(0), envoi = $state(0), incompletes = $state(0)
  let cache = $state(false)
  let apercu = $state(), boiteCarte = $state()
  let annule = false, carte = null, encodeur = null, encodeurSon = null

  const attendre = (ms) => new Promise((ok) => setTimeout(ok, ms))
  async function auPremierPlan() {
    while (document.hidden && !annule) { cache = true; await attendre(300) }
    cache = false
  }

  /** La carte est calme (tuiles chargées) après la pose d'une caméra ; faux si le délai est passé. */
  function calme(ms) {
    return new Promise((ok) => {
      let fait = false
      const fin = (bon) => { if (!fait) { fait = true; clearTimeout(id); carte.off('idle', surIdle); ok(bon) } }
      const surIdle = () => fin(true)
      const id = setTimeout(() => fin(false), ms)
      carte.on('idle', surIdle)
      carte.triggerRepaint()
    })
  }

  function egales(a, b) {
    return a && b && a.zoom === b.zoom && a.pitch === b.pitch && a.bearing === b.bearing &&
      a.center[0] === b.center[0] && a.center[1] === b.center[1]
  }

  async function codecVideo() {
    for (const [codec, piste] of [['vp09.00.10.08', 'V_VP9'], ['vp8', 'V_VP8']]) {
      const config = { codec, width: L, height: H, bitrate: reglage.debit, framerate: FPS }
      try { if ((await VideoEncoder.isConfigSupported(config)).supported) return { config, piste } } catch { /* suivant */ }
    }
    return null
  }

  /** La musique de la carte, au format du film (48 kHz stéréo), en boucle sur la durée du film, fondu de sortie 1,5 s. */
  async function musique(duree) {
    const r = await fetch('/api/sons/carte', { credentials: 'same-origin' })
    if (!r.ok) return null
    const brut = await r.arrayBuffer()
    const n = Math.ceil(duree * 48000)
    const ctx = new OfflineAudioContext(2, n, 48000)
    const tampon = await ctx.decodeAudioData(brut)
    const canaux = [new Float32Array(n), new Float32Array(n)]
    for (let c = 0; c < 2; c++) {
      const src = tampon.getChannelData(Math.min(c, tampon.numberOfChannels - 1))
      // decodeAudioData d'un OfflineAudioContext rééchantillonne déjà à 48 kHz ; jouée en boucle comme en direct
      if (!src.length) continue
      for (let d = 0; d < n; d += src.length) canaux[c].set(src.subarray(0, Math.min(src.length, n - d)), d)
    }
    const fondu = Math.min(n, 1.5 * 48000)
    for (let i = 0; i < fondu; i++) {
      const k = 1 - i / fondu
      canaux[0][n - fondu + i] *= k
      canaux[1][n - fondu + i] *= k
    }
    return canaux
  }

  async function tourner() {
    if (typeof VideoEncoder === 'undefined' || typeof VideoFrame === 'undefined') {
      throw new Error("Ce navigateur ne sait pas fabriquer de vidéo (WebCodecs) : utilise Chrome ou Edge récent sur le PC.")
    }
    const donnees = await api.get(`/api/soirees/${soireeId}/ouverture`)
    if (donnees.ouverture_style === 'hymne' && donnees.hymne?.present) return tournerHymne(donnees)   // 1.28
    // 1.30 : l'hymne est la seule ouverture (sauf DOUZE_POINTS_TERRE_EN_CHOIX) : sans son fichier, pas de film
    if (donnees.terre_en_choix === false) throw new Error("Pas de film sans l'hymne : dépose le son « Hymne d'ouverture » dans Réglages › Dévoilement › Sons.")
    if (!donnees.tuiles) throw new Error('Aucun fond de carte (DOUZE_POINTS_TUILES vide) : le film ne peut pas être tourné.')
    const empreinte = donnees.empreinte
    const monde = (await import('./monde.json')).default
    const chez = arrivee(donnees, monde)
    const points = donnees.groupes.map((gr) => [gr.lieu.lon, gr.lieu.lat])
    const cadreFrance = cadre([chez, ...points], { largeurMin: 9, marge: 0.2 })
    const camFrance = cameraFrance(cadreFrance, L)
    const tous = (donnees.pays || []).filter((p) => urlDrapeau(p.code))
    const d = deroule({ nPays: paysDuPlusLoin(donnees, monde).length, nLieux: donnees.groupes.length,
                        zooms: !!donnees.zooms_maisons, enLigne: true, tour: tous.length > 0 })
    message = 'Photos des invités et drapeaux…'
    const images = await chargerPortraits(donnees.invites)
    const imagesDrapeaux = await chargerDrapeaux((donnees.pays || []).map((p) => p.code))
    const scene = creerSceneGlobe({ donnees, monde, d, camFrance, chez, drapeaux: imagesDrapeaux })
    // le tour : la couronne des drapeaux, et le cercle intérieur des visages
    couronneFilm = couronne(chez, tous.length, L).map((pos, i) => ({ pos, img: imagesDrapeaux.get(tous[i].code), couleurs: (tous[i].couleurs ?? []).map(rvb) }))
    const sans = donnees.sans_lieu.map((id) => donnees.invites.find((g) => g.id === id)).filter(Boolean)
    const invitesTour = [...donnees.groupes.flatMap((gr) => invitesDu(gr, donnees)), ...sans]
    visagesFilm = cercleVisages(chez, invitesTour.length, L).map((pos, i) => ({ pos, invite: invitesTour[i],
      couleurs: [invitesTour[i]?.jury ? '#e8c26a' : '#c9ccd2', '#e5559f'] }))

    message = 'Ouverture de la carte…'
    carte = new maplibregl.Map({
      container: boiteCarte, style: (await styleCarte(donnees)) || donnees.tuiles, ...camFrance, interactive: false, attributionControl: false,
      fadeDuration: 0, pixelRatio: 1, maxTileCacheSize: 6000, refreshExpiredTiles: false,
      canvasContextAttributes: { preserveDrawingBuffer: true, antialias: true },
    })
    await new Promise((ok, ko) => {
      const id = setTimeout(() => ko(new Error('La carte ne se charge pas (Internet ? fonds de carte ?).')), 20000)
      carte.once('load', () => { clearTimeout(id); ok() })
    })
    const tousLieux = [chez, ...points]
    const bornes = tousLieux.reduce((b, p) => b.extend(p), new maplibregl.LngLatBounds(tousLieux[0], tousLieux[0]))
    const cc = carte.cameraForBounds(bornes, { padding: { top: H * 0.14, bottom: H * 0.14, left: L * 0.115, right: L * 0.115 } }) ?? { center: chez, zoom: 5.5 }
    const camMaisons = { center: [cc.center.lng ?? cc.center[0], cc.center.lat ?? cc.center[1]], zoom: Math.min(13, cc.zoom), pitch: 0, bearing: 0 }
    const plan = planNuit(d, donnees.groupes, chez, camFrance, camMaisons, { zooms: !!donnees.zooms_maisons })
    const duree = plan.duree / 1000
    total = Math.ceil(duree * FPS)

    // encodeurs et conteneur
    const video = await codecVideo()
    if (!video) throw new Error("Ce navigateur ne sait pas encoder en VP9 ni en VP8.")
    let son = null
    if (donnees.son_carte) {
      message = 'Musique de la carte…'
      try { son = await musique(duree) } catch { son = null }
    }
    const avecSon = !!(son && typeof AudioEncoder !== 'undefined' &&
      (await AudioEncoder.isConfigSupported({ codec: 'opus', sampleRate: 48000, numberOfChannels: 2, bitrate: 160000 })).supported)
    const muxer = new Muxer({
      target: new ArrayBufferTarget(), firstTimestampBehavior: 'offset',
      video: { codec: video.piste, width: L, height: H, frameRate: FPS },
      ...(avecSon ? { audio: { codec: 'A_OPUS', numberOfChannels: 2, sampleRate: 48000 } } : {}),
    })
    let erreurEncodage = null
    encodeur = new VideoEncoder({ output: (c, m) => muxer.addVideoChunk(c, m), error: (e) => { erreurEncodage = e } })
    encodeur.configure(video.config)

    // la dernière image du globe, gardée pour le fondu vers la carte en ligne
    const sortie = document.createElement('canvas')
    sortie.width = L; sortie.height = H
    const g = sortie.getContext('2d')
    const finGlobe = document.createElement('canvas')
    finGlobe.width = L; finGlobe.height = H
    scene.dessiner(finGlobe.getContext('2d'), scene.duree, L, H, 1)
    const nuit = nuitDe(donnees.fond_carte)
    const vue = apercu.getContext('2d')

    etat = 'tournage'
    message = 'Tournage…'
    let derniere = null
    for (let i = 0; i < total; i++) {
      if (annule) return
      await auPremierPlan()
      if (erreurEncodage) throw erreurEncodage
      const t = (i * 1000) / FPS
      g.setTransform(1, 0, 0, 1, 0, 0)
      g.globalAlpha = 1
      g.filter = 'none'
      if (t < scene.duree) {
        scene.dessiner(g, t, L, H, 1)
      } else {
        const cam = cameraA(plan, t, { largeur: L, hauteur: H })
        if (!egales(cam, derniere)) {
          carte.jumpTo(cam)
          if (!(await calme(10000))) incompletes++
          derniere = cam
        }
        composer(g, carte, plan, d, t, donnees, images, sans, chez, nuit)
        if (t < plan.debutCarte + FONDU_FRANCE) {
          g.save()
          g.globalAlpha = 1 - doux((t - plan.debutCarte) / FONDU_FRANCE)
          g.drawImage(finGlobe, 0, 0)
          g.restore()
        }
        if (t < d.melange.debut) {
          if (donnees.fond_carte === 'satellite') creditSatellite(g, L, H)
          else attribution(g, L, H)
        }
      }
      const vf = new VideoFrame(sortie, { timestamp: Math.round((i * 1e6) / FPS), duration: Math.round(1e6 / FPS) })
      encodeur.encode(vf, { keyFrame: i % (FPS * 2) === 0 })
      vf.close()
      while (encodeur.encodeQueueSize > 3) await attendre(4)
      if (i % 2 === 0) vue.drawImage(sortie, 0, 0, apercu.width, apercu.height)
      image = i + 1
    }
    etat = 'encodage'
    message = 'Fin de l’encodage…'
    await encodeur.flush()
    if (erreurEncodage) throw erreurEncodage
    if (avecSon) {
      encodeurSon = new AudioEncoder({ output: (c, m) => muxer.addAudioChunk(c, m), error: (e) => { erreurEncodage = e } })
      encodeurSon.configure({ codec: 'opus', sampleRate: 48000, numberOfChannels: 2, bitrate: 160000 })
      const n = son[0].length, pas = 960
      for (let d = 0; d < n; d += pas) {
        const k = Math.min(pas, n - d)
        const planaire = new Float32Array(k * 2)
        planaire.set(son[0].subarray(d, d + k), 0)
        planaire.set(son[1].subarray(d, d + k), k)
        const a = new AudioData({ format: 'f32-planar', sampleRate: 48000, numberOfFrames: k, numberOfChannels: 2,
          timestamp: Math.round((d * 1e6) / 48000), data: planaire })
        encodeurSon.encode(a)
        a.close()
        if (encodeurSon.encodeQueueSize > 20) await attendre(2)
      }
      await encodeurSon.flush()
      if (erreurEncodage) throw erreurEncodage
    }
    muxer.finalize()
    const film = new Blob([muxer.target.buffer], { type: 'video/webm' })

    etat = 'envoi'
    message = 'Envoi au NAS…'
    const r = await envoyer(film, { empreinte, duree: duree.toFixed(3), reperes: JSON.stringify(plan.reperes), incompletes })
    etat = 'fini'
    message = `Film prêt : ${Math.round(duree)} s, ${Math.max(1, Math.round(film.size / 1048576))} Mo` +
      (incompletes ? ` (${incompletes} image(s) prise(s) avant la fin du chargement des cartes)` : '') + '.'
    return r
  }

  // 1.28 : le film de l'hymne d'ouverture : la scène de l'hymne image par image, et la musique adaptée au nombre de pays
  async function tournerHymne(donnees) {
    message = 'Drapeaux, photos et hymne…'
    const tout = await chargerHymne(donnees)
    if (!tout.brut) throw new Error("Le fichier de l'hymne ne se lit pas (Réglages › Sons).")
    const d = tout.d
    const scene = creerSceneHymne({ donnees, d, drapeaux: tout.drapeaux, images: tout.images, famille: tout.famille })
    const duree = d.fin / 1000
    total = Math.ceil(duree * FPS)
    const video = await codecVideo()
    if (!video) throw new Error('Ce navigateur ne sait pas encoder en VP9 ni en VP8.')
    // la musique : décodée à 48 kHz, adaptée au nombre de pays, en stéréo
    const Hors = window.OfflineAudioContext || window.webkitOfflineAudioContext
    const brut = await new Hors(2, 1, 48000).decodeAudioData(tout.brut.slice(0))
    const canaux = [brut.getChannelData(0), brut.getChannelData(Math.min(1, brut.numberOfChannels - 1))]
    const son = assembler(canaux, 48000, morceaux(d.delta)).canaux
    const avecSon = typeof AudioEncoder !== 'undefined' &&
      (await AudioEncoder.isConfigSupported({ codec: 'opus', sampleRate: 48000, numberOfChannels: 2, bitrate: 160000 })).supported
    const muxer = new Muxer({
      target: new ArrayBufferTarget(), firstTimestampBehavior: 'offset',
      video: { codec: video.piste, width: L, height: H, frameRate: FPS },
      ...(avecSon ? { audio: { codec: 'A_OPUS', numberOfChannels: 2, sampleRate: 48000 } } : {}),
    })
    let erreurEncodage = null
    encodeur = new VideoEncoder({ output: (c, m) => muxer.addVideoChunk(c, m), error: (e) => { erreurEncodage = e } })
    encodeur.configure(video.config)
    const sortie = document.createElement('canvas')
    sortie.width = L; sortie.height = H
    const g = sortie.getContext('2d')
    const vue = apercu.getContext('2d')
    etat = 'tournage'
    message = 'Tournage…'
    for (let i = 0; i < total; i++) {
      if (annule) return
      await auPremierPlan()
      if (erreurEncodage) throw erreurEncodage
      scene.dessiner(g, (i * 1000) / FPS, L, H, 1)
      const vf = new VideoFrame(sortie, { timestamp: Math.round((i * 1e6) / FPS), duration: Math.round(1e6 / FPS) })
      encodeur.encode(vf, { keyFrame: i % (FPS * 2) === 0 })
      vf.close()
      while (encodeur.encodeQueueSize > 3) await attendre(4)
      if (i % 2 === 0) vue.drawImage(sortie, 0, 0, apercu.width, apercu.height)
      image = i + 1
    }
    etat = 'encodage'
    message = 'Fin de l’encodage…'
    await encodeur.flush()
    if (erreurEncodage) throw erreurEncodage
    if (avecSon) {
      encodeurSon = new AudioEncoder({ output: (c, m) => muxer.addAudioChunk(c, m), error: (e) => { erreurEncodage = e } })
      encodeurSon.configure({ codec: 'opus', sampleRate: 48000, numberOfChannels: 2, bitrate: 160000 })
      const n = Math.min(son[0].length, Math.ceil(duree * 48000)), pas = 960
      for (let p = 0; p < n; p += pas) {
        const k = Math.min(pas, n - p)
        const planaire = new Float32Array(k * 2)
        planaire.set(son[0].subarray(p, p + k), 0)
        planaire.set(son[1].subarray(p, p + k), k)
        const a = new AudioData({ format: 'f32-planar', sampleRate: 48000, numberOfFrames: k, numberOfChannels: 2,
          timestamp: Math.round((p * 1e6) / 48000), data: planaire })
        encodeurSon.encode(a)
        a.close()
        if (encodeurSon.encodeQueueSize > 20) await attendre(2)
      }
      await encodeurSon.flush()
      if (erreurEncodage) throw erreurEncodage
    }
    muxer.finalize()
    const film = new Blob([muxer.target.buffer], { type: 'video/webm' })
    etat = 'envoi'
    message = 'Envoi au NAS…'
    const r = await envoyer(film, { empreinte: donnees.empreinte, duree: duree.toFixed(3), reperes: JSON.stringify(d.reperes), incompletes: 0 })
    etat = 'fini'
    message = `Film prêt : ${Math.round(duree)} s, ${Math.max(1, Math.round(film.size / 1048576))} Mo (hymne).`
    return r
  }

  /** Une image de la partie « carte en ligne » (en nuit) : les visages, les faisceaux, chez nous, le tour, le 12. */
  let couronneFilm = [], visagesFilm = []
  const lin = (t, a, b) => Math.max(0, Math.min(1, (t - a) / (b - a)))

  function composer(g, carte, plan, d, t, donnees, images, sans, chez, nuit) {
    const k = L / 1920                    // tailles prévues pour 1920 × 1080 (les tests tournent en petit)
    g.fillStyle = '#01020a'
    g.fillRect(0, 0, L, H)
    g.save()
    g.filter = nuit.filtre
    g.drawImage(carte.getCanvas(), 0, 0, L, H)
    g.filter = 'none'
    g.globalCompositeOperation = 'multiply'
    g.fillStyle = nuit.voile
    g.fillRect(0, 0, L, H)
    g.restore()
    const p = (lnglat) => { const q = carte.project(lnglat); return [q.x, q.y] }
    const m = p(chez)
    const tourDebut = plan.tour ? plan.tour.debut : d.melange.debut
    const groupesAlpha = 1 - lin(t, tourDebut, tourDebut + 500)
    // les faisceaux : de chaque maison vers chez nous, tracés pendant NUIT.traits, jusqu'au tour
    if (t >= plan.traits.debut && t < tourDebut) {
      const u = lin(t, plan.traits.debut, plan.traits.fin)
      for (const gr of donnees.groupes) {
        const a = p([gr.lieu.lon, gr.lieu.lat])
        trait(g, a, [a[0] + (m[0] - a[0]) * u, a[1] + (m[1] - a[1]) * u])
      }
    }
    const derriere = [], devant = []
    // le tour : drapeaux et visages derrière ou devant la maison, selon leur hauteur à l'écran
    if (plan.tour && t >= plan.tour.debut && t < d.melange.debut + 500) {
      const alpha = lin(t, plan.tour.debut, plan.tour.debut + 600) * (1 - lin(t, d.melange.debut, d.melange.debut + 500))
      for (const o of [...couronneFilm, ...visagesFilm]) {
        o.q = p(o.pos)
        ;(o.q[1] >= m[1] ? devant : derriere).push({ o, alpha })
      }
      derriere.sort((a, b) => a.o.q[1] - b.o.q[1]); devant.sort((a, b) => a.o.q[1] - b.o.q[1])
    }
    const objet = ({ o, alpha }) => {
      if (o.img) dessinerDrapeau(g, o.img, o.q[0], o.q[1], { echelle: echelleDrapeau(o.q[1], H), alpha, k, age: t })
      else if (o.invite) { const e = echelleDrapeau(o.q[1], H); groupe(g, [o.invite], images, o.q[0], o.q[1] - 38 * e * k, 64 * e * k, { noms: false, alpha }) }
    }
    derriere.forEach(objet)
    // chez nous (dès la vue de toutes les maisons) et les invités sans lieu
    if (t >= d.maisons.debut + 1500 && t < d.melange.debut + 600) {
      const a = 1 - lin(t, d.melange.debut, d.melange.debut + 600)
      dessinerMaison(g, m[0], m[1], 72 * k, { age: t - d.maisons.debut - 1500, lueur: t >= plan.arrivee ? lin(t, plan.arrivee, plan.arrivee + 1200) : 0, alpha: a })
      if (sans.length) groupe(g, sans, images, m[0], m[1] + 70 * k, 64 * k, { age: t - d.maisons.debut - 1500, alpha: a * groupesAlpha })
    }
    // les photos de chaque lieu : apparues à leur zoom (ou à la vue des maisons), puis en vol vers chez nous
    if (groupesAlpha > 0) donnees.groupes.forEach((gr, i) => {
      if (t < plan.apparitions[i]) return
      const lieu = [gr.lieu.lon, gr.lieu.lat]
      let pos = p(lieu)
      if (t >= plan.volPhotos.debut) {
        const u = doux(lin(t, plan.volPhotos.debut, plan.volPhotos.fin))
        pos = p([lieu[0] + (chez[0] - lieu[0]) * u, lieu[1] + (chez[1] - lieu[1]) * u])
      }
      const reduit = lin(t, d.maisons.debut, d.maisons.debut + 1400)
      groupe(g, invitesDu(gr, donnees), images, pos[0], pos[1], (120 - 36 * reduit) * k,
             { age: t - plan.apparitions[i], noms: t < plan.traits.debut, alpha: groupesAlpha })
    })
    devant.forEach(objet)
    // tout se mêle et forme le 12 doré
    if (t >= d.melange.debut) {
      const u = t - d.melange.debut
      g.save(); g.fillStyle = `rgba(2, 3, 10, ${0.75 * Math.min(1, u / 600)})`; g.fillRect(0, 0, L, H); g.restore()
      const sources = [...couronneFilm, ...visagesFilm].filter((o) => o.q)
      const departs = []
      for (const o of sources) for (let j = 0; j < 14; j++) {
        departs.push({ x: o.q[0] + ((j % 4) * 5 - 8) * k, y: o.q[1] + (-40 - Math.floor(j / 4) * 5) * k, couleur: o.couleurs[j % o.couleurs.length] })
      }
      if (!departs.length) departs.push({ x: m[0], y: m[1], couleur: '#e5559f' })
      const taille = 230 * k * 1.6
      dessinerMelange(g, departs, Math.min(1, u / 2400), L / 2, H * 0.47, taille)
      dessinerDouze(g, L / 2, H * 0.47, taille, lin(u, 2000, 2800))
    }
  }

  function envoyer(film, params) {
    return new Promise((ok, ko) => {
      const xhr = new XMLHttpRequest()
      xhr.open('PUT', `/api/soirees/${soireeId}/ouverture/film?${new URLSearchParams(params)}`)
      xhr.withCredentials = true
      xhr.setRequestHeader('Content-Type', 'video/webm')
      xhr.upload.onprogress = (e) => { if (e.lengthComputable) envoi = Math.round((e.loaded / e.total) * 100) }
      xhr.onload = () => {
        if (xhr.status >= 200 && xhr.status < 300) ok(JSON.parse(xhr.responseText))
        else { let d = ''; try { d = JSON.parse(xhr.responseText).detail } catch { /* rien */ } ko(new Error(d || `Le serveur a répondu ${xhr.status}.`)) }
      }
      xhr.onerror = () => ko(new Error("L'envoi a échoué."))
      xhr.send(film)
    })
  }

  function nettoyer() {
    try { if (encodeur && encodeur.state !== 'closed') encodeur.close() } catch { /* rien */ }
    try { if (encodeurSon && encodeurSon.state !== 'closed') encodeurSon.close() } catch { /* rien */ }
    try { carte?.remove() } catch { /* rien */ }
    carte = null
  }

  function annuler() {
    annule = true
    etat = 'annule'
    nettoyer()
    onfini(null)
  }

  onMount(async () => {
    try {
      const r = await tourner()
      if (!annule) { nettoyer(); onpret(r) }
    } catch (e) {
      if (annule) return
      etat = 'erreur'
      message = e?.message || String(e)
      nettoyer()
    }
  })
  onDestroy(() => { annule = true; nettoyer() })

  const pourcent = $derived(total ? Math.round((image / total) * 100) : 0)
</script>

<div class="tournage" role="dialog" aria-modal="true" aria-label="Tournage du film de l'ouverture" data-tournage={etat}>
  <!-- la carte en ligne, à la taille du film, sous le voile (MapLibre la dessine même cachée) -->
  <div class="coulisse" bind:this={boiteCarte} style="width: {L}px; height: {H}px"></div>
  <div class="panneau">
    <h2 class="text-intertitre font-semibold">Film de l'ouverture</h2>
    <canvas bind:this={apercu} width="640" height="360" class="apercu" aria-label="Aperçu du tournage"></canvas>
    <div class="barre" aria-hidden="true"><div style="width: {etat === 'envoi' ? envoi : pourcent}%"></div></div>
    <p class="text-secondaire" role="status" data-tournage-message>
      {#if etat === 'tournage'}Image {image} sur {total} ({pourcent} %) — chaque image attend ses cartes.{:else if etat === 'envoi'}Envoi au NAS… {envoi} %{:else}{message}{/if}
    </p>
    {#if cache}<p class="text-secondaire text-primary" role="alert">Garde cet onglet au premier plan : le tournage est en pause.</p>{/if}
    <p class="text-petit text-muted-foreground">Le PC peut mettre quelques minutes. Ne ferme pas cet onglet.</p>
    <div class="mt-3 flex gap-2">
      {#if etat === 'erreur' || etat === 'fini'}
        <Button variant="outline" class="nu-tournage-bouton" onclick={() => onfini(null)}>Fermer</Button>
      {:else}
        <Button variant="outline" class="nu-tournage-bouton" onclick={annuler} data-annuler-tournage>Annuler</Button>
      {/if}
    </div>
  </div>
</div>

<style>
  .tournage { position: fixed; inset: 0; z-index: 70; display: grid; place-items: center; background: rgb(11 10 9 / 0.96); overflow: hidden; }
  .coulisse { position: fixed; left: 0; top: 0; opacity: 0; pointer-events: none; z-index: -1; }
  .panneau { position: relative; z-index: 1; width: min(42rem, 92vw); display: flex; flex-direction: column; gap: 0.6rem;
    border-radius: 1rem; border: 1px solid rgb(255 255 255 / 0.12); background: #161412; padding: 1.25rem; }
  .apercu { width: 100%; height: auto; aspect-ratio: 16 / 9; border-radius: 0.6rem; background: #000; }
  .barre { height: 6px; border-radius: 999px; background: rgb(255 255 255 / 0.1); overflow: hidden; }
  .barre div { height: 100%; background: var(--app, #e5559f); transition: width 200ms; }
  :global(.nu-tournage-bouton) { border-radius: 0.6rem; border: 1px solid rgb(255 255 255 / 0.2); padding: 0.45rem 1rem; font-size: 0.9rem; }
</style>
