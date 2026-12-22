<script>
  // 1.19 : la page Panini de l'écran du QR code (essai 2 validé par le propriétaire le 05/12/2026). L'écran actuel reste
  // jusqu'à la première arrivée, puis cette page le remplace : une case numérotée par invité attendu (silhouette et
  // prénom en pointillés), la carte de chacun collée dans sa case quand il arrive (le sachet la fait voler jusque-là).
  // Le QR des invités reste en bas à droite, au même endroit et à la même taille que pendant le sachet.
  // `gens` : les invités attendus (non écartés), dans l'ordre de la soirée ; `colles` : Set des ids dont la carte est
  // collée ; `pose` : ids qui viennent d'être collés (anneau doré) ; `bind:cases` : élément de chaque case, pour que
  // le sachet sache où faire voler la carte.
  import Logo from '$lib/Logo.svelte'
  let { gens = [], colles = new Set(), pose = [], titre = '', qr = null, soireeId, cases = $bindable({}), droite } = $props()

  let largeurEcran = $state(typeof innerWidth === 'number' ? innerWidth : 1600)
  let hauteurEcran = $state(typeof innerHeight === 'number' ? innerHeight : 900)
  let qrCasse = $state(false)
  const GAP = 0.025                        // espace entre les cases, en part de la hauteur de l'écran
  // la plus grande case possible pour faire tenir tout le monde à gauche du QR, sous l'en-tête
  const disposition = $derived.by(() => {
    const n = Math.max(1, gens.length)
    const qr = Math.min(hauteurEcran * 0.26, largeurEcran * 0.2) + Math.min(largeurEcran, hauteurEcran) * 0.06
    const W = largeurEcran * 0.94 - qr, H = hauteurEcran * 0.82, g = hauteurEcran * GAP
    let mieux = { cols: 1, l: 0 }
    for (let cols = 1; cols <= n; cols++) {
      const rangs = Math.ceil(n / cols)
      const l = Math.min((W - (cols - 1) * g) / cols, ((H - (rangs - 1) * g) / rangs) / 1.4)
      if (l > mieux.l) mieux = { cols, l }
    }
    return { cols: mieux.cols, l: Math.floor(Math.min(mieux.l, hauteurEcran * 0.36)), g }
  })
  const rot = (i) => ((i * 37) % 7 - 3) * 0.6
  const portrait = (g) => `/api/soirees/${soireeId}/invites/${g.id}/portrait`
  let sansPhoto = $state({})
  const initiale = (p) => (p || '?').trim().charAt(0).toUpperCase() || '?'
  const teinte = (p) => { let h = 0; for (const c of p || '') h = (h * 31 + c.charCodeAt(0)) % 360; return h }
</script>

<svelte:window bind:innerWidth={largeurEcran} bind:innerHeight={hauteurEcran} />

<div class="album" data-album>
  <header class="entete">
    <span class="logo"><Logo /></span>
    <div class="min-w-0">
      <h1>Album des invités</h1>
      <p>{titre}</p>
    </div>
    <div class="compte" data-compte><b>{colles.size} / {gens.length}</b>cartes collées</div>
    {#if droite}<div class="actions">{@render droite()}</div>{/if}
  </header>
  <div class="grille" style="grid-template-columns: repeat({disposition.cols}, {disposition.l}px); gap: {disposition.g}px; --l: {disposition.l}px">
    {#each gens as g, i (g.id)}
      {#if colles.has(g.id)}
        <div class="case pleine" class:pose={pose.includes(g.id)} data-case={g.id} data-r={rot(i)} bind:this={cases[g.id]} style="--r: {rot(i)}deg">
          <div class="mini" class:jury={g.jury} style="--teinte: {teinte(g.prenom)}; --d: {(i * 0.7) % 5}s">
            <div class="ph">
              {#if !sansPhoto[g.id]}<img src={portrait(g)} alt="" onerror={() => (sansPhoto[g.id] = true)} />{/if}
              {#if sansPhoto[g.id]}<span class="initiale">{initiale(g.prenom)}</span>{/if}
            </div>
            <span class="num-mini">{i + 1}</span>
            <div class="bande-nom"><b>{g.prenom}</b><span>{g.jury ? 'Jury' : 'Public'}</span></div>
          </div>
        </div>
      {:else}
        <div class="case vide" data-case={g.id} data-r={rot(i)} bind:this={cases[g.id]}>
          <span class="num">{i + 1}</span>
          <svg viewBox="0 0 100 120" aria-hidden="true"><circle cx="50" cy="40" r="24" fill="#5a4628" /><path d="M8 120c0-34 18-52 42-52s42 18 42 52z" fill="#5a4628" /></svg>
          <span class="nom">{g.prenom}</span>
        </div>
      {/if}
    {/each}
  </div>
  {#if qr && !qrCasse}
    <div class="qr-album"><img src={qr} alt="QR code des invités (album)" onerror={() => (qrCasse = true)} /><span>Scanne pour noter</span></div>
  {/if}
</div>

<style>
  .album { position: fixed; inset: 0; z-index: 35; overflow: hidden; color: #2b2117; background:
      radial-gradient(circle at 20% 15%, rgba(255,255,255,.55), transparent 40%),
      radial-gradient(rgba(140,110,70,.08) 1px, transparent 1.2px) 0 0 / 14px 14px,
      linear-gradient(170deg, #f6eedb, #ecdfc2); }
  .entete { position: absolute; left: 0; right: 0; top: 0; height: 13vh; display: flex; align-items: center; gap: 2.5vw; padding: 0 3vw;
    background: linear-gradient(100deg, #24206b, #4d2a8a 45%, #c23c86); color: #fff; box-shadow: 0 .7vh 0 #f2c94c, 0 1.1vh 2vh rgba(0,0,0,.18); }
  .logo { font-size: 8.5vh; line-height: 1; flex-shrink: 0; }
  .entete h1 { font-size: 4.9vh; font-weight: 900; line-height: 1; }
  .entete p { font-size: 2vh; opacity: .85; margin-top: .7vh; font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .compte { margin-left: auto; text-align: right; font-size: 2vh; font-weight: 700; flex-shrink: 0; }
  .compte b { display: block; font-size: 5.1vh; line-height: 1; }
  .actions { display: flex; gap: .5rem; align-items: center; flex-shrink: 0; }
  .grille { position: absolute; left: 3vw; top: 17vh; display: grid; align-content: start; }
  .case { position: relative; width: var(--l); height: calc(var(--l) * 1.4); border-radius: calc(var(--l) * .045); }
  .vide { border: max(2px, calc(var(--l) * .013)) dashed rgba(90,70,40,.35); background: rgba(255,255,255,.35);
    display: flex; flex-direction: column; align-items: center; justify-content: center; gap: calc(var(--l) * .04); }
  .vide .num { position: absolute; left: calc(var(--l) * .05); top: calc(var(--l) * .03); font-size: calc(var(--l) * .1); font-weight: 900; color: rgba(90,70,40,.5); }
  .vide svg { width: 46%; opacity: .22; }
  .vide .nom { font-size: calc(var(--l) * .077); font-weight: 800; letter-spacing: .06em; text-transform: uppercase; color: rgba(90,70,40,.55); max-width: 92%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .pleine { box-shadow: 0 .7vh 1.6vh rgba(60,40,10,.3); transform: rotate(var(--r)); }
  .pose::before { content: ''; position: absolute; inset: calc(var(--l) * -.06); border-radius: calc(var(--l) * .07); border: calc(var(--l) * .018) solid #f2c94c;
    animation: anneau 1s ease-out both; pointer-events: none; }
  @keyframes anneau { 0% { opacity: 1; transform: scale(.92) } 100% { opacity: 0; transform: scale(1.25) } }
  .mini { --cadre: conic-gradient(from 210deg, #fff, #c9ced6, #8c939e, #eef1f5, #a9b0ba, #f7f8fa, #fff); --pastille: linear-gradient(135deg,#f3f5f8,#a9b0ba); --encre: #1b2028;
    position: absolute; inset: 0; border-radius: inherit; padding: calc(var(--l) * .018); background: var(--cadre); overflow: hidden; }
  .mini.jury { --cadre: conic-gradient(from 210deg, #fff4bf, #e9bb4c, #a8721b, #ffe28f, #c58f2b, #fff0b0, #fff4bf); --pastille: linear-gradient(135deg,#ffe28f,#c58f2b); --encre: #2c1d04; }
  .ph { position: absolute; inset: calc(var(--l) * .018); border-radius: calc(var(--l) * .032); overflow: hidden; background: #2a2f47; }
  .ph img { width: 100%; height: 100%; object-fit: cover; display: block; }
  .initiale { position: absolute; inset: 0; display: grid; place-items: center; font-size: calc(var(--l) * .5); font-weight: 200; color: #fff;
    background: radial-gradient(circle at 50% 35%, hsl(var(--teinte) 50% 52%), hsl(var(--teinte) 50% 28%)); }
  .bande-nom { position: absolute; left: calc(var(--l) * .018); right: calc(var(--l) * .018); bottom: calc(var(--l) * .018); padding: calc(var(--l) * .12) calc(var(--l) * .03) calc(var(--l) * .035);
    border-radius: 0 0 calc(var(--l) * .032) calc(var(--l) * .032); text-align: center; background: linear-gradient(transparent, rgba(8,6,16,.9) 55%); }
  .bande-nom b { display: block; font-size: calc(var(--l) * .15); color: #fff; font-weight: 900; line-height: 1.05; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .bande-nom span { display: inline-block; margin-top: calc(var(--l) * .02); padding: calc(var(--l) * .008) calc(var(--l) * .04); border-radius: 999px;
    font-size: calc(var(--l) * .072); font-weight: 900; color: var(--encre); background: var(--pastille); }
  .num-mini { position: absolute; top: calc(var(--l) * .036); left: calc(var(--l) * .04); font-size: calc(var(--l) * .09); font-weight: 900; color: #fff; text-shadow: 0 1px 3px rgba(0,0,0,.7); }
  .mini::after { content: ''; position: absolute; inset: 0; border-radius: inherit; pointer-events: none; background-size: 300% 100%;
    background-image: linear-gradient(112deg, transparent 35%, rgba(255,255,255,.55) 47%, transparent 60%); mix-blend-mode: overlay; animation: brille 6s ease-in-out infinite; animation-delay: var(--d, 0s); }
  @keyframes brille { 0%, 70% { background-position: 130% 0 } 100% { background-position: -30% 0 } }
  /* même place et même taille que le QR pendant le sachet (lib/Sachet.svelte) */
  .qr-album { position: absolute; right: 3vmin; bottom: 3vmin; width: min(26vh, 20vw); padding: calc(min(26vh, 20vw) * 0.07); border-radius: 1.4vmin; background: #fff;
    display: flex; flex-direction: column; align-items: center; gap: 0.6vh; box-shadow: 0 1vh 3vh rgba(0, 0, 0, 0.25); }
  .qr-album img { display: block; width: 100%; height: auto; image-rendering: pixelated; }
  .qr-album span { font-size: clamp(0.7rem, 2vh, 1.1rem); font-weight: 700; color: #120f22; }
  @media (prefers-reduced-motion: reduce) { .mini::after, .pose::before { animation: none; } }
</style>
