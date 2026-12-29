<script>
  // 1.48 : une photo en forme de cœur ; sans photo, l'initiale sur la teinte du prénom ; `vide` : un bord épais, le décor animé visible dedans (pas encore arrivé).
  // La taille est celle de l'élément qui la contient (un carré).
  import { COEUR_CSS, COEUR_SVG, teintes } from './coeurs.js'
  import Medaillon from './Medaillon.svelte'
  import { ornement } from './decors.js'
  let { src = null, prenom = '', vide = false, jury = false } = $props()
  let casse = $state(false), vue = $state(false)
  const t = $derived(teintes(prenom))
</script>

{#if vide}
  <svg viewBox="0 0 100 100" aria-hidden="true"><path class="cerne-vide" d={COEUR_SVG} fill="none" stroke-width="8.5" /><path d={COEUR_SVG} fill="none" stroke="var(--e-texte,#fffaf2)" stroke-width="4.5" /></svg>
{:else}
  <span class="bord" class:jury class:orne={!!ornement()} style="clip-path: {COEUR_CSS}"><span class="dedans" style="clip-path: {COEUR_CSS}; background: linear-gradient(150deg, {t[0]}, {t[1]})">
    {#if !vue}<span class="initiale">{(prenom || '?').trim().charAt(0).toUpperCase() || '?'}</span>{/if}
    {#if src && !casse}<img {src} alt="" class:vue onload={() => (vue = true)} onerror={() => (casse = true)} />{/if}
  </span></span>
  {#if ornement()}<Medaillon genre={ornement()} n={ornement() === 'collier' ? 18 : 9} r={ornement() === 'spirale' ? 47 : 45} graine={(prenom || 'x').charCodeAt(0)} pousse />{/if}
{/if}

<style>
  svg { display: block; width: 100%; height: 100%; overflow: visible; }
  path { stroke-linejoin: round; } .cerne-vide { stroke: var(--e-contour, transparent); }
  .bord { position: relative; display: block; width: 100%; height: 100%; background: var(--e-texte,#fffaf2); }
  .bord.orne { width: 82%; height: 82%; margin: 9%; }
  .bord.jury { background: var(--e-cadre-jury, linear-gradient(135deg, #ffe9a8, #ffc93c 45%, #d99413)); }
  .dedans { position: absolute; inset: 2.2%; container-type: size; }
  .dedans img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; opacity: 0; }
  .dedans img.vue { opacity: 1; }
  .initiale { position: absolute; inset: 0 0 12%; display: grid; place-items: center; font-family: var(--e-police, Gloock), Georgia, serif; font-weight: var(--e-graisse, 400); font-size: 42cqh; line-height: 1; color: var(--e-texte,#fffaf2); }
</style>
