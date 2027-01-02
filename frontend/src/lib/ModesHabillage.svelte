<script>
  // 1.63 (demande du propriétaire du 29/12/2026) : les habillages par lieu, trois cases par édition : graphique, 3D, photo réaliste.
  // Ce qui n'est pas encore fait se voit déjà : son image, « En cours » en filigrane, sans rien à toucher.
  import ApercuHabillage from './ApercuHabillage.svelte'
  import EnCours from './habillage/EnCours.svelte'
  import { lieuDit } from './habillage/moments.js'
  import { Button } from './components/ui/button/index.js'
  let { lieux, tous, choisi = null, occupe = false, nom = (h) => h.nom, onprendre } = $props()
  const MODES = [['graphique', 'Graphique'], ['volume', '3D'], ['photo', 'Photo réaliste']]
  const par = $derived(new Map(tous.map((h) => [h.id, h])))
  const editions = $derived(lieux.filter((l) => l.annee && !l.concours)), autres = $derived(lieux.filter((l) => l.concours)), capitales = $derived(lieux.filter((l) => !l.annee))
</script>

{#snippet case_(l, m, titre, v)}
  {@const h = v.habillage ? par.get(v.habillage) : null}
  <li class="grid content-start gap-1" data-mode={m} data-etat={h ? 'pret' : 'en-cours'}>
    <span class="text-petit text-muted-foreground">{titre}</span>
    {#if h}
      <Button variant="outline" class="h-auto w-full flex-col items-stretch gap-2 rounded-xl p-2 text-left font-normal whitespace-normal aria-pressed:border-primary aria-pressed:bg-primary/10" aria-pressed={choisi === null ? undefined : h.id === choisi} aria-label={nom(h)} disabled={occupe} onclick={() => onprendre(h)} data-habillage={h.id}>
        {#if v.image}<img src={`/modes/${v.image}.webp`} alt="" loading="lazy" width="480" height="270" class="block aspect-video h-auto w-full rounded-lg" />{:else}<ApercuHabillage habillage={h} />{/if}
        <span class="text-secondaire">{v.nom}</span>
      </Button>
    {:else}
      <div class="grid gap-2 rounded-xl border border-dashed p-2">
        <EnCours src={`/modes/${v.image}.webp`} />
        <p class="text-secondaire">{v.nom}<span class="block text-petit text-muted-foreground">{v.resume}</span></p>
      </div>
    {/if}
  </li>
{/snippet}

{#each [['Eurovision, de la plus récente à la plus ancienne', editions], ['Les capitales', capitales], ['Eurovision Asia et Intervision', autres]] as [titre, ceux] (titre)}
  <section aria-label={titre}>
    <h3 class="mt-5 font-medium">{titre}</h3>
    {#each ceux as l (l.id)}
      <div class="mt-4" data-lieu={l.id}>
        <h4 class="text-secondaire font-medium">{lieuDit(l)}</h4>
        <ul class="mt-1 grid grid-cols-2 gap-3 lg:grid-cols-3" aria-label={`${l.ville}${l.annee ? ` ${l.annee}` : ''} : ses habillages`}>
          {#each MODES as [m, titreMode] (m)}{#each l[m] as v, i (i)}{@render case_(l, m, titreMode, v)}{/each}{/each}
        </ul>
      </div>
    {/each}
  </section>
{/each}
