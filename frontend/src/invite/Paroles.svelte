<script module>
  let choix = $state('deux')          // gardé d'une chanson à l'autre
</script>
<script>
  // 1.74 : les paroles de la chanson et leur traduction, l'une sous l'autre quand elles se suivent ligne à ligne. donnees : …/api/paroles/<id>
  import BoutonNu from '$lib/components/ui/button/bouton-nu.svelte'
  let { donnees } = $props()
  const LANGUES = [['deux', 'Les deux'], ['fr', 'Français'], ['vo', 'Original']]
  const vue = $derived(donnees.francais ? choix : 'vo')
  const enFrancais = $derived(donnees.langues.length === 1 && donnees.langues[0] === 'français')
</script>

{#if donnees.francais}
  <div class="mb-4 flex flex-wrap gap-2" role="group" aria-label="Langue des paroles">
    {#each LANGUES as [id, nom] (id)}<BoutonNu class="nu-langue" aria-pressed={choix === id} onclick={() => (choix = id)} data-langue={id}>{nom}</BoutonNu>{/each}
  </div>
  {#if donnees.francais === 'ia' && vue !== 'vo'}<p class="mb-3 text-petit text-muted-foreground">Traduction automatique, à prendre avec le sourire.</p>{/if}
{:else if !enFrancais}<p class="mb-3 text-petit text-muted-foreground">Pas encore de traduction pour cette chanson.</p>{/if}
<div class="grid gap-6" data-paroles={vue}>
  {#each donnees.texte as s, i (i)}
    <div class="grid gap-2.5">
      {#if s.lignes && vue === 'deux'}
        {#each s.vo as v, k (k)}<p class="wrap-anywhere"><span class="vo">{v}</span>{#if s.fr[k] && s.fr[k] !== v}<span class="fr">{s.fr[k]}</span>{/if}</p>{/each}
      {:else}
        {#if vue !== 'fr' && s.vo.length}<p class="vo wrap-anywhere whitespace-pre-line">{s.vo.join('\n')}</p>{/if}
        {#if vue !== 'vo' && s.fr.length}<p class="wrap-anywhere whitespace-pre-line {vue === 'fr' ? 'vo' : 'fr'}">{s.fr.join('\n')}</p>{/if}
      {/if}
    </div>
  {/each}
</div>

<style>
  .vo { display: block; font-size: 1.1rem; font-weight: 500; line-height: 1.4; }
  .fr { display: block; font-size: 0.95rem; line-height: 1.4; color: color-mix(in oklab, var(--primary) 55%, var(--foreground)); }
  :global(.nu-langue) { min-height: 2.75rem; border-radius: 999px; border: 1px solid var(--border); padding: 0 1rem; font-size: 0.9rem; }
  :global(.nu-langue[aria-pressed="true"]) { border-color: var(--primary); background: color-mix(in oklab, var(--primary) 22%, var(--background)); }
  :global(.nu-langue):focus-visible { outline: 2px solid var(--primary); outline-offset: 2px; }
</style>
