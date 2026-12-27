<script>
  // 1.53 : la page du cadre de « Voir animé » (« #/tele?visite=1 ») : l'écran de la télé, nourri par la soirée inventée (lib/visite.js).
  // Elle attend l'habillage que lui donne la régie, puis dit à chaque écran où elle en est. Muette et en lecture seule (App.svelte).
  import { onMount } from 'svelte'
  import { api, visiter } from '$lib/api.js'
  import { creerVisite } from '$lib/visite.js'
  import Tele from './Tele.svelte'
  let tour = $state(0), erreur = $state('')          // tour : change : les écrans repartent de l'écran demandé
  let visite = null, dit = -1, voulu = 0, fois = 0          // voulu : l'écran demandé pendant le chargement ; fois : rend à la régie le numéro de sa dernière demande
  const dire = (m) => { if (window.parent !== window) window.parent.postMessage({ visite: m }, location.origin) }
  function annoncer() {
    if (!visite) return
    const { n } = visite.etat()
    if (n !== dit) dire({ ecran: (dit = n), fois })
  }
  // les vraies photos du tag (1.53.1), demandées dès l'ouverture et gardées : elles sont là quand l'hymne commence
  let gardees = []
  const cartes = api.get('/api/visite/cartes').catch(() => ({ cartes: {}, message: 'Photos indisponibles.' })).then((r) => {
    gardees = Object.values(r.cartes).flat().map((src) => Object.assign(new Image(), { src }))
    if (r.message) dire({ note: r.message })
    return r
  })
  async function recevoir(e) {
    const m = e.data?.visite
    if (e.origin !== location.origin || e.source !== window.parent || !m) return
    fois = m.fois ?? 0
    if ('habillage' in m) voulu = m.ecran ?? 0
    if ('habillage' in m) {
      try { visite = creerVisite(await api.get('/api/visite'), m.habillage, undefined, cartes); if (voulu) visite.aller(voulu); visiter(visite); tour++; annoncer() } catch (x) { erreur = x.message }
    } else if (!visite && Number.isInteger(m.aller)) voulu = m.aller
    else if (Number.isInteger(m.aller)) { visite.aller(m.aller); dit = -1; tour++; annoncer() }
  }
  onMount(() => {
    dire({ pret: true })
    const id = setInterval(annoncer, 250)
    return () => { clearInterval(id); gardees = [] }
  })
</script>

<svelte:window onmessage={recevoir} />

{#if erreur}<p class="grid h-screen place-items-center bg-black p-6 text-center text-muted-foreground" role="alert">{erreur}</p>
{:else if tour}{#key tour}<Tele apercu visite />{/key}
{:else}<div class="h-screen bg-black"></div>{/if}
