<script>
  // 1.21 : les photos des invités d'un même lieu (ouverture « tout le monde est là »). Plusieurs personnes à la même
  // adresse : un seul repère, toutes leurs photos côte à côte (choix du propriétaire du 11/12/2026). Jury : cadre or, public :
  // argent (comme les cartes d'arrivée). Photo absente : l'initiale.
  import { initiale } from './ouverture.js'

  // `taille` en pixels ; `noms` : les prénoms sous les photos ; `maison` : un repère « chez le propriétaire » sans photo
  let { invites = [], taille = 96, noms = true, maison = false } = $props()
  let rates = $state(new Set())
</script>

<div class="groupe" style="--t: {taille}px" data-groupe={invites.map((g) => g.id).join(',')}>
  {#if maison}
    <div class="maison" aria-label="Chez nous">
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 11.5 12 4l9 7.5V20a1 1 0 0 1-1 1h-5v-6h-6v6H4a1 1 0 0 1-1-1z" /></svg>
    </div>
  {:else}
    <div class="photos">
      {#each invites as g, i (g.id)}
        <div class="photo" class:jury={g.jury} style="--i: {i}; --n: {invites.length}">
          {#if g.portrait && !rates.has(g.id)}
            <img src={g.portrait} alt={g.prenom} onerror={() => (rates = new Set([...rates, g.id]))} />
          {:else}
            <span>{initiale(g.prenom)}</span>
          {/if}
        </div>
      {/each}
    </div>
    {#if noms}<p class="noms">{invites.map((g) => g.prenom).join(' · ')}</p>{/if}
  {/if}
</div>

<style>
  .groupe { display: flex; flex-direction: column; align-items: center; gap: 0.45rem; pointer-events: none; }
  .photos { display: flex; }
  .photo {
    --cadre: #c9ccd2; --halo: rgb(201 204 210 / 0.45);
    width: var(--t); height: var(--t); border-radius: 999px; overflow: hidden; display: grid; place-items: center;
    background: #26221e; border: calc(var(--t) * 0.05) solid var(--cadre);
    box-shadow: 0 0 0 calc(var(--t) * 0.04) rgb(0 0 0 / 0.5), 0 0 calc(var(--t) * 0.35) var(--halo);
    margin-left: calc(var(--t) * -0.18);
    animation: pop 520ms cubic-bezier(0.2, 1.4, 0.4, 1) both; animation-delay: calc(var(--i) * 110ms);
  }
  .photo:first-child { margin-left: 0; }
  .photo.jury { --cadre: #e8c26a; --halo: rgb(232 194 106 / 0.5); }
  .photo img { width: 100%; height: 100%; object-fit: cover; }
  .photo span { font-size: calc(var(--t) * 0.42); font-weight: 600; color: #f2ece2; }
  .noms {
    max-width: calc(var(--t) * 5); text-align: center; font-size: max(0.85rem, calc(var(--t) * 0.2)); font-weight: 600;
    color: #f2ece2; text-shadow: 0 1px 6px rgb(0 0 0 / 0.9), 0 0 2px #000; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  }
  .maison {
    width: var(--t); height: var(--t); border-radius: 999px; display: grid; place-items: center;
    background: radial-gradient(circle, rgb(229 85 159 / 0.9), rgb(229 85 159 / 0.25) 60%, transparent 72%);
    animation: pop 520ms cubic-bezier(0.2, 1.4, 0.4, 1) both;
  }
  .maison svg { width: 46%; height: 46%; fill: #fff4f9; filter: drop-shadow(0 0 6px rgb(255 255 255 / 0.7)); }
  @keyframes pop { from { transform: scale(0.2); opacity: 0; } to { transform: scale(1); opacity: 1; } }
  @media (prefers-reduced-motion: reduce) { .photo, .maison { animation: none; } }
</style>
