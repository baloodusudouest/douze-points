<script>
  // 1.59 : un invité arrive, joué par la mise en scène de l'habillage (lib/spectacles, moment 0) à la place du sachet : mêmes temps,
  // même son, mêmes appels (`onpose`, `onfini`) que lib/Sachet.svelte, pour que la soirée ne voie pas la différence.
  import { onMount, onDestroy, untrack } from 'svelte'
  import Spectacle from './Spectacle.svelte'
  import { M } from './spectacles/index.js'
  import { deArrivee } from './spectacles/donnees.js'
  import * as sons from './sons.js'
  import { courbe } from './sachet.js'
  let { cartes = [], qr = null, onpose = () => {}, onfini = () => {}, reperes = null } = $props()
  const temps = courbe(untrack(() => reperes)), donnees = deArrivee(cartes)
  let debut = 0, minuteries = []
  const quand = () => ({ m: M.arrivee, t: debut ? Math.min(12.99, temps.visuel(performance.now() - debut) / 1000) : 0 })
  onMount(() => { minuteries.push(setTimeout(partir, 2500)) })          // la 3D tarde : la soirée n'attend pas
  function partir() {
    if (debut) return
    debut = performance.now()
    sons.jouer('ouverture')
    minuteries.push(setTimeout(() => onpose(cartes.map((c) => c.id)), temps.pose), setTimeout(onfini, temps.fin + 90 * (cartes.length - 1)))
  }
  onDestroy(() => minuteries.forEach(clearTimeout))
</script>

<div class="fixed inset-0 z-40" role="status" aria-label="Bienvenue {cartes.map((c) => c.prenom).join(', ')}" data-arrivee>
  <Spectacle {donnees} portraits={cartes} {qr} {quand} onpret={partir} nom="arrivee" />
</div>
