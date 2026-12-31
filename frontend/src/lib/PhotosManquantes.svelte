<script>
  // 1.72 (demande du propriétaire du 31/12/2026) : avant la soirée, qui aura trop peu de photos à sa présentation. À la soirée du 30/12, deux
  // invités n'en avaient qu'une ou aucune, et rien ne le disait.
  import { api } from '$lib/api.js'
  import { Button } from '$lib/components/ui/button/index.js'
  let { soiree, attendus = 0, onphotos = null } = $props()
  let lu = $state(null)
  $effect(() => { void attendus; api.get(`/api/soirees/${soiree}/photos-manquantes`).then((r) => (lu = r)).catch(() => (lu = null)) })
  const dire = (g) => `${g.choisies ? `${g.choisies} photo${g.choisies > 1 ? 's' : ''} choisie${g.choisies > 1 ? 's' : ''} sur ${lu.places}` : 'aucune photo choisie'}${
    g.completees ? `, l'appli complète avec ${g.completees} autre${g.completees > 1 ? 's' : ''} d'Immich` : g.relie ? ', rien d\'autre dans Immich' : ', pas relié à Immich'}`
</script>

{#if lu && !lu.lu}
  <p class="text-petit text-muted-foreground" data-photos-manquantes="inconnu">Immich ne répond pas : je ne sais pas si chacun a ses photos.</p>
{:else if lu?.invites.length}
  <div class="rounded-xl border border-primary/50 p-4 text-secondaire" role="note" data-photos-manquantes={lu.invites.length}>
    <p class="font-medium">Peu de photos pour la présentation</p>
    <ul class="mt-1 grid gap-0.5 text-muted-foreground">{#each lu.invites as g (g.id)}<li><span class="text-foreground">{g.prenom}</span> : {dire(g)}</li>{/each}</ul>
    {#if onphotos}<Button variant="outline" size="sm" class="mt-3" onclick={onphotos}>Choisir les photos</Button>{/if}
  </div>
{/if}
