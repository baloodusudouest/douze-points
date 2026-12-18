<script>
  // 1.21 : la carte de l'ouverture, en direct. Sur la carte embarquée (aucun réseau), un faisceau part de chaque pays
  // de la soirée et file vers notre pays, aux couleurs de son drapeau ; à l'arrivée du dernier, notre pays s'illumine ;
  // puis la carte plonge vers la France. 1.22 : le dessin est dans lib/sceneFaisceaux.js (partagé avec le tournage du
  // film de l'ouverture).
  import { onMount, onDestroy } from 'svelte'
  import { creerSceneFaisceaux } from './sceneFaisceaux.js'
  import { regler } from './dessinCarte.js'

  // `cadreFrance` : le cadre où la carte finit ; `onfin` : appelé une fois la plongée finie
  // 1.26 : `fonds` : les images satellite (satellite.fondsFaisceaux) ; null : la carte dessinée
  let { donnees, monde, cadreFrance, fonds = null, onfin = () => {} } = $props()

  let canvas = $state()
  let raf = 0, t0 = 0, fini = false
  // svelte-ignore state_referenced_locally
  const scene = creerSceneFaisceaux({ donnees, monde, cadreFrance, fonds })

  function image(maintenant) {
    if (fini) return
    if (!t0) t0 = maintenant
    const ms = maintenant - t0
    const { g, L, H } = regler(canvas)
    scene.dessiner(g, Math.min(ms, scene.duree), L, H, canvas.width / L)
    if (ms >= scene.duree) { finir(); return }
    raf = requestAnimationFrame(image)
  }

  function finir() {
    if (fini) return
    fini = true
    cancelAnimationFrame(raf)
    onfin()
  }

  /** Télécommande « Passer l'étape ». */
  export function passer() { finir() }

  onMount(() => { raf = requestAnimationFrame(image) })
  onDestroy(() => { fini = true; cancelAnimationFrame(raf) })
</script>

<canvas bind:this={canvas} class="fixed inset-0 h-full w-full" data-carte-faisceaux={scene.nombre} aria-label="Les pays de la soirée envoient leurs faisceaux vers notre pays"></canvas>
