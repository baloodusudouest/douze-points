<script>
  // 1.27 (choix du propriétaire du 18/12/2026) : la Terre la nuit, en direct (lib/sceneGlobe.js, aussi utilisé par le film).
  // Les pays s'allument du plus lointain au plus proche, la France en dernier, puis la caméra plonge sur la France, jusqu'à
  // la vue exacte de la carte en ligne, qui prend le relais (`onfin`, puis le fondu d'OuvertureSoiree).
  // `complet` (« Globe jusqu'au bout », pas de carte en ligne) : le globe va jusqu'au 12 doré, puis `onfin`.
  // `horloge` (OuvertureSoiree) : le temps de l'ouverture (ms), partagé avec la carte en ligne ; la télécommande l'avance.
  // Si la carte en ligne lâche après le zoom sur la France, le globe reprend (complet) à l'heure de l'horloge.
  import { onMount, onDestroy } from 'svelte'
  import { creerSceneGlobe } from './sceneGlobe.js'
  import { regler } from './dessinCarte.js'
  import { chargerDrapeaux } from './drapeaux.js'
  import { chargerPortraits } from './dessinPhotos.js'

  let { donnees, monde, d, camFrance, chez, complet = false, horloge, onetape = () => {}, onfin = () => {} } = $props()

  let canvas = $state()
  let raf = 0, fini = false
  let scene = $state(null)
  let annonce = ''

  function image(maintenant) {
    if (fini) return
    const t = horloge.temps()
    const { g, L, H } = regler(canvas)
    scene.dessiner(g, Math.min(t, scene.duree), L, H, canvas.width / L)
    if (complet) {
      const e = t >= d.maisons.debut ? 'convergence' : t >= d.zoomFrance.fin ? 'zooms' : ''
      if (e && e !== annonce) { annonce = e; onetape(e) }
    }
    // le 12 reste posé un instant avant le mode d'emploi
    if (t >= scene.duree) { finir(); return }
    raf = requestAnimationFrame(image)
  }

  function finir() {
    if (fini) return
    fini = true
    cancelAnimationFrame(raf)
    onfin()
  }

  /** Télécommande « Passer l'étape » : au repère suivant (France, maisons, 12), sinon la fin. */
  export function passer() {
    const t = horloge.temps()
    const reperes = complet ? [d.zoomFrance.debut, d.maisons.debut, d.melange.debut] : [d.zoomFrance.debut]
    const r = reperes.find((x) => x > t + 50)
    if (r === undefined || !scene) finir()
    else horloge.avancerA(r)
  }

  onMount(async () => {
    // les drapeaux du cartouche et (globe jusqu'au bout) les visages : 1,5 s au plus, sinon sans
    const attente = (p) => Promise.race([p, new Promise((ok) => setTimeout(() => ok(new Map()), 1500))])
    const [drapeaux, portraits] = await Promise.all([
      attente(chargerDrapeaux((donnees.pays ?? []).map((p) => p.code)).catch(() => new Map())),
      complet ? attente(chargerPortraits(donnees.invites ?? [], 1500)) : Promise.resolve(new Map()),
    ])
    if (fini) return
    scene = creerSceneGlobe({ donnees, monde, d, camFrance, chez, complet, drapeaux, portraits })
    raf = requestAnimationFrame(image)
  })
  onDestroy(() => { fini = true; cancelAnimationFrame(raf) })
</script>

<canvas bind:this={canvas} class="fixed inset-0 h-full w-full" data-carte-globe={scene?.nombre ?? 0} data-globe-complet={complet ? '1' : '0'}
        aria-label="La Terre la nuit : les pays de la soirée s'allument aux couleurs de leur drapeau"></canvas>
