<script>
  // 1.54.0 (choix du propriétaire du 27/12/2026, proposition A) : au dévoilement, sous le total d'un pays, la photo de ceux qui lui ont mis
  // 12 points, jurés (bord or) et public. Elles arrivent une fois le total posé ; leur place est gardée dès le début : rien ne bouge.
  import { image } from './api.js'
  import PhotoCoeur from './PhotoCoeur.svelte'
  let { gens = [], soireeId, retard = 1200, large = 34 } = $props()
  const parLigne = $derived(gens.length <= 5 ? gens.length : Math.ceil(gens.length / 2))
  const taille = $derived(`min(${gens.length <= 3 ? 14 : gens.length <= 5 ? 11.5 : 9}vh, ${(large / Math.max(1, parLigne) / 1.12).toFixed(2)}vw)`)
  // un prénom n'est jamais coupé : la colonne s'élargit, et l'écriture rétrécit s'il le faut
  const lettres = $derived(Math.max(4, ...gens.map((g) => g.prenom.length)))
  const ecriture = $derived(`min(2.7vh, ${(large / Math.max(1, parLigne) / (lettres * 0.56 + 1)).toFixed(2)}vw)`)
</script>

{#if gens.length}
  <div class="donneurs" data-donneurs={gens.length} style="--c: {taille}; --e: {ecriture}">
    <ul style="grid-template-columns: repeat({parLigne}, minmax(calc(var(--c) * 1.1), max-content))">
      {#each gens as g, k (g.id)}
        <li style="animation-delay: {retard + Math.min(k * 130, 700)}ms"><span class="coeur"><PhotoCoeur src={image(`/api/soirees/${soireeId}/invites/${g.id}/portrait`)} prenom={g.prenom} jury={g.jury} /></span><span class="nom">{g.prenom}</span></li>
      {/each}
    </ul>
    <p class="or-tele" style="animation-delay: {retard}ms">{gens.length > 1 ? 'lui ont donné' : 'lui a donné'} 12 points</p>
  </div>
{/if}

<style>
  .donneurs { margin-top: 1.4vh; }
  ul { display: grid; justify-content: center; gap: 0.6vh 0; }
  li { display: grid; min-width: 0; justify-items: center; animation: poser 0.6s cubic-bezier(0.2, 0.9, 0.2, 1) both; }
  .coeur { position: relative; display: block; width: var(--c); height: var(--c); }
  .nom { padding: 0 0.35em; white-space: nowrap; font-size: var(--e); line-height: 1.35; }
  p { font-size: clamp(0.9rem, 3vh, 2rem); animation: poser 0.6s ease-out both; }
  @keyframes poser { from { opacity: 0; transform: scale(0.5); } 60% { opacity: 1; transform: scale(1.1); } to { opacity: 1; transform: none; } }
  @media (prefers-reduced-motion: reduce) { li, p { animation: none; } }
</style>
