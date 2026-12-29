<script>
  // 1.48 : les invités de l'écran d'accueil : un cœur par personne, vide jusqu'à son arrivée, puis sa photo (le sachet la fait
  // voler jusque-là ; avant : l'album Panini). `gens` : les attendus, dans l'ordre ; `colles` : Set des arrivés ; `pose` : ceux qui
  // viennent d'arriver ; `bind:cases` : l'élément de chaque cœur, pour que le sachet sache où voler ; `l`, `h` : la place (px).
  import { image } from './api.js'
  import PhotoCoeur from './PhotoCoeur.svelte'
  let { gens = [], colles = new Set(), pose = [], soireeId, l = 800, h = 380, cases = $bindable({}) } = $props()
  const NOM = 1.3                          // hauteur d'une place (cœur et prénom), en part du cœur
  const place = $derived.by(() => {
    const n = Math.max(1, gens.length)
    let mieux = { cols: n, c: 0 }
    for (let cols = 1; cols <= n; cols++) {
      const c = Math.min(l / cols / 1.12, h / Math.ceil(n / cols) / NOM)
      if (c > mieux.c) mieux = { cols, c }
    }
    return { cols: mieux.cols, c: Math.floor(Math.min(mieux.c, h * 0.62, l / 4)) }
  })
</script>

<ul class="gens" data-album style="grid-template-columns: repeat({place.cols}, {place.c * 1.1}px); --c: {place.c}px">
  <li class="sr-only" data-compte>{colles.size} / {gens.length} arrivés</li>
  {#each gens as g (g.id)}
    {@const la = colles.has(g.id)}
    <li class="case {la ? 'pleine' : 'vide'}" class:pose={pose.includes(g.id)} data-case={g.id}>
      <span class="coeur" bind:this={cases[g.id]}>
        {#if la}<PhotoCoeur src={image(`/api/soirees/${soireeId}/invites/${g.id}/portrait`)} prenom={g.prenom} jury={g.jury} />{:else}<PhotoCoeur vide />{/if}
      </span>
      <span class="nom">{g.prenom}</span>
    </li>
  {/each}
</ul>

<style>
  .gens { position: relative; display: grid; gap: calc(var(--c) * 0.04) 0; }
  .case { display: grid; min-width: 0; justify-items: center; }
  .coeur { position: relative; display: block; width: var(--c); height: var(--c); }
  .nom { max-width: 100%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: max(0.7rem, calc(var(--c) * 0.17)); line-height: 1.4; }
  .vide .nom { opacity: 0.65; }
  :global(html[data-monde]) .vide .nom { opacity: 1; }
  .pose .coeur { animation: battre 0.9s cubic-bezier(0.2, 0.9, 0.2, 1) both; }
  @keyframes battre { 0% { transform: scale(1); } 25% { transform: scale(1.22); } 50% { transform: scale(0.97); } 70% { transform: scale(1.08); } 100% { transform: none; } }
</style>
