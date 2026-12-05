<script>
  // 1.16 : l'ouverture du sachet, sur l'écran du QR code quand des invités arrivent (et dans Réglages › Sons pour
  // l'essayer). 1.16.1 : même durée que la vidéo de référence (13 s) et même découpage :
  //   0 – 3 s     le carrousel de sachets au « 12 » file, ralentit et s'arrête
  //   3 – 4 s     le sachet du milieu s'avance, brille par le haut et se déchire
  //   4 – 6,5 s   les cartes jaillissent côté dos, dans des rayons, et pivotent doucement
  //   6,5 – 7 s   elles se retournent sur la face (photo, prénom, Jury ou Public)
  //   7 – 10 s    elles tiennent, un reflet holographique passe deux fois
  //   10 – 11 s   éclat de lumière, les cartes s'effacent
  //   11 – 13 s   écran de fin : « Bienvenue … », le titre de la soirée, le 12
  // 1.16.1 : carte or pour le jury, argent pour le public (cadre, fond et dos).
  // 1.17 : `qr` (adresse du QR code des invités) : affiché en bas à droite pendant toute l'animation, HORS de l'élément
  // animé (aucune animation, opacité ni transformation sur lui) pour qu'on puisse le scanner ; cartes et écran de fin
  // laissent ce coin libre.
  // Plusieurs arrivées : un seul sachet, cartes en éventail (6 par rang, deux rangs au plus).
  // Seulement des transformations et de l'opacité, une seule couche de flou (recopie AirPlay). Mouvements réduits :
  // cartes et écran de fin en fondu, sans carrousel.
  // cartes : [{ id, prenom, jury, portrait }] (portrait : adresse de la photo, ou null ; 404 → l'initiale).
  import { onMount, onDestroy } from 'svelte'
  import Logo from '$lib/Logo.svelte'
  import * as sons from '$lib/sons.js'
  let { cartes = [], titre = '', qr = null, onfini = () => {}, forcerSon = false } = $props()

  const DUREE = 13000                      // la vidéo de référence dure 13,05 s
  const DECALAGE = 90                      // ms entre deux cartes d'un même sachet
  const PAR_RANG = 6
  let photos = $state({})                  // id → true (chargée) / false (pas de photo)
  let qrCasse = $state(false)              // QR introuvable (adresse des invités pas connue) : pas de cadre blanc vide
  let minuterie

  const n = $derived(Math.max(1, cartes.length))
  const colonnes = $derived(Math.min(PAR_RANG, n))
  const rangs = $derived(Math.ceil(n / PAR_RANG))
  // largeur d'une carte : la hauteur de l'écran d'abord, puis la largeur partagée entre les colonnes
  const utile = $derived(qr ? 54 : 84)     // vw disponibles : le QR prend le coin bas droit (et son pendant à gauche)
  const largeur = $derived(rangs > 1 ? `min(19vh, ${utile / colonnes}vw)` : `min(${n === 1 ? 40 : 30}vh, ${utile / colonnes}vw)`)
  const bienvenue = $derived(
    cartes.length <= 1 ? `Bienvenue ${cartes[0]?.prenom ?? ''}`
      : `Bienvenue ${cartes.slice(0, -1).map((c) => c.prenom).join(', ')} et ${cartes.at(-1).prenom}`)

  function initiale(p) { return (p || '?').trim().charAt(0).toUpperCase() || '?' }
  function teinte(p) { let h = 0; for (const c of p || '') h = (h * 31 + c.charCodeAt(0)) % 360; return h }

  onMount(() => {
    sons.jouer('ouverture', forcerSon ? { force: true } : {})
    minuterie = setTimeout(() => onfini(), DUREE + DECALAGE * (n - 1))
  })
  onDestroy(() => clearTimeout(minuterie))
</script>

<div class="voile" class:avec-qr={qr} role="status" aria-live="polite" aria-label={bienvenue}
     data-sachet style="--largeur: {largeur}">
  <div class="rayons" aria-hidden="true"></div>

  <!-- le carrousel : quatre sachets autour de celui qui va s'ouvrir -->
  <div class="carrousel" aria-hidden="true">
    {#each [-2, -1, 1, 2] as k (k)}
      <div class="sachet cote" style="--k: {k}"><div class="alu"><span class="logo"><Logo /></span></div></div>
    {/each}
  </div>

  <!-- le sachet qui s'ouvre : la bande du haut part, le corps descend -->
  <div class="sachet principal" aria-hidden="true">
    <div class="alu corps"><span class="logo"><Logo /></span><span class="marque">Douze points</span></div>
    <div class="alu bande"></div>
    <div class="lueur"></div>
  </div>

  <div class="cartes" style="grid-template-columns: repeat({colonnes}, var(--largeur))">
    {#each cartes as c, i (c.id)}
      <!-- .carte porte l'opacité et la montée, .tourne le retournement : une opacité sur l'élément en 3D l'aplatit -->
      <div class="carte" class:jury={c.jury} style="--i: {i}; --teinte: {teinte(c.prenom)}" data-carte={c.prenom}
           data-role={c.jury ? 'jury' : 'public'}>
        <div class="tourne">
          <div class="dos" aria-hidden="true"><span class="logo"><Logo /></span></div>
          <div class="face">
            <div class="photo">
              {#if c.portrait && photos[c.id] !== false}
                <img src={c.portrait} alt="" class:vue={photos[c.id] === true}
                     onload={() => (photos[c.id] = true)} onerror={() => (photos[c.id] = false)} />
              {/if}
              {#if photos[c.id] !== true}<span class="initiale">{initiale(c.prenom)}</span>{/if}
            </div>
            <p class="prenom">{c.prenom}</p>
            <p class="pastille">{c.jury ? 'Jury' : 'Public'}</p>
            <span class="reflet" aria-hidden="true"></span>
          </div>
        </div>
      </div>
    {/each}
  </div>
  <div class="eclat" aria-hidden="true"></div>

  <!-- l'écran de fin -->
  <div class="fin" data-fin>
    <div class="vagues" aria-hidden="true"></div>
    <p class="bienvenue">{bienvenue}</p>
    {#if titre}<p class="titre">{titre}</p>{/if}
    <span class="logo-fin" aria-hidden="true"><Logo /></span>
  </div>
</div>
{#if qr && !qrCasse}
  <!-- 1.17 : frère du voile, jamais dedans : rien ne l'anime, il reste net et immobile pour être scanné -->
  <div class="qr-arrivee" data-qr-arrivee>
    <img src={qr} alt="QR code des invités, pendant l'arrivée" onerror={() => (qrCasse = true)} />
    <span>Scanne pour noter</span>
  </div>
{/if}

<style>
  .voile {
    --t: 13s;
    /* argent : le public */
    --cadre: conic-gradient(from 210deg, #ffffff, #c9ced6, #8c939e, #eef1f5, #a9b0ba, #f7f8fa, #ffffff);
    --fond: linear-gradient(170deg, #f4f6f9, #d8dde5 50%, #eef1f5);
    --dos: linear-gradient(160deg, #2e333a, #8f97a3 48%, #2a2e35);
    --encre: #1b2028;
    --pastille: linear-gradient(135deg, #eef1f5, #a9b0ba);
    --halo: rgba(220, 226, 236, 0.45);
    position: fixed; inset: 0; z-index: 45; overflow: hidden;
    display: grid; place-items: center;
    background: radial-gradient(ellipse at 50% 55%, #1d1a3f 0%, #120f22 55%, #0b0913 100%);
    perspective: 1400px;
    animation: voile var(--t) linear both;
  }
  .rayons {
    position: absolute; inset: -50%;
    background: repeating-conic-gradient(from 0deg at 50% 50%,
      rgba(229, 85, 159, 0.22) 0deg 2deg, transparent 2deg 9deg, rgba(122, 162, 227, 0.2) 9deg 10.5deg, transparent 10.5deg 17deg);
    mask-image: radial-gradient(circle at 50% 50%, transparent 8%, #000 30%, transparent 70%);
    animation: rayons var(--t) linear both;
  }

  /* ---------------------------------------------------------------- les sachets */
  .sachet { position: absolute; width: calc(var(--largeur) * 1.05); aspect-ratio: 5 / 7.4; transform-style: preserve-3d; }
  .alu {
    position: absolute; inset: 0; border-radius: 4% / 3%;
    background:
      linear-gradient(115deg, transparent 20%, rgba(255, 255, 255, 0.7) 32%, transparent 44%),
      linear-gradient(160deg, rgba(255, 120, 200, 0.28), rgba(120, 200, 255, 0.28) 35%, rgba(180, 255, 200, 0.22) 60%, rgba(255, 200, 120, 0.25)),
      linear-gradient(100deg, #b9bec6, #eef0f3 18%, #a7aeb8 34%, #f3f4f6 50%, #9fa6b0 66%, #e9ebee 82%, #b4bac2);
    box-shadow: 0 1.5vh 4vh rgba(0, 0, 0, 0.45);
    display: grid; place-items: center; align-content: center; gap: 4%;
    overflow: hidden;
  }
  /* les bords sertis du haut et du bas */
  .alu::before, .alu::after {
    content: ''; position: absolute; left: 0; right: 0; height: 6%;
    background: repeating-linear-gradient(90deg, rgba(0, 0, 0, 0.16) 0 2px, rgba(255, 255, 255, 0.35) 2px 5px);
  }
  .alu::before { top: 0; }
  .alu::after { bottom: 0; }
  .logo { font-size: calc(var(--largeur) * 0.42); line-height: 1; filter: drop-shadow(0 0 0.6vh rgba(229, 85, 159, 0.6)); }
  .sachet .logo :global(g) { stroke: #2b1b3d; }
  .marque { font-size: calc(var(--largeur) * 0.09); font-weight: 700; letter-spacing: 0.02em; color: #2b1b3d; }

  .carrousel { position: absolute; display: grid; place-items: center; transform-style: preserve-3d; animation: carrousel var(--t) both; }
  .cote {
    transform: translateX(calc(var(--k) * var(--largeur) * 1.25)) translateZ(-120px) rotateY(calc(var(--k) * -18deg)) scale(0.82);
    opacity: 0.85;
  }
  .principal { animation: principal var(--t) both; }
  .principal .corps { animation: corps var(--t) both; }
  .principal .alu { box-shadow: none; }
  .bande {
    inset: 0 0 auto 0; height: 18%;
    clip-path: polygon(0 0, 100% 0, 100% 80%, 94% 100%, 88% 80%, 82% 100%, 76% 80%, 70% 100%, 64% 80%, 58% 100%, 52% 80%,
                       46% 100%, 40% 80%, 34% 100%, 28% 80%, 22% 100%, 16% 80%, 10% 100%, 4% 80%, 0 100%);
    border-radius: 4% 4% 0 0 / 15% 15% 0 0;
    transform-origin: 85% 100%;
    animation: bande var(--t) both;
  }
  .lueur {
    position: absolute; left: -20%; right: -20%; top: -10%; height: 40%;
    background: radial-gradient(ellipse at 50% 60%, rgba(255, 255, 255, 0.95), rgba(255, 180, 230, 0.5) 35%, transparent 70%);
    filter: blur(1.2vh);                   /* la seule couche floue */
    opacity: 0; animation: lueur var(--t) both;
  }

  /* ---------------------------------------------------------------- les cartes */
  .cartes { position: relative; display: grid; gap: 2vh 1.6vw; justify-content: center; transform-style: preserve-3d; }
  .carte {
    position: relative; width: var(--largeur); aspect-ratio: 5 / 7; perspective: 1200px;
    animation: carte var(--t) both; animation-delay: calc(var(--i) * 90ms);
  }
  /* or : le jury */
  .carte.jury {
    --cadre: conic-gradient(from 210deg, #fff4bf, #e9bb4c, #a8721b, #ffe28f, #c58f2b, #fff0b0, #fff4bf);
    --fond: linear-gradient(170deg, #fdf5dc, #efd796 50%, #fbeec6);
    --dos: linear-gradient(160deg, #4a3109, #c9922e 48%, #3e2807);
    --encre: #2c1d04;
    --pastille: linear-gradient(135deg, #ffe28f, #c58f2b);
    --halo: rgba(255, 210, 110, 0.5);
  }
  .tourne {
    position: absolute; inset: 0; transform-style: preserve-3d;
    animation: tourne var(--t) both; animation-delay: calc(var(--i) * 90ms);
  }
  .dos, .face {
    position: absolute; inset: 0; border-radius: 6% / 4.3%; backface-visibility: hidden; -webkit-backface-visibility: hidden;
    padding: 4%;
    background: var(--cadre);
    box-shadow: 0 2vh 5vh rgba(0, 0, 0, 0.5), 0 0 3.5vh var(--halo);
  }
  .dos { transform: rotateY(180deg); display: grid; place-items: center; }
  .dos::before {
    content: ''; position: absolute; inset: 4%; border-radius: 4.5% / 3.2%;
    background: repeating-linear-gradient(135deg, rgba(255, 255, 255, 0.07) 0 1vh, transparent 1vh 2.2vh), var(--dos);
  }
  .dos .logo { position: relative; }
  .face { display: flex; flex-direction: column; align-items: center; overflow: hidden; }
  .face::before { content: ''; position: absolute; inset: 4%; border-radius: 4.5% / 3.2%; background: var(--fond); }
  .photo {
    position: relative; margin-top: 7%; width: 74%; aspect-ratio: 1; border-radius: 50%; overflow: hidden;
    display: grid; place-items: center;
    background: hsl(var(--teinte) 45% 40%);
    box-shadow: 0 0 0 0.5vh rgba(255, 255, 255, 0.85), 0 0.8vh 2vh rgba(0, 0, 0, 0.25);
  }
  .photo img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; opacity: 0; transition: opacity 0.2s; }
  .photo img.vue { opacity: 1; }
  .initiale { font-size: calc(var(--largeur) * 0.36); font-weight: 300; color: #fff; line-height: 1; }
  .prenom {
    position: relative; margin-top: 7%; max-width: 92%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
    font-size: calc(var(--largeur) * 0.13); font-weight: 800; color: var(--encre); line-height: 1.1;
  }
  .pastille {
    position: relative; margin-top: 4%; padding: 0.25em 0.9em; border-radius: 999px;
    font-size: calc(var(--largeur) * 0.075); font-weight: 800; color: var(--encre); background: var(--pastille);
    box-shadow: inset 0 0 0 1px rgba(0, 0, 0, 0.15);
  }
  .reflet {
    position: absolute; inset: 0; pointer-events: none; mix-blend-mode: overlay;
    background: linear-gradient(115deg, transparent 30%, rgba(255, 255, 255, 0.8) 45%, rgba(255, 140, 220, 0.4) 52%, transparent 65%);
    background-size: 250% 100%; animation: reflet var(--t) both;
  }
  .eclat {
    position: absolute; width: 140vmax; aspect-ratio: 1; pointer-events: none;
    background: repeating-conic-gradient(rgba(255, 255, 255, 0.55) 0deg 1.2deg, transparent 1.2deg 7deg);
    mask-image: radial-gradient(circle, #000 0%, transparent 55%);
    opacity: 0; animation: eclat var(--t) both;
  }

  /* ---------------------------------------------------------------- l'écran de fin */
  .fin {
    position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center;
    gap: 2.5vh; text-align: center; padding: 0 6vw; opacity: 0; animation: fin var(--t) both;
  }
  .vagues {
    position: absolute; inset: -20%;
    background:
      radial-gradient(60% 40% at 20% 30%, rgba(201, 146, 46, 0.55), transparent 70%),
      radial-gradient(55% 45% at 80% 70%, rgba(229, 85, 159, 0.6), transparent 70%),
      repeating-radial-gradient(circle at 10% 110%, rgba(255, 255, 255, 0.06) 0 2vh, transparent 2vh 5vh),
      linear-gradient(120deg, #1d3b34, #3a1f5c 45%, #6a1f4f);
    animation: vagues var(--t) linear both;
  }
  .bienvenue { position: relative; font-size: clamp(1.4rem, 6vh, 4.5rem); font-weight: 800; color: #fff; line-height: 1.1; }
  .titre { position: relative; font-size: clamp(1rem, 3.4vh, 2.2rem); font-weight: 500; color: rgba(255, 255, 255, 0.85); }
  .avec-qr .fin { padding: 0 calc(min(26vh, 20vw) + 8vmin); }
  .qr-arrivee {
    position: fixed; right: 3vmin; bottom: 3vmin; z-index: 46; width: min(26vh, 20vw);
    padding: calc(min(26vh, 20vw) * 0.07); border-radius: 1.4vmin; background: #fff;
    display: flex; flex-direction: column; align-items: center; gap: 0.6vh;
    box-shadow: 0 1vh 3vh rgba(0, 0, 0, 0.45);
  }
  .qr-arrivee img { display: block; width: 100%; height: auto; image-rendering: pixelated; }
  .qr-arrivee span { font-size: clamp(0.7rem, 2vh, 1.1rem); font-weight: 700; color: #120f22; }
  .logo-fin { position: relative; font-size: 16vh; line-height: 1; filter: drop-shadow(0 0 1.5vh rgba(229, 85, 159, 0.7)); }

  /* ---------------------------------------------------------------- le temps (13 s : 1 % = 130 ms) */
  @keyframes voile { 0% { opacity: 0; } 2% { opacity: 1; } 98% { opacity: 1; } 100% { opacity: 0; } }
  @keyframes rayons {
    0% { transform: rotate(0deg) scale(1.2); opacity: 0.8; }
    30% { transform: rotate(30deg) scale(1.15); opacity: 0.8; }
    33% { opacity: 1; transform: rotate(36deg) scale(1.3); }
    84% { opacity: 0.9; }
    86%, 100% { transform: rotate(70deg) scale(1); opacity: 0; }
  }
  @keyframes carrousel {
    0% { transform: translateX(260vw); animation-timing-function: cubic-bezier(0.1, 0.6, 0.25, 1); }
    21% { transform: translateX(0); opacity: 1; }
    24% { transform: translateX(0); opacity: 1; }
    28%, 100% { transform: translateX(0) scale(0.9); opacity: 0; }
  }
  @keyframes principal {
    0% { transform: translateX(260vw); animation-timing-function: cubic-bezier(0.1, 0.6, 0.25, 1); }
    21% { transform: translateX(0) scale(1); }
    23% { transform: translateX(0) scale(1); }
    27% { transform: translateZ(80px) scale(1.12); }
    31% { transform: translateZ(80px) scale(1.12); }
    38%, 100% { transform: translateY(20vh) translateZ(80px) scale(1.12); }
  }
  @keyframes corps { 0%, 31% { opacity: 1; } 36%, 100% { opacity: 0; } }
  @keyframes bande {
    0%, 27% { transform: none; opacity: 1; }
    29.5% { transform: translate(15%, -60%) rotate(14deg); opacity: 1; }
    33%, 100% { transform: translate(40%, -220%) rotate(30deg); opacity: 0; }
  }
  @keyframes lueur { 0%, 24% { opacity: 0; } 27% { opacity: 0.8; } 30% { opacity: 1; } 36% { opacity: 0.4; } 40%, 100% { opacity: 0; } }
  @keyframes carte {
    0%, 30% { opacity: 0; transform: translateY(18vh) scale(0.5); }
    31% { opacity: 1; }
    35% { opacity: 1; transform: translateY(0) scale(1); animation-timing-function: ease-out; }
    76% { opacity: 1; transform: scale(1); }
    79% { opacity: 1; transform: scale(1.08); }
    84%, 100% { opacity: 0; transform: scale(1.25); }
  }
  @keyframes tourne {
    0%, 35% { transform: rotateY(180deg) rotateX(0deg); }
    42% { transform: rotateY(160deg) rotateX(4deg); }
    47% { transform: rotateY(200deg) rotateX(-3deg); }
    50% { transform: rotateY(180deg); animation-timing-function: cubic-bezier(0.5, 0, 0.2, 1); }
    54% { transform: rotateY(0deg); }
    62% { transform: rotateY(-7deg) rotateX(2deg); }
    70% { transform: rotateY(6deg) rotateX(-2deg); }
    76%, 100% { transform: rotateY(0deg); }
  }
  @keyframes reflet {
    0%, 55% { background-position: 120% 0; }
    63% { background-position: -40% 0; }
    64% { background-position: 120% 0; }
    72%, 100% { background-position: -40% 0; }
  }
  @keyframes eclat {
    0%, 75% { opacity: 0; transform: scale(0.4) rotate(0deg); }
    78% { opacity: 1; }
    86%, 100% { opacity: 0; transform: scale(1.4) rotate(14deg); }
  }
  @keyframes fin { 0%, 83% { opacity: 0; transform: scale(1.04); } 86%, 100% { opacity: 1; transform: scale(1); } }
  @keyframes vagues { 0%, 83% { transform: translateX(0) rotate(0deg); } 100% { transform: translateX(-4%) rotate(3deg); } }

  @media (prefers-reduced-motion: reduce) {
    .carrousel, .principal, .eclat, .rayons { display: none; }
    .carte { animation: fondu var(--t) both; }
    .dos { display: none; }
    .tourne { animation: none; transform: none; }
    @keyframes fondu { 0% { opacity: 0; } 5%, 80% { opacity: 1; } 84%, 100% { opacity: 0; } }
  }
</style>
