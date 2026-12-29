<script>
  // 1.41 (demande du propriétaire du 23/12/2026) : le premier écran du dévoilement, « EUROPE, » barré d'un trait, « euh… LE
  // SALON, » posés de travers à la place, puis « STOP VOTING NOW! » (sa phrase et son animation) : les mots tombent l'un après l'autre. Calé sur l'heure du serveur : `ecoule`
  // (ms déjà passées dans ce pas) reprend l'animation là où elle en est. Mouvement réduit : tout est là, sans animation.
  // « euh… LE SALON, » est écrit au feutre, comme une correction à la main (Permanent Marker, licence Apache 2.0, dans l'appli),
  // du même feutre que le trait qui barre « EUROPE, ».
  import '@fontsource/permanent-marker/latin-400.css'
  import { onMount, untrack } from 'svelte'
  import { fade } from 'svelte/transition'
  import { prefersReducedMotion } from 'svelte/motion'
  import * as sons from '$lib/sons.js'
  import { aVif, E } from './habillage.js'
  import { placeStop } from './placeStop.js'
  const place = placeStop(E.decor.nom)
  let { fond = false, ecoule = 0, jury = true } = $props()
  const depart = untrack(() => ecoule)        // l'animation court seule ensuite
  if (typeof document !== 'undefined') document.fonts?.load('40px "Permanent Marker"', 'LE SALON, euh…').catch(() => {})
  // 1.42.1 : le bruit du feutre, quand il barre « EUROPE, » et écrit « euh… LE SALON, » (pas de geste à l'écran : pas de bruit)
  onMount(() => (prefersReducedMotion.current ? undefined : sons.feutre(depart)))
</script>

<div class="stop" class:ton-vif={fond && aVif()} class:fond class:reduit={prefersReducedMotion.current} style="--e: {-depart}ms" role="status" aria-label="Europe, euh… le salon, stop voting now!"
     data-stop-vote out:fade={{ duration: prefersReducedMotion.current ? 0 : 350 }}>
  <div class="texte" data-trou style:transform={place.taille < 1 ? `translateY(${place.haut * 100}vh) scale(${place.taille})` : null}>
  <p class="europe"><span>Europe,</span><svg viewBox="0 0 100 20" preserveAspectRatio="none" aria-hidden="true"><path d="M1 13 C 22 5, 40 15, 62 8 S 90 6, 99 11" /></svg></p>
  <p class="salon"><small>euh…</small><span>LE SALON,</span></p>
  <p class="gros">Stop</p>
  <p class="vote"><span>voting</span><span class="now">now!</span></p>
  <p class="clos">Les votes sont clos. {jury ? 'Place aux points du jury.' : 'Place aux points.'}</p>
  </div>
</div>

<style>
  /* 1.48 : les cœurs s'écartent autour des mots (lib/Trame.svelte) ; le fond uni ne sert qu'aux archives */
  .stop { --feutre: var(--e-feutre, #ff8cc2); pointer-events: none; position: absolute; inset: 0; z-index: 40; display: grid; place-content: center; justify-items: center; overflow: hidden; text-align: center; background: var(--e-clairiere,#12060f); }
  .stop.fond { background: none; }
  .texte { position: relative; display: grid; justify-items: center; font-family: var(--e-police, Gloock), Georgia, serif; font-weight: var(--e-graisse, 400); color: var(--e-texte,#fffaf2); }
  p { position: relative; margin: 0; line-height: 0.98; }
  .europe { font-size: min(9.4vh, 7vw); }
  .europe span { display: inline-block; animation: choc 0.5s calc(var(--e) + 0.3s) cubic-bezier(0.2, 0.9, 0.2, 1) both, pale 0.5s calc(var(--e) + 1.7s) both; }
  .europe svg { position: absolute; left: -6%; top: 0; width: 112%; height: 100%; animation: barrer 0.4s calc(var(--e) + 1.4s) cubic-bezier(0.6, 0, 0.2, 1) both; }
  .europe path { fill: none; stroke: var(--feutre); stroke-width: 1.2vh; stroke-linecap: round; vector-effect: non-scaling-stroke; }
  .salon { display: flex; align-items: baseline; gap: 0.3em; margin: 1.2vh 0 1.2vh; font-family: 'Permanent Marker', 'Segoe Print', 'Marker Felt', cursive; font-size: min(13vh, 10vw); font-weight: 400;
    color: var(--feutre); rotate: -4deg; }
  .salon span { animation: choc 0.5s calc(var(--e) + 2.6s) cubic-bezier(0.2, 0.9, 0.2, 1) both; }
  .salon small { font-size: 0.6em; animation: choc 0.5s calc(var(--e) + 1.95s) cubic-bezier(0.2, 0.9, 0.2, 1) both; }
  .gros { font-size: min(23vh, 19vw); color: var(--e-accent,#ff5aa8);
    animation: choc 0.5s calc(var(--e) + 3.4s) cubic-bezier(0.2, 0.9, 0.2, 1) both; }
  .vote { display: flex; gap: 0.28em; font-size: min(13vh, 11vw); }
  .vote span { display: inline-block; animation: choc 0.5s calc(var(--e) + 4.1s) cubic-bezier(0.2, 0.9, 0.2, 1) both; }
  .vote .now { animation-delay: calc(var(--e) + 4.8s); }
  .clos { margin-top: 3.5vh; font-size: max(0.9rem, 3.4vh); font-family: var(--font-sans); color: var(--e-doux,#e4d8d1); animation: choc 0.5s calc(var(--e) + 6s) cubic-bezier(0.2, 0.9, 0.2, 1) both; }
  .reduit :is(p, span, small, svg) { animation: none; }
  .reduit .europe span { opacity: 0.4; }
  @keyframes pale { to { opacity: 0.4; } }
  @keyframes barrer { from { clip-path: inset(-20% 100% -20% 0); } to { clip-path: inset(-20% -2% -20% 0); } }
  @keyframes choc { from { opacity: 0; transform: scale(1.7); } }
</style>
