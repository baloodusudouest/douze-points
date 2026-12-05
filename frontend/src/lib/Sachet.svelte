<script>
  // 1.16 : l'ouverture du sachet, sur l'écran du QR code quand des invités arrivent (et dans Réglages › Sons pour
  // l'essayer). En 4 s : un carrousel de sachets métallisés au « 12 » file et s'arrête (0 – 0,8 s), le sachet du
  // milieu s'avance et se déchire (0,8 – 1,7 s), les cartes en sortent (1,7 – 2,5 s) et se retournent du dos à la
  // face (2,5 – 3,1 s), éclat de lumière, la carte tient, puis tout s'efface (3,7 – 4 s).
  // Plusieurs arrivées dans la même lecture : un seul sachet, les cartes en éventail (6 par rang, deux rangs au plus).
  // Seulement des transformations et de l'opacité, une seule couche de flou (recopie AirPlay). Mouvements réduits :
  // les cartes apparaissent en fondu, sans carrousel.
  // cartes : [{ id, prenom, jury, portrait }] (portrait : adresse de la photo, ou null ; 404 → l'initiale).
  import { onMount, onDestroy } from 'svelte'
  import Logo from '$lib/Logo.svelte'
  import * as sons from '$lib/sons.js'
  let { cartes = [], onfini = () => {}, forcerSon = false } = $props()

  const DUREE = 4000
  const DECALAGE = 70                      // ms entre deux cartes d'un même sachet
  const PAR_RANG = 6
  let photos = $state({})                  // id → true (chargée) / false (pas de photo)
  let minuterie

  const n = $derived(Math.max(1, cartes.length))
  const colonnes = $derived(Math.min(PAR_RANG, n))
  const rangs = $derived(Math.ceil(n / PAR_RANG))
  // largeur d'une carte : la hauteur de l'écran d'abord, puis la largeur partagée entre les colonnes
  const largeur = $derived(rangs > 1 ? `min(19vh, ${84 / colonnes}vw)` : `min(${n === 1 ? 40 : 30}vh, ${84 / colonnes}vw)`)

  function initiale(p) { return (p || '?').trim().charAt(0).toUpperCase() || '?' }
  function teinte(p) { let h = 0; for (const c of p || '') h = (h * 31 + c.charCodeAt(0)) % 360; return h }

  onMount(() => {
    sons.jouer('ouverture', forcerSon ? { force: true } : {})
    minuterie = setTimeout(() => onfini(), DUREE + DECALAGE * (n - 1))
  })
  onDestroy(() => clearTimeout(minuterie))
</script>

<div class="voile" role="status" aria-live="polite" aria-label={`Arrivée : ${cartes.map((c) => c.prenom).join(', ')}`}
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
      <!-- .carte porte l'opacité et la montée, .tourne le retournement : une opacité sur l'élément en 3D l'aplatit
           (le dos ne se voyait pas, la face apparaissait à l'envers) -->
      <div class="carte" style="--i: {i}; --teinte: {teinte(c.prenom)}" data-carte={c.prenom}>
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
          <p class="pastille" class:jury={c.jury}>{c.jury ? 'Jury' : 'Public'}</p>
          <span class="reflet" aria-hidden="true"></span>
        </div>
       </div>
      </div>
    {/each}
  </div>
  <div class="eclat" aria-hidden="true"></div>
</div>

<style>
  .voile {
    --jury: #7aa2e3;
    --t: 4s;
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
    animation: carte var(--t) both; animation-delay: calc(var(--i) * 70ms);
  }
  .tourne {
    position: absolute; inset: 0; transform-style: preserve-3d;
    animation: tourne var(--t) both; animation-delay: calc(var(--i) * 70ms);
  }
  .dos, .face {
    position: absolute; inset: 0; border-radius: 6% / 4.3%; backface-visibility: hidden; -webkit-backface-visibility: hidden;
    padding: 4%;
    background: conic-gradient(from 210deg, #ff6fb5, #ffd36f, #8cff9e, #6fd8ff, #a78bff, #ff6fb5);
    box-shadow: 0 2vh 5vh rgba(0, 0, 0, 0.5), 0 0 3vh rgba(229, 85, 159, 0.35);
  }
  .dos { transform: rotateY(180deg); display: grid; place-items: center; }
  .dos::before {
    content: ''; position: absolute; inset: 4%; border-radius: 4.5% / 3.2%;
    background: repeating-linear-gradient(135deg, rgba(255, 255, 255, 0.05) 0 1vh, transparent 1vh 2.2vh),
                linear-gradient(160deg, #2c8a6a, #2a3f8f 45%, #8a2a78);
  }
  .dos .logo { position: relative; }
  .face { display: flex; flex-direction: column; align-items: center; overflow: hidden; }
  .face::before {
    content: ''; position: absolute; inset: 4%; border-radius: 4.5% / 3.2%;
    background: linear-gradient(170deg, #e9e4f2, #cfd6ec 45%, #f1e3ef);
  }
  .photo {
    position: relative; margin-top: 7%; width: 74%; aspect-ratio: 1; border-radius: 50%; overflow: hidden;
    display: grid; place-items: center;
    background: hsl(var(--teinte) 55% 42%);
    box-shadow: 0 0 0 0.5vh rgba(255, 255, 255, 0.8), 0 0.8vh 2vh rgba(0, 0, 0, 0.25);
  }
  .photo img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; opacity: 0; transition: opacity 0.2s; }
  .photo img.vue { opacity: 1; }
  .initiale { font-size: calc(var(--largeur) * 0.36); font-weight: 300; color: #fff; line-height: 1; }
  .prenom {
    position: relative; margin-top: 7%; max-width: 92%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
    font-size: calc(var(--largeur) * 0.13); font-weight: 800; color: #1c1530; line-height: 1.1;
  }
  .pastille {
    position: relative; margin-top: 4%; padding: 0.25em 0.9em; border-radius: 999px;
    font-size: calc(var(--largeur) * 0.075); font-weight: 700; color: #fff; background: var(--app);
  }
  .pastille.jury { background: var(--jury); color: #0f1a30; }
  .reflet {
    position: absolute; inset: 0; pointer-events: none; mix-blend-mode: overlay;
    background: linear-gradient(115deg, transparent 30%, rgba(255, 255, 255, 0.75) 45%, rgba(255, 140, 220, 0.4) 52%, transparent 65%);
    background-size: 250% 100%; animation: reflet var(--t) both;
  }
  .eclat {
    position: absolute; width: 140vmax; aspect-ratio: 1; pointer-events: none;
    background: repeating-conic-gradient(rgba(255, 255, 255, 0.55) 0deg 1.2deg, transparent 1.2deg 7deg);
    mask-image: radial-gradient(circle, #000 0%, transparent 55%);
    opacity: 0; animation: eclat var(--t) both;
  }

  /* ---------------------------------------------------------------- le temps (4 s : 1 % = 40 ms) */
  @keyframes voile { 0% { opacity: 0; } 5% { opacity: 1; } 92% { opacity: 1; } 100% { opacity: 0; } }
  @keyframes rayons { 0% { transform: rotate(0deg) scale(1.2); } 100% { transform: rotate(40deg) scale(1); } }
  @keyframes carrousel {
    0% { transform: translateX(120vw); animation-timing-function: cubic-bezier(0.15, 0.7, 0.3, 1); }
    20% { transform: translateX(0); opacity: 1; }
    30%, 100% { transform: translateX(0) scale(0.9); opacity: 0; }
  }
  @keyframes principal {
    0% { transform: translateX(120vw); animation-timing-function: cubic-bezier(0.15, 0.7, 0.3, 1); }
    20% { transform: translateX(0) scale(1); }
    32% { transform: translateX(0) translateZ(80px) scale(1.12); }
    42% { transform: translateZ(80px) scale(1.12); }
    62%, 100% { transform: translateY(18vh) translateZ(80px) scale(1.12); }
  }
  @keyframes corps { 0%, 42% { opacity: 1; } 52%, 100% { opacity: 0; } }
  @keyframes bande {
    0%, 33% { transform: none; opacity: 1; }
    40% { transform: translate(15%, -60%) rotate(14deg); opacity: 1; }
    48%, 100% { transform: translate(40%, -220%) rotate(30deg); opacity: 0; }
  }
  @keyframes lueur { 0%, 33% { opacity: 0; } 42% { opacity: 1; } 62% { opacity: 0.6; } 70%, 100% { opacity: 0; } }
  @keyframes carte {
    0%, 41% { opacity: 0; transform: translateY(16vh) scale(0.55); }
    44% { opacity: 1; }
    62% { opacity: 1; transform: translateY(0) scale(1); }
    77% { transform: translateY(0) scale(1.06); }
    82% { transform: scale(1); }
    92% { opacity: 1; transform: scale(1); }
    100% { opacity: 0; transform: scale(1.06); }
  }
  @keyframes tourne {
    0%, 62% { transform: rotateY(180deg); animation-timing-function: cubic-bezier(0.5, 0, 0.2, 1); }
    77%, 100% { transform: rotateY(0deg); }
  }
  @keyframes reflet { 0%, 74% { background-position: 120% 0; } 90%, 100% { background-position: -40% 0; } }
  @keyframes eclat {
    0%, 72% { opacity: 0; transform: scale(0.4) rotate(0deg); }
    76% { opacity: 1; }
    88%, 100% { opacity: 0; transform: scale(1.3) rotate(12deg); }
  }

  @media (prefers-reduced-motion: reduce) {
    .carrousel, .principal, .eclat, .rayons { display: none; }
    .carte { animation: fondu var(--t) both; }
    .dos { display: none; }
    .tourne { animation: none; transform: none; }
    @keyframes fondu { 0% { opacity: 0; } 15%, 88% { opacity: 1; } 100% { opacity: 0; } }
  }
</style>
