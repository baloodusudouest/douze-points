<script>
  // Le mode d'emploi sur la télé. 1.48 (vidéo validée par le propriétaire le 25/12/2026) : trois cœurs, « Note », « Range »,
  // « Envoie », à la place des deux téléphones animés (1.9) ; le détail est de toute façon sur le téléphone de chacun.
  import Trame from './Trame.svelte'
  import { COEUR_SVG } from './coeurs.js'
  let { presents = 0, attendus = 0, leger = false } = $props()
  const ETAPES = [['Note', 'chaque chanson sur 20, avec un mot si tu veux.', '14', '#ff2f86'], ['Range', 'tes chansons : la première reçoit 12, puis 10, 8, 7…', '12', '#ffc93c'],
    ['Envoie', 'ton classement avant la fin du vote.', '✓', '#3cd7d0']]
</script>

<div class="mode" role="region" aria-label="Mode d'emploi">
  <Trame cle="mode-emploi" {leger} nom="mode-emploi" />
  <div class="bloc" data-trou>
    <h1 class="titre-tele">{attendus && presents >= attendus ? 'Comment ça marche' : 'Comment noter'}</h1>
    <ol>
      {#each ETAPES as [titre, aide, signe, couleur], i (titre)}
        <li style="--d: {0.3 + i * 0.9}s">
          <svg viewBox="0 0 100 100" aria-hidden="true"><path d={COEUR_SVG} fill={couleur} /><text x="50" y="61" text-anchor="middle">{signe}</text></svg>
          <p class="titre-tele etape">{titre}</p>
          <p class="aide">{aide}</p>
        </li>
      {/each}
    </ol>
  </div>
</div>

<style>
  .mode { position: fixed; inset: 0; z-index: 40; display: grid; place-items: center; background: #0b0a09; }
  .bloc { position: relative; width: 84vw; text-align: center; }
  h1 { font-size: clamp(1.6rem, 9.6vh, 7rem); }
  ol { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 2.4vw; margin-top: 4.5vh; }
  li { animation: venir 0.6s var(--d) cubic-bezier(0.2, 0.8, 0.2, 1) both; }
  svg { display: block; width: min(24vh, 17vw); margin: 0 auto; overflow: visible; }
  text { font-family: Gloock, Georgia, serif; font-size: 36px; fill: #1a1210; }
  .etape { margin-top: 1.6vh; font-size: clamp(1.1rem, 6.6vh, 4.6rem); }
  .aide { margin: 1.2vh auto 0; max-width: 22em; font-size: clamp(0.85rem, 3.1vh, 2.1rem); line-height: 1.4; color: #e4d8d1; }
  @keyframes venir { from { opacity: 0; transform: translateY(3vh) scale(0.9); } }
  @media (orientation: portrait) { ol { grid-template-columns: 1fr; } }
  @media (prefers-reduced-motion: reduce) { li { animation: none; } }
</style>
