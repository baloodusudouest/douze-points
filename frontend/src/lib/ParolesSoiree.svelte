<script>
  // 1.74 : où en sont les paroles et leur traduction pour la soirée en préparation. Le PC traduit seul, toutes les cinq minutes, s'il est allumé.
  import { onDestroy } from 'svelte'
  import { api } from '$lib/api.js'
  import { Button } from '$lib/components/ui/button/index.js'
  let { s } = $props()
  let e = $state(null), erreur = $state('')
  let minuterie
  async function lire() {
    clearTimeout(minuterie)
    try { e = await api.get(`/api/soirees/${s.id}/paroles`) } catch { /* relu au prochain tour */ }
    minuterie = setTimeout(lire, e?.en_cours ? 4000 : 20000)
  }
  $effect(() => { void s.id; void s.chansons.length; lire(); return () => clearTimeout(minuterie) })
  onDestroy(() => clearTimeout(minuterie))
  async function traduire() {
    erreur = ''
    try { await api.post(`/api/soirees/${s.id}/paroles/traduire`); await lire() } catch (x) { erreur = x.message }
  }
  const n = (x, mot) => `${x} ${mot}${x > 1 ? 's' : ''}`
</script>

{#if e?.total}
  <div class="mt-4 rounded-xl border p-4" data-paroles-soiree>
    <p class="text-secondaire font-medium">Paroles pour les invités</p>
    <p class="mt-1 text-petit text-muted-foreground" role="status">
      {#if !e.paroles}Pas encore trouvées. Elles arrivent en général quelques jours avant le concours.
      {:else}{n(e.paroles, 'chanson')} sur {e.total} avec leurs paroles. {!e.a_traduire ? 'Toutes se lisent en français.' : `${n(e.a_traduire, 'chanson')} à traduire.`}
        {#if e.a_traduire && e.en_cours}Traduction en cours sur le PC…
        {:else if e.a_traduire && !e.ia}L'IA du PC n'est pas réglée : les invités liront l'original.
        {:else if e.a_traduire && e.arret === 'pc'}Le PC ne répond pas : allume-le, la traduction reprendra seule.
        {:else if e.a_traduire}Le PC s'en occupe dès qu'il est allumé.{/if}{/if}
    </p>
    {#if erreur}<p class="mt-2 text-secondaire text-destructive" role="alert">{erreur}</p>{/if}
    {#if e.a_traduire > 0 && e.ia && !e.en_cours}<Button class="mt-3" size="sm" variant="outline" onclick={traduire}>Traduire maintenant</Button>{/if}
  </div>
{/if}
