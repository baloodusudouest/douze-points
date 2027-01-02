<script>
  // 1.53 : la page du cadre de « Voir animé » (« #/tele?visite=1 ») : l'écran de la télé, nourri par la soirée inventée (lib/visite.js).
  // Elle attend l'habillage que lui donne la régie, puis dit à chaque écran où elle en est. Muette et en lecture seule (App.svelte).
  import { onMount, untrack } from 'svelte'
  import { api, visiter } from '$lib/api.js'
  import { creerVisite, scenesEntieres } from '$lib/visite.js'
  import * as sons from '$lib/sons.js'
  import Tele from './Tele.svelte'
  // 1.75 : `sonore` : « Montrer l'application » (lib/MontrerAppli.svelte) : le son, avec les fichiers de l'émission ; toujours en lecture seule
  let { sonore = false } = $props()
  let tour = $state(0), erreur = $state('')          // tour : change : les écrans repartent de l'écran demandé
  let visite = null, dit = -1, voulu = 0, fois = 0          // voulu : l'écran demandé pendant le chargement ; fois : rend à la régie le numéro de sa dernière demande
  const dire = (m) => { if (window.parent !== window) window.parent.postMessage({ visite: m }, location.origin) }
  function annoncer() {
    if (!visite || !tour) return
    const { n, fini } = visite.etat()
    if (fini) { partir(n); return }          // « Rester sur cet écran » : il recommence
    if (n !== dit) dire({ ecran: (dit = n), fois })
  }
  // les vraies photos du tag (1.53.1), demandées dès l'ouverture et gardées : elles sont là quand l'hymne commence
  let gardees = []
  // 1.75 : l'appli montrée à quelqu'un : aucune vraie photo de proche, seulement des photos dessinées
  const cartes = (untrack(() => sonore) ? Promise.resolve({ cartes: {}, message: '' }) : api.get('/api/visite/cartes')).catch(() => ({ cartes: {}, message: 'Photos indisponibles.' })).then((r) => {
    gardees = Object.values(r.cartes).flat().map((src) => Object.assign(new Image(), { src }))
    if (r.message) dire({ note: r.message })
    return r
  })
  let tours = 0
  function partir(n) { sons.arreterTout(); visite.aller(n); dit = -1; tour = ++tours; annoncer() }
  async function ouvrir(m) {
    const donnees = await api.get('/api/visite' + (sonore ? `?emission=${m.emission ?? 'finale'}${m.entier ? '&entier=true' : ''}${m.habillage?.id ? `&habillage=${encodeURIComponent(m.habillage.id)}` : ''}` : ''))
    if (sonore) {
      donnees.sonore = donnees.ouverture.sonore = true
      donnees.ouverture.hymne = donnees.son.hymne.present ? donnees.son.hymne : donnees.ouverture.hymne
      if (donnees.son.hymne_nom) donnees.ouverture.hymne_nom = donnees.son.hymne_nom          // 1.77 : le fichier de l'émission (l'essai jouait celui du repli)
      try { sons.emprunter(window.parent.__DOUZE_POINTS_CONTEXTE) } catch { /* une autre page : pas de son */ }
      sons.regler((await api.get('/api/reglages')).reglages)
      await Promise.race([sons.pourEmission(m.emission ?? 'finale'), new Promise((ok) => setTimeout(ok, 4000))])
    }
    visite = creerVisite(donnees, m.habillage, undefined, cartes, m.entier ? scenesEntieres(donnees.son) : undefined)
    if (voulu) visite.aller(voulu)
    visiter(visite); visite.tenir(tenu)
    if (repos) { if (m.rien) dire({ prepare: true }); return }
    tour = ++tours; annoncer()
  }
  let tenu = false
  let repos = false          // 1.82.1 : une vidéo passe par-dessus, même demandée pendant le chargement : aucun écran derrière avant qu'on en demande un
  async function recevoir(e) {
    const m = e.data?.visite
    if (e.origin !== location.origin || e.source !== window.parent || !m) return
    if ('tenir' in m) { tenu = m.tenir; visite?.tenir(tenu); return }
    if (m.repos) { repos = true; sons.arreterTout(); tour = 0; return }          // une vidéo passe par-dessus
    fois = m.fois ?? 0; repos = !!m.rien
    if ('habillage' in m) voulu = m.ecran ?? 0
    if ('habillage' in m) {
      try { await ouvrir(m) } catch (x) { erreur = x.message }
    } else if (!visite && Number.isInteger(m.aller)) voulu = m.aller
    else if (Number.isInteger(m.aller)) partir(m.aller)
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
