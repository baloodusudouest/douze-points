<script>
  // 1.28 (demandes du propriétaire du 19/12/2026) : l'hymne d'ouverture, en direct. La musique (son « hymne » de l'hôte,
  // adaptée au nombre de pays : lib/hymne.js) passe par le contexte audio des sons (volume et muet des Réglages) ; l'image
  // suit l'horloge audio (lib/sceneHymne.js, aussi utilisé par le film). Sans son possible (aperçu muet, Web Audio
  // absent ou fichier illisible), l'image suit l'horloge de la page.
  import { onMount, onDestroy } from 'svelte'
  import * as sons from './sons.js'
  import { morceaux, assembler } from './hymne.js'
  import { chargerHymne } from './chargerHymne.js'
  import { creerSceneHymne } from './sceneHymne.js'
  import { regler } from './dessinCarte.js'

  let { donnees, onetape = () => {}, onfin = () => {} } = $props()

  let canvas = $state()
  let pret = $state(false), avecSon = $state(false)
  let scene = null, d = null
  let raf = 0, fini = false, annonce = ''
  let ctx = null, source = null, tampon = null, debutAudio = 0, debutPage = 0, depart = 0

  // 1.28.3 : l'horloge audio avance avant que le son sorte des enceintes (latence de sortie : HDMI, Miracast,
  // Bluetooth) ; l'image se cale sur ce qu'on entend
  const latence = () => (ctx ? (ctx.outputLatency || 0) + (ctx.baseLatency || 0) : 0)
  const temps = () => (source && ctx ? (ctx.currentTime - debutAudio - latence()) * 1000 + depart : performance.now() - debutPage + depart)

  function jouerDepuis(ms) {
    depart = Math.max(0, ms)
    try { source?.stop() } catch { /* déjà arrêtée */ }
    source = null
    if (ctx && tampon) {
      source = ctx.createBufferSource()
      source.buffer = tampon
      source.connect(sons.sortieGenerale() || ctx.destination)
      debutAudio = ctx.currentTime + 0.05
      source.start(debutAudio, depart / 1000)
    }
    debutPage = performance.now()
  }

  function image() {
    if (fini) return
    const t = globalThis.__DOUZE_POINTS_HYMNE_FIGE?.(d) ?? temps()         // tests d'écran : une image voulue
    const { g, L, H } = regler(canvas)
    scene.dessiner(g, Math.min(t, d.fin), L, H, canvas.width / L)
    const e = t >= d.invites.ensemble ? 'convergence' : t >= d.invites.titre ? 'zooms' : ''
    if (e && e !== annonce) { annonce = e; onetape(e) }
    if (t >= d.fin) { finir(); return }
    raf = requestAnimationFrame(image)
  }

  function finir() {
    if (fini) return
    fini = true
    cancelAnimationFrame(raf)
    try { source?.stop() } catch { /* déjà arrêtée */ }
    onfin()
  }

  /** Télécommande « Passer l'étape » : au repère suivant (défilé, invités, tous ensemble, le 12), sinon la fin. */
  export function passer() {
    if (!d) { finir(); return }
    const t = temps()
    const r = [d.drop, d.invites.titre, d.invites.ensemble, d.noir].find((x) => x > t + 80)
    if (r === undefined) finir()
    else jouerDepuis(r)
  }

  // 1.53 : la visite (« Voir animé ») : aller droit à une partie, même demandée pendant le chargement
  const PARTIES = { titre: () => d.titre - 1200, defile: () => d.drop, groupe: () => d.cartonsA.at(-1), invites: () => d.invites.titre, ensemble: () => d.invites.ensemble, douze: () => d.noir }
  let voulue = ''
  export function allerA(partie) { voulue = partie; if (pret && !fini && PARTIES[partie]) jouerDepuis(PARTIES[partie]()) }

  onMount(async () => {
    const tout = await chargerHymne(donnees)
    if (fini) return
    d = tout.d
    scene = creerSceneHymne({ donnees, d, drapeaux: tout.drapeaux, images: tout.images, famille: tout.famille })
    ctx = sons.contexte()
    if (ctx && tout.brut) {
      try {
        const brut = await ctx.decodeAudioData(tout.brut.slice(0))
        const canaux = Array.from({ length: brut.numberOfChannels }, (_, c) => brut.getChannelData(c))
        const fait = assembler(canaux, brut.sampleRate, morceaux(d.delta))
        tampon = ctx.createBuffer(fait.canaux.length, fait.canaux[0].length, brut.sampleRate)
        fait.canaux.forEach((c, i) => tampon.copyToChannel(c, i))
        if (ctx.state !== 'running') await Promise.race([ctx.resume(), new Promise((ok) => setTimeout(ok, 800))])
        avecSon = true
      } catch { tampon = null }
    }
    if (fini) return
    pret = true
    jouerDepuis(+(globalThis.__DOUZE_POINTS_HYMNE_DEPART ?? 0) || 0)    // tests d'écran : partir plus loin
    if (voulue) allerA(voulue)
    raf = requestAnimationFrame(image)
  })
  onDestroy(() => { fini = true; cancelAnimationFrame(raf); try { source?.stop() } catch { /* rien */ } })
</script>

<canvas bind:this={canvas} class="fixed inset-0 h-full w-full bg-[#06040c]" data-hymne={pret ? (scene?.nombre ?? 0) : 'chargement'}
        data-hymne-son={avecSon ? '1' : '0'} aria-label="L'hymne d'ouverture : ce soir, le défilé des drapeaux, les invités, le 12"></canvas>
