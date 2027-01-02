<script>
  // 1.74 : les paroles de la chanson et leur traduction, l'une sous l'autre quand elles se suivent ligne à ligne. donnees : …/api/paroles/<id>
  // 1.83 : `langue` ('vo', 'fr' ou 'deux') se choisit dans les onglets de l'écran de note
  let { donnees, langue = 'deux' } = $props()
  const vue = $derived(donnees.francais ? langue : 'vo')
  const enFrancais = $derived(donnees.langues.length === 1 && donnees.langues[0] === 'français')
</script>

{#if donnees.francais}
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
</style>
