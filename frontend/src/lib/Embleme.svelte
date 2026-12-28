<script>
  // L'emblème de la soirée : le logo déposé par l'hôte s'il y en a un, sinon celui de la ville hôte (1.60), sinon le « 12 » sous un projecteur.
  // La hauteur suit la taille du texte (1em), comme Logo.
  // 1.33.3 : `plaque` = la couleur de la plaque calculée à l'import quand le logo, détouré, se perd dans le fond sombre
  // (un logo noir, par exemple) ; vide : le logo se lit tel quel.
  import Logo from './Logo.svelte'
  import DouzeVille from './DouzeVille.svelte'
  import { douze } from './douze.svelte.js'
  let { src = null, plaque = '' } = $props()
</script>

{#if src && plaque}
  <span data-logo-plaque={plaque} class="inline-flex max-w-full" style="background: {plaque}; padding: 0.12em; border-radius: 0.2em">
    <img {src} alt="Logo de l'évènement" style="height: 1em; width: auto; max-width: 100%; object-fit: contain" />
  </span>
{:else if src}
  <img {src} alt="Logo de l'évènement" style="height: 1em; width: auto; max-width: 100%; object-fit: contain" />
{:else if douze.id}
  <DouzeVille />
{:else}
  <Logo />
{/if}
