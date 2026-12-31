<script>
  // 1.73 (demande du propriétaire du 31/12/2026) : la liste de l'émission, ses vrais votes et ses liens d'écoute, lus sur GitHub par le
  // serveur (app/catalogue.py). Rien ne s'importe sans un geste ; une liste déjà là demande une confirmation. Seuls les liens
  // d'écoute qui manquent se remplissent d'eux-mêmes. Concours inconnu de ces dépôts : le bloc ne s'affiche pas.
  //   s : la soirée en brouillon    onfait() : la soirée a changé
  import { api } from '$lib/api.js'
  import { Button } from '$lib/components/ui/button/index.js'
  let { s, onfait } = $props()

  let vu = $state(null)
  let erreur = $state('')
  let occupe = $state(false)
  let sur = $state(false)
  let demande = 0

  const cle = $derived(`${s.id}|${s.concours}|${s.annee}|${s.emission}`)     // l'année ou l'émission corrigée : on redemande
  $effect(() => { cle; chercher() })
  async function chercher() {
    const n = ++demande
    vu = null; erreur = ''; sur = false
    try {
      const r = await api.get(`/api/soirees/${s.id}/catalogue`)
      if (n !== demande) return
      vu = r
      if (r.sans_lien && r.youtube) {
        const { trouves } = await api.post(`/api/soirees/${s.id}/catalogue/liens`)
        if (trouves && n === demande) onfait()
      }
    } catch (e) { if (n === demande) erreur = e.message }
  }
  async function importer() {
    if (s.chansons.length && !sur) { sur = true; return }
    occupe = true; erreur = ''
    try { await api.post(`/api/soirees/${s.id}/catalogue`); sur = false; await onfait() } catch (e) { erreur = e.message } finally { occupe = false }
  }
  const pluriel = (n, mot) => `${n} ${mot}${n > 1 ? 's' : ''}`
  const contenu = $derived(!vu ? '' : [pluriel(vu.nombre, 'chanson'), vu.votes ? 'vrais votes compris' : '',
    pluriel(vu.youtube ?? 0, 'lien') + ' YouTube', vu.spotify ? `${vu.spotify} Spotify` : ''].filter(Boolean).join(', '))
</script>

{#if vu?.etat !== 'hors'}
  <div class="mt-4 rounded-xl border p-4" data-import-liste={vu?.etat ?? 'attente'}>
    <p class="text-secondaire font-medium">Liste de l'édition {s.annee}</p>
    <p class="mt-1 text-petit text-muted-foreground" role="status">
      {#if erreur}Recherche impossible : {erreur}
      {:else if !vu}Recherche sur GitHub…
      {:else if vu.etat === 'liste'}{contenu}.{#if vu.sans_passage} L'ordre de passage n'est publié nulle part : la liste arrive par ordre alphabétique des pays, à remettre dans l'ordre si tu y tiens.{/if}
      {:else if vu.etat === 'sans_ordre'}{contenu}, mais pas encore l'ordre de passage. Colle la liste ci-dessous : les liens d'écoute se rempliront tout seuls.
      {:else if vu.panne}GitHub ne répond pas. Colle la liste ci-dessous, ou réessaie plus tard.
      {:else}Pas encore trouvée. Colle la liste ci-dessous.{/if}
    </p>
    {#if vu?.etat === 'liste'}
      {#if sur}<p class="mt-2 text-secondaire" role="alert">La liste enregistrée ({pluriel(s.chansons.length, 'chanson')}) sera remplacée.</p>{/if}
      <div class="mt-3 flex flex-wrap gap-2">
        <Button onclick={importer} disabled={occupe}>{occupe ? 'Import…' : sur ? 'Remplacer la liste' : 'Importer la liste'}</Button>
        {#if sur}<Button variant="outline" onclick={() => (sur = false)}>Annuler</Button>{/if}
      </div>
    {:else if vu || erreur}
      <Button class="mt-3" size="sm" variant="outline" onclick={chercher}>Chercher à nouveau</Button>
    {/if}
  </div>
{/if}
