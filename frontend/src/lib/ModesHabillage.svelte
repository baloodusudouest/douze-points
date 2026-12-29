<script>
  // 1.63 (demande du propriétaire du 29/12/2026) : les habillages par lieu, trois cases par édition : graphique, 3D, photo réaliste.
  // Ce qui n'est pas encore fait se voit déjà : son image, « En cours » en filigrane, sans rien à toucher.
  import ApercuHabillage from './ApercuHabillage.svelte'
  import { Button } from './components/ui/button/index.js'
  let { lieux, tous, choisi = null, occupe = false, nom = (h) => h.nom, onprendre } = $props()
  const MODES = [['graphique', 'Graphique'], ['volume', '3D'], ['photo', 'Photo réaliste']]
  const par = $derived(new Map(tous.map((h) => [h.id, h])))
  const editions = $derived(lieux.filter((l) => l.annee)), capitales = $derived(lieux.filter((l) => !l.annee))
</script>

{#snippet case_(l, m, titre, v)}
  {@const h = v.habillage ? par.get(v.habillage) : null}
  <li class="grid content-start gap-1" data-mode={m} data-etat={h ? 'pret' : 'en-cours'}>
    <span class="text-petit text-muted-foreground">{titre}</span>
    {#if h}
      <Button variant="outline" class="h-auto w-full flex-col items-stretch gap-2 rounded-xl p-2 text-left font-normal whitespace-normal aria-pressed:border-primary aria-pressed:bg-primary/10" aria-pressed={choisi === null ? undefined : h.id === choisi} aria-label={nom(h)} disabled={occupe} onclick={() => onprendre(h)} data-habillage={h.id}>
        {#if v.image}<img src={`/modes/${v.image}.webp`} alt="" loading="lazy" width="480" height="270" class="block aspect-video h-auto w-full rounded-lg" />{:else}<ApercuHabillage habillage={h} />{/if}
        <span class="text-secondaire">{v.nom || 'Les couleurs de l’édition'}</span>
      </Button>
    {:else}
      <div class="grid gap-2 rounded-xl border border-dashed p-2">
        <div class="attente rounded-lg"><img src={`/modes/${v.image}.webp`} alt="" loading="lazy" width="480" height="270" /><span>En cours</span></div>
        <p class="text-secondaire">{v.nom}<span class="block text-petit text-muted-foreground">{v.resume}</span></p>
      </div>
    {/if}
  </li>
{/snippet}

{#each [['Eurovision, de la plus récente à la plus ancienne', editions], ['Les capitales', capitales]] as [titre, ceux] (titre)}
  <section aria-label={titre}>
    <h3 class="mt-5 font-medium">{titre}</h3>
    {#each ceux as l (l.id)}
      <div class="mt-4" data-lieu={l.id}>
        <h4 class="text-secondaire font-medium">{l.annee ? `${l.annee} ${l.ville}` : l.ville}</h4>
        <ul class="mt-1 grid grid-cols-2 gap-3 lg:grid-cols-3" aria-label={`${l.ville}${l.annee ? ` ${l.annee}` : ''} : ses habillages`}>
          {#each MODES as [m, titreMode] (m)}{#each l[m] as v, i (i)}{@render case_(l, m, titreMode, v)}{/each}{/each}
        </ul>
      </div>
    {/each}
  </section>
{/each}

<style>
  .attente { position: relative; aspect-ratio: 16 / 9; overflow: hidden; background: #0a0f1c; }
  .attente img { display: block; width: 100%; height: 100%; object-fit: cover; filter: saturate(0.45) brightness(0.62); }
  .attente span { position: absolute; inset: 0; display: grid; place-items: center; transform: rotate(-16deg); font-size: clamp(1.5rem, 3.2vw, 2.4rem); font-weight: 700; letter-spacing: 0.04em; color: rgb(255 255 255 / 0.78); text-shadow: 0 1px 10px rgb(0 0 0 / 0.75); pointer-events: none; }
</style>
