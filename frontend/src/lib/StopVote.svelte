<script>
  // 1.41 (demande du propriétaire du 23/12/2026) : le premier écran du dévoilement, « EUROPE, » barré d'un trait, « euh… LE
  // SALON, » posés de travers à la place, puis « STOP VOTING NOW! » (sa phrase et son animation) : les mots tombent l'un après l'autre, puis la barre du bas compte le temps jusqu'aux points du jury. Calé sur l'heure du serveur : `ecoule`
  // (ms déjà passées dans ce pas) reprend l'animation là où elle en est. Mouvement réduit : tout est là, sans animation.
  // « euh… LE SALON, » est écrit au feutre, comme une correction à la main (Permanent Marker, licence Apache 2.0, dans l'appli),
  // du même feutre que le trait qui barre « EUROPE, ».
  import '@fontsource/permanent-marker/latin-400.css'
  import { onMount, untrack } from 'svelte'
  import { fade } from 'svelte/transition'
  import { prefersReducedMotion } from 'svelte/motion'
  import * as sons from '$lib/sons.js'
  let { fond = false, duree = 10000, ecoule = 0, jury = true, pause = false } = $props()
  const [depart, duree0] = untrack(() => [ecoule, duree])        // l'animation court seule ensuite
  if (typeof document !== 'undefined') document.fonts?.load('40px "Permanent Marker"', 'LE SALON, euh…').catch(() => {})
  // 1.42.1 : le bruit du feutre, quand il barre « EUROPE, » et écrit « euh… LE SALON, » (pas de geste à l'écran : pas de bruit)
  onMount(() => (prefersReducedMotion.current ? undefined : sons.feutre(depart)))
</script>

<div class="stop" class:fond class:reduit={prefersReducedMotion.current} class:pause style="--e: {-depart}ms; --d: {duree0}ms" role="status" aria-label="Europe, euh… le salon, stop voting now!"
     data-stop-vote out:fade={{ duration: prefersReducedMotion.current ? 0 : 350 }}>
  <i class="onde" aria-hidden="true"></i><i class="onde deux" aria-hidden="true"></i>
  <div class="texte">
  <p class="europe"><span>EUROPE,</span><svg viewBox="0 0 100 20" preserveAspectRatio="none" aria-hidden="true"><path d="M1 13 C 22 5, 40 15, 62 8 S 90 6, 99 11" /></svg></p>
  <p class="salon"><small>euh…</small><span>LE SALON,</span></p>
  <p class="gros">STOP</p>
  <p class="vote"><span>VOTING</span><span class="now">NOW!</span></p>
  <p class="clos">Les votes sont clos. {jury ? 'Place aux points du jury.' : 'Place aux points.'}</p>
  </div>
  <i class="barre" aria-hidden="true"></i>
</div>

<style>
  .stop { --feutre: color-mix(in oklab, var(--primary) 45%, #fff); pointer-events: none; position: absolute; inset: 0; z-index: 40; display: grid; place-content: center; justify-items: center; overflow: hidden; text-align: center;
    background: radial-gradient(ellipse at 50% 60%, color-mix(in oklab, var(--primary) 24%, var(--background)) 0, color-mix(in oklab, var(--primary) 7%, var(--background)) 45%, var(--background) 78%); }
  .texte { position: relative; display: grid; justify-items: center; }
  /* 1.43 : sur le fond animé : un panneau presque noir derrière les mots, le tour reste rose pour les lampes */
  .stop.fond { background: none; }
  .stop.fond::before { content: ''; position: absolute; inset: 14.5vh 16.5vw 13vh; border-radius: 6vh; background: radial-gradient(ellipse at 50% 60%, #2a0f20f2, #0e090df2 75%); filter: blur(0.4vh); }
  .stop.fond .texte { scale: 0.9; }
  .stop.fond .barre { background: #fff; opacity: 0.75; }
  @media (orientation: portrait) { .stop.fond::before { inset: 22vh 4vw; } }
  p { position: relative; margin: 0; line-height: 0.98; }
  .europe { font-size: min(9vh, 7vw); font-weight: 300; letter-spacing: 0.26em; }
  .europe span { display: inline-block; margin-right: -0.26em; animation: choc 0.5s calc(var(--e) + 0.3s) cubic-bezier(0.2, 0.9, 0.2, 1) both, pale 0.5s calc(var(--e) + 1.7s) both; }
  .europe svg { position: absolute; left: -6%; top: 0; width: 112%; height: 100%; animation: barrer 0.4s calc(var(--e) + 1.4s) cubic-bezier(0.6, 0, 0.2, 1) both; }
  .europe path { fill: none; stroke: var(--feutre); stroke-width: 1.2vh; stroke-linecap: round; vector-effect: non-scaling-stroke; }
  .salon { display: flex; align-items: baseline; gap: 0.3em; margin: 1.2vh 0 1.2vh; font-family: 'Permanent Marker', 'Segoe Print', 'Marker Felt', cursive; font-size: min(13vh, 10vw); font-weight: 400;
    color: var(--feutre); rotate: -4deg; }
  .salon span { animation: choc 0.5s calc(var(--e) + 2.6s) cubic-bezier(0.2, 0.9, 0.2, 1) both; }
  .salon small { font-size: 0.6em; animation: choc 0.5s calc(var(--e) + 1.95s) cubic-bezier(0.2, 0.9, 0.2, 1) both; }
  .gros { font-size: min(24vh, 19vw); font-weight: 800; letter-spacing: -0.03em; color: var(--primary); text-shadow: 0 0 0.35em color-mix(in oklab, var(--primary) 45%, transparent);
    animation: choc 0.5s calc(var(--e) + 3.4s) cubic-bezier(0.2, 0.9, 0.2, 1) both; }
  .vote { display: flex; gap: 0.28em; font-size: min(15vh, 11.5vw); font-weight: 800; letter-spacing: -0.02em; }
  .vote span { display: inline-block; animation: choc 0.5s calc(var(--e) + 4.1s) cubic-bezier(0.2, 0.9, 0.2, 1) both; }
  .vote .now { animation-delay: calc(var(--e) + 4.8s); }
  .clos { margin-top: 3.5vh; font-size: max(0.9rem, 3.4vh); font-weight: 300; color: var(--muted-foreground); animation: choc 0.5s calc(var(--e) + 6s) cubic-bezier(0.2, 0.9, 0.2, 1) both; }
  .onde { position: absolute; left: 50%; top: 50%; width: 46vh; height: 46vh; margin: -23vh; border: 3px solid var(--primary); border-radius: 50%; opacity: 0;
    animation: onde 3.4s calc(var(--e) + 3.4s) cubic-bezier(0.2, 0.6, 0.3, 1) infinite; }
  .onde.deux { animation-delay: calc(var(--e) + 5.1s); }
  .barre { position: absolute; bottom: 0; left: 0; width: 100%; height: 1vh; background: var(--primary); transform-origin: left; animation: barre var(--d) var(--e) linear both; }
  .pause .barre, .pause .onde { animation-play-state: paused; }
  .reduit :is(p, span, small, i, svg) { animation: none; }
  .reduit .europe span { opacity: 0.4; }
  @keyframes pale { to { opacity: 0.4; } }
  @keyframes barrer { from { clip-path: inset(-20% 100% -20% 0); } to { clip-path: inset(-20% -2% -20% 0); } }
  @keyframes choc { from { opacity: 0; transform: scale(1.7); } }
  @keyframes onde { 0% { opacity: 0; transform: scale(0.5); } 15% { opacity: 0.5; } 100% { opacity: 0; transform: scale(4.2); } }
  @keyframes barre { from { transform: scaleX(1); } to { transform: scaleX(0); } }
</style>
