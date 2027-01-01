<script>
  // 1.82 : une image d'un moment ou d'un décor. Sans image (habillage de l'hôte, image absente) : son aperçu dessiné.
  import ApercuHabillage from '../ApercuHabillage.svelte'
  let { src = '', habillage = null, haute = false } = $props()
  let rate = $state('')
</script>

{#if src && rate !== src}
  <img {src} alt="" loading="lazy" decoding="async" class:haute onerror={() => (rate = src)} />
{:else if habillage}
  {#key habillage.id}<ApercuHabillage {habillage} />{/key}
{:else}
  <span class="vide" aria-hidden="true"></span>
{/if}

<style>
  img, .vide { display: block; width: 100%; aspect-ratio: 16 / 9; object-fit: cover; border-radius: 0.5rem; background: var(--secondary); }
  .haute { aspect-ratio: 390 / 700; }
</style>
