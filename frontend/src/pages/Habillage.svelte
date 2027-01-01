<script>
  // 1.82 (demande du propriétaire du 01/01/2027) : l'onglet « Habillage » : tout ce qui se voit et s'entend pendant une soirée, à un seul
  // endroit. « #/habillage » : Le déroulé ; « …/decors » ; « …/sons » ; « …/importer?soiree=12 » : le décor d'une soirée.
  import Deroule from '$lib/habillage/Deroule.svelte'
  import Decors from '$lib/habillage/Decors.svelte'
  import SonsCommuns from '$lib/habillage/SonsCommuns.svelte'
  import Importer from '$lib/habillage/Importer.svelte'
  let { session = {}, sous = '' } = $props()
  const VUES = [['', 'Le déroulé'], ['decors', 'Les décors'], ['sons', 'Sons communs']]
  const vue = $derived(VUES.some(([cle]) => cle === sous) ? sous : '')
</script>

{#if sous === 'importer'}
  <Importer />
{:else}
  <header class="mb-5 flex flex-wrap items-center gap-4">
    <h1 class="titre mr-auto">Habillage</h1>
    <nav class="flex w-full gap-1 rounded-xl bg-card p-1 sm:w-auto" aria-label="Habillage">
      {#each VUES as [cle, nom] (cle)}
        <a href={cle ? `#/habillage/${cle}` : '#/habillage'} aria-current={vue === cle ? 'page' : undefined} data-vue={cle || 'deroule'}
           class="inline-flex min-h-11 flex-1 items-center justify-center rounded-lg px-2 whitespace-nowrap sm:px-4 text-secondaire font-medium text-muted-foreground hover:text-foreground aria-[current=page]:bg-secondary aria-[current=page]:text-foreground aria-[current=page]:ring-1 aria-[current=page]:ring-primary">{nom}</a>
      {/each}
    </nav>
  </header>
  {#if vue === 'decors'}<Decors {session} />{:else if vue === 'sons'}<SonsCommuns {session} />{:else}<Deroule />{/if}
{/if}
