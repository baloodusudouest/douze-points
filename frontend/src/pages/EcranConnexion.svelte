<script>
  // « Connexion » (1.33) : l'écran commun des services (Services, signé) et, SOUS la fiche du service ouvert, ce qui est propre
  // à Douze points : les envois vers carnet (en attente) et les réglages d'un lien (`reglages` de la fiche : l'adresse du
  // webhook de Home Assistant, les lumières du salon, le tag Immich), avec leur « Enregistrer ». Le geste de la fiche carnet,
  // « Renvoyer les soirées clôturées », est porté ici (bouton plein sur la fiche). Services ne sait pas dessiner ces blocs : ils
  // vivent juste en dessous et suivent la tuile ouverte (aria-expanded) ; avec peu de services, tout est montré.
  import { onMount } from 'svelte'
  import { api } from '$lib/api.js'
  import Services from '$lib/services/Services.svelte'
  import ExtrasCarnet from '$lib/connexion/ExtrasCarnet.svelte'
  import ReglagesLien from '$lib/connexion/ReglagesLien.svelte'

  let { lectureSeule = false, ondeconnecte = null } = $props()
  let racine = $state(null)
  let ouvert = $state('')            // id du service dont la fiche est ouverte ; « * » : pas de tuiles, tout est montré
  let services = $state([])
  let version = $state(0)            // monte à chaque geste de fiche : les blocs du dessous se relisent

  async function ongeste(service, g) {
    if (g.id === 'renvoyer') {
      const r = await api.post('/api/carnet/envoyer', {})
      version++
      return `${r.envoyees} soirée${r.envoyees > 1 ? 's' : ''} sur ${r.soirees} reçue${r.envoyees > 1 ? 's' : ''} par carnet`
        + (r.en_attente ? ` ; ${r.en_attente} en attente (carnet injoignable ou trop ancien).` : '.')
    }
    return undefined
  }

  const choisis = $derived(ouvert === '*' ? services : services.filter((s) => s.id === ouvert))
  const montrerCarnet = $derived(choisis.some((s) => s.id === 'carnet'))
  const liens = $derived(choisis.filter((s) => s.reglages?.length))

  function suivre() {
    if (!racine) return
    const tuiles = racine.querySelectorAll('[id^="tuile-"]')
    if (!tuiles.length) { ouvert = services.length && services.length <= 3 ? '*' : ''; return }
    const t = racine.querySelector('[id^="tuile-"][aria-expanded="true"]')
    ouvert = t ? t.id.slice('tuile-'.length) : ''
  }
  async function lireServices() {
    try {
      const r = await fetch('/api/maison/services', { credentials: 'same-origin', headers: { Accept: 'application/json' } })
      if (r.status === 401) { ondeconnecte?.(); return }
      services = (await r.json()).services ?? []
      suivre()
    } catch { services = [] }
  }
  onMount(() => {
    lireServices()
    const observateur = new MutationObserver(suivre)
    observateur.observe(racine, { subtree: true, childList: true, attributes: true, attributeFilter: ['aria-expanded'] })
    suivre()
    return () => observateur.disconnect()
  })
</script>

<div bind:this={racine}>
  <Services {lectureSeule} {ondeconnecte} {ongeste} />
  <div id="extras-connexion" class="min-w-0" aria-label="Ce qui est propre à ce lien">
    {#if montrerCarnet}{#key version}<ExtrasCarnet />{/key}{/if}
    {#each liens as s (s.id)}<ReglagesLien reglages={s.reglages} titre="Réglages : {s.nom}" {lectureSeule} />{/each}
  </div>
</div>
