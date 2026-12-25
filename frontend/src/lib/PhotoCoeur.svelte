<script>
  // 1.48 : une photo en forme de cœur ; sans photo, l'initiale sur la teinte du prénom ; `vide` : le contour seul (pas encore arrivé).
  // La taille est celle de l'élément qui la contient (un carré).
  import { COEUR_CSS, COEUR_SVG, teintes } from './coeurs.js'
  let { src = null, prenom = '', vide = false, jury = false } = $props()
  let casse = $state(false), vue = $state(false)
  const t = $derived(teintes(prenom))
</script>

{#if vide}
  <svg viewBox="0 0 100 100" aria-hidden="true"><path d={COEUR_SVG} fill="none" stroke="#ffffff70" stroke-width="1.8" /></svg>
{:else}
  <span class="bord" class:jury style="clip-path: {COEUR_CSS}"><span class="dedans" style="clip-path: {COEUR_CSS}; background: linear-gradient(150deg, {t[0]}, {t[1]})">
    {#if !vue}<span class="initiale">{(prenom || '?').trim().charAt(0).toUpperCase() || '?'}</span>{/if}
    {#if src && !casse}<img {src} alt="" class:vue onload={() => (vue = true)} onerror={() => (casse = true)} />{/if}
  </span></span>
{/if}

<style>
  svg { display: block; width: 100%; height: 100%; overflow: visible; }
  .bord { position: relative; display: block; width: 100%; height: 100%; background: #fffaf2; }
  .bord.jury { background: linear-gradient(135deg, #ffe9a8, #ffc93c 45%, #d99413); }
  .dedans { position: absolute; inset: 2.2%; container-type: size; }
  .dedans img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; opacity: 0; }
  .dedans img.vue { opacity: 1; }
  .initiale { position: absolute; inset: 0 0 12%; display: grid; place-items: center; font-family: Gloock, Georgia, serif; font-size: 42cqh; line-height: 1; color: #fffaf2; }
</style>
