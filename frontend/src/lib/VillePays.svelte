<script>
  // 1.55 (demande du propriétaire du 27/12/2026) : la ville et, à côté, le pays où le concours est organisé. Une ville connue choisit son
  // pays ; une ville inconnue le laisse à l'hôte. Un pays choisi à la main reste, jusqu'à ce qu'une autre ville connue soit tapée.
  import { onMount } from 'svelte'
  import { PAYS, NOMS } from './pays.js'
  import { chargerVilles } from './villes.js'
  import Drapeau from './Drapeau.svelte'
  let { ville = $bindable(''), pays = $bindable(''), classe = 'champ', saisie = '', libelle = 'Ville', exemple = 'Ville du concours' } = $props()
  const id = $props.id()
  let table = $state.raw(null)
  let deduit = $state(false)                 // le pays vient de la ville (et non de l'hôte)
  const connue = $derived(table?.trouver(ville) ?? '')
  function suivre() {
    if (connue) { pays = connue; deduit = true } else if (deduit) { pays = ''; deduit = false }
  }
  onMount(async () => { table = await chargerVilles(); if (!pays || pays === connue) suivre() })
</script>

<!-- hors du libellé, que les lecteurs d'écran liraient en entier -->
<datalist id="{id}-villes">{#each table?.noms ?? [] as v (v.nom + v.code)}<option value={v.nom}>{NOMS[v.code]}</option>{/each}</datalist>
<label class="min-w-0 {classe}">{libelle}
  <input class="w-full min-w-0 {saisie}" bind:value={ville} oninput={suivre} list="{id}-villes" autocomplete="off" maxlength="60" placeholder={exemple} />
</label>
<label class="min-w-0 {classe}"><span>Pays hôte{#if pays}&nbsp;<Drapeau {pays} code={pays} seul />{/if}</span>
  <select class="w-full min-w-0 {saisie}" bind:value={pays} onchange={() => (deduit = false)} aria-label="Pays hôte" data-pays-hote={pays}>
    <option value="">{ville.trim() ? 'À choisir' : 'Aucun'}</option>
    {#each PAYS as p (p.code)}<option value={p.code}>{p.nom}</option>{/each}
  </select>
  {#if table && ville.trim() && !connue && !pays}<span class="text-petit" style="color: #ffd84d" role="status">Ville inconnue : choisis son pays.</span>{/if}
</label>
