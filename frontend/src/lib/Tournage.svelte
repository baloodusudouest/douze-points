<script>
  // 1.22 : le tournage du film de l'ouverture, dans le navigateur du PC, avant la soirée (choix de Julien du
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
  import { onMount, onDestroy } from 'svelte'
  import maplibregl from 'maplibre-gl'
  import 'maplibre-gl/dist/maplibre-gl.css'
  import { Muxer, ArrayBufferTarget } from 'webm-muxer'
  import { api } from './api.js'
  import { cadre, arrivee, planFilm, cameraA, invitesDu, doux, FONDU_FRANCE, cameraFrance, eclatPoint, couronne, echelleDrapeau,
           eclatDrapeaux, minutage, cadrePays } from './ouverture.js'
  import { urlDrapeau, chargerDrapeaux, dessinerDrapeau } from './drapeaux.js'
  import { styleCarte, fondsFaisceaux, creditSatellite } from './satellite.js'
  import { pointAdresse } from './dessinCarte.js'
  import { creerSceneFaisceaux } from './sceneFaisceaux.js'
  import { chargerPortraits, groupe, maison as dessinerMaison, trait, attribution } from './dessinPhotos.js'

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
    if (!donnees.tuiles) throw new Error('Aucun fond de carte (DOUZE_POINTS_TUILES vide) : le film ne peut pas être tourné.')
    const empreinte = donnees.empreinte
    const monde = (await import('./monde.json')).default
    const chez = arrivee(donnees, monde)
    const points = donnees.groupes.map((gr) => [gr.lieu.lon, gr.lieu.lat])
    const cadreFrance = cadre([chez, ...points], { largeurMin: 9, marge: 0.2 })
    // 1.26 : images satellite (réglage) pour la carte des faisceaux ; injoignables : la carte dessinée
    if (donnees.fond_carte === 'satellite') message = 'Images satellite…'
    const fonds = await fondsFaisceaux(donnees, cadrePays(donnees, monde), cadreFrance, L, H).catch(() => null)
    const scene = creerSceneFaisceaux({ donnees, monde, cadreFrance, fonds })
    message = 'Photos des invités…'
    const images = await chargerPortraits(donnees.invites)
    // 1.25 : les drapeaux de la couronne du tour à 360°
    const paysTour = (donnees.pays || []).filter((p) => urlDrapeau(p.code))
    const imagesDrapeaux = await chargerDrapeaux(paysTour.map((p) => p.code))
    couronneFilm = couronne(chez, paysTour.length, L).map((pos, i) => ({ pos, img: imagesDrapeaux.get(paysTour[i].code) }))
    const sans = donnees.sans_lieu.map((id) => donnees.invites.find((g) => g.id === id)).filter(Boolean)

    message = 'Ouverture de la carte…'
    carte = new maplibregl.Map({
      container: boiteCarte, style: (await styleCarte(donnees)) || donnees.tuiles, ...cameraFrance(cadreFrance, L), interactive: false, attributionControl: false,
      fadeDuration: 0, pixelRatio: 1, maxTileCacheSize: 6000, refreshExpiredTiles: false,
      canvasContextAttributes: { preserveDrawingBuffer: true, antialias: true },
    })
    await new Promise((ok, ko) => {
      const id = setTimeout(() => ko(new Error('La carte ne se charge pas (Internet ? fonds de carte ?).')), 20000)
      carte.once('load', () => { clearTimeout(id); ok() })
    })
    const tous = [chez, ...points]
    const bornes = tous.reduce((b, p) => b.extend(p), new maplibregl.LngLatBounds(tous[0], tous[0]))
    const cc = carte.cameraForBounds(bornes, { padding: { top: H * 0.13, bottom: H * 0.13, left: L * 0.1, right: L * 0.1 } }) ?? { center: chez, zoom: 5.5 }
    const camConv = { center: [cc.center.lng ?? cc.center[0], cc.center.lat ?? cc.center[1]], zoom: Math.min(13, cc.zoom), pitch: 0, bearing: 0 }
    // 1.26 : une minute pile (le film + l'entrée du 12)
    const minute = minutage({ nLieux: donnees.groupes.length, faisceauxMs: scene.duree, tour: paysTour.length > 0 })
    const plan = planFilm(donnees.groupes, chez, scene.duree, camConv, cameraFrance(cadreFrance, L), paysTour.length, minute)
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

    // le dernier état des faisceaux, gardé pour le fondu vers la carte en ligne
    const sortie = document.createElement('canvas')
    sortie.width = L; sortie.height = H
    const g = sortie.getContext('2d')
    const finFaisceaux = document.createElement('canvas')
    finFaisceaux.width = L; finFaisceaux.height = H
    scene.dessiner(finFaisceaux.getContext('2d'), scene.duree, L, H, 1)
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
        composer(g, carte, plan, t, donnees, images, sans, chez)
        if (t < plan.debutCarte + FONDU_FRANCE) {
          g.save()
          g.globalAlpha = 1 - doux((t - plan.debutCarte) / FONDU_FRANCE)
          g.drawImage(finFaisceaux, 0, 0)
          g.restore()
        }
        if (donnees.fond_carte === 'satellite') creditSatellite(g, L, H)
        else attribution(g, L, H)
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

  /** Une image de la partie « carte en ligne » : la carte, les traits, les photos, chez nous ; puis le fondu final. */
  let couronneFilm = []

  // 1.25 : la couronne de drapeaux, derrière (`devant` faux) ou devant la maison selon leur hauteur à l'écran
  function drapeauxDuTour(g, plan, t, p, m, devant, k) {
    if (!plan.tour || t < plan.tour.approche.debut) return
    const alpha = eclatDrapeaux(t, plan.tour.approche.debut, plan.tour.fin)
    if (alpha <= 0) return
    const liste = couronneFilm.map((d) => ({ ...d, q: p(d.pos) })).filter((d) => (d.q[1] >= m[1]) === devant)
    liste.sort((a, b) => a.q[1] - b.q[1])
    for (const d of liste) dessinerDrapeau(g, d.img, d.q[0], d.q[1], { echelle: echelleDrapeau(d.q[1], H), alpha, k, age: t })
  }

  function composer(g, carte, plan, t, donnees, images, sans, chez) {
    const k = L / 1920                    // tailles prévues pour 1920 × 1080 (les tests tournent en petit)
    const fondu = Math.min(1, Math.max(0, (t - plan.fondu.debut) / (plan.fondu.fin - plan.fondu.debut)))
    g.fillStyle = '#0b0a09'
    g.fillRect(0, 0, L, H)
    g.save()
    if (fondu > 0) {
      const e = 1 + 0.35 * fondu
      g.translate(L / 2, H / 2); g.scale(e, e); g.translate(-L / 2, -H / 2)
      g.filter = `brightness(${1 + 1.2 * fondu}) blur(${6 * fondu}px)`
      g.globalAlpha = 1 - fondu
    }
    g.drawImage(carte.getCanvas(), 0, 0, L, H)
    g.filter = 'none'
    const p = (lnglat) => { const q = carte.project(lnglat); return [q.x, q.y] }
    const m = p(chez)
    const effacement = t >= plan.plongee ? 1 - Math.min(1, (t - plan.plongee) / 500) : 1
    // 1.24 : les points des adresses sur la vue de la France (éteints au départ du premier zoom)
    if (t < plan.france.fin + 700) {
      donnees.groupes.forEach((gr, i) => pointAdresse(g, p([gr.lieu.lon, gr.lieu.lat]),
        eclatPoint(t, plan.france.points[i], plan.france.fin), t - plan.france.points[i], { k }))
    }
    // les traits de lumière (du vol des photos jusqu'à la plongée)
    if (t >= plan.volPhotos.debut && t < (plan.tour ? plan.tour.approche.debut : plan.plongee)) for (const gr of donnees.groupes) trait(g, p([gr.lieu.lon, gr.lieu.lat]), m)
    drapeauxDuTour(g, plan, t, p, m, false, k)
    // chez nous et les invités sans lieu
    if (t >= plan.volPhotos.debut) {
      const lueur = t >= plan.arrivee ? Math.min(1, (t - plan.arrivee) / 1200) : 0
      dessinerMaison(g, m[0], m[1], 72 * k, { age: t - plan.volPhotos.debut, lueur, alpha: effacement })
      if (sans.length) groupe(g, sans, images, m[0], m[1] + 70 * k, 64 * k, { age: t - plan.volPhotos.debut, alpha: effacement })
    }
    // les photos de chaque lieu : apparues à leur zoom, réduites à la convergence, puis en vol vers chez nous
    donnees.groupes.forEach((gr, i) => {
      if (t < plan.apparitions[i]) return
      const lieu = [gr.lieu.lon, gr.lieu.lat]
      let pos = p(lieu)
      if (t >= plan.volPhotos.debut) {
        const u = doux(Math.min(1, (t - plan.volPhotos.debut) / (plan.volPhotos.fin - plan.volPhotos.debut)))
        pos = p([lieu[0] + (chez[0] - lieu[0]) * u, lieu[1] + (chez[1] - lieu[1]) * u])
      }
      const reduit = t >= plan.convergence ? Math.min(1, (t - plan.convergence) / 1400) : 0
      groupe(g, invitesDu(gr, donnees), images, pos[0], pos[1], (120 - 48 * reduit) * k,
             { age: t - plan.apparitions[i], noms: t < plan.convergence, alpha: effacement })
    })
    drapeauxDuTour(g, plan, t, p, m, true, k)
    g.restore()
    if (fondu > 0) { g.save(); g.globalAlpha = fondu; g.fillStyle = '#0b0a09'; g.fillRect(0, 0, L, H); g.restore() }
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
    <h2 class="text-lg font-semibold">Film de l'ouverture</h2>
    <canvas bind:this={apercu} width="640" height="360" class="apercu" aria-label="Aperçu du tournage"></canvas>
    <div class="barre" aria-hidden="true"><div style="width: {etat === 'envoi' ? envoi : pourcent}%"></div></div>
    <p class="text-sm" role="status" data-tournage-message>
      {#if etat === 'tournage'}Image {image} sur {total} ({pourcent} %) — chaque image attend ses cartes.{:else if etat === 'envoi'}Envoi au NAS… {envoi} %{:else}{message}{/if}
    </p>
    {#if cache}<p class="text-sm text-primary" role="alert">Garde cet onglet au premier plan : le tournage est en pause.</p>{/if}
    <p class="text-xs text-muted-foreground">Le PC peut mettre quelques minutes. Ne ferme pas cet onglet.</p>
    <div class="mt-3 flex gap-2">
      {#if etat === 'erreur' || etat === 'fini'}
        <button class="bouton" onclick={() => onfini(null)}>Fermer</button>
      {:else}
        <button class="bouton" onclick={annuler} data-annuler-tournage>Annuler</button>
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
  .bouton { border-radius: 0.6rem; border: 1px solid rgb(255 255 255 / 0.2); padding: 0.45rem 1rem; font-size: 0.9rem; }
</style>
