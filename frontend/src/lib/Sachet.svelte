<script>
  // 1.16 : l'ouverture du sachet, sur l'écran du QR code quand des invités arrivent (et dans Réglages › Sons pour
  // l'essayer). 1.19 : refaite d'après la vidéo de référence, image par image (essai 2 validé par le propriétaire le 05/12/2026) :
  //   0 – 2,6 s    la bande de sachets, tous pareils, file et ralentit (deux « fantômes » au lieu d'un flou : AirPlay)
  //   2,6 – 3,3 s  il n'en reste qu'un, il s'avance
  //   3,3 – 3,9 s  trait de lumière sur le haut ; la languette se soulève et la déchirure court de DROITE à GAUCHE
  //                (choix du propriétaire ; la vidéo va de gauche à droite), la lumière grossit dans l'ouverture
  //   3,9 – 4,6 s  deux ondes de cœurs, la carte (1.48 : un cœur) sort côté dos, le sachet tombe
  //   4,6 – 6,3 s  dos de la carte parmi les cœurs (1.38 : avec le logo Jury ou Public), elle pivote · 6,3 – 6,8 s retournement · 6,8 – 9,9 s tenue, reflets
  //   9,9 – 11,2 s le fond s'efface sur l'accueil, la carte vole jusqu'à son cœur (`cibles`)
  //   10,8 – 13 s  « Bienvenue … »
  // Face : photo pleine carte (prise à l'arrivée ou portrait d'Immich ; sinon l'initiale), prénom, Jury (or) ou
  // Public (argent). Seulement des transformations et de l'opacité, une seule couche floue (la lueur).
  // `logo` (1.37) : le logo de l'évènement déposé dans la soirée (Eurovision de l'année), à la place du « 12 » sur tous
  // les sachets de la bande (1.37.1 ; la 1.37.0 ne le mettait que sur celui qui s'ouvre) ; sur un cartouche nuit, le fond pour lequel les logos sont faits, ou sur
  // `plaque` (couleur calculée à l'import) s'il s'y perdrait. Sans logo, ou s'il ne se charge pas : le « 12 ».
  // `qr` : le QR des invités en bas à droite, HORS de l'élément animé (net et immobile pour être scanné).
  // `cibles` : { id: { x, y, l, r } } centre de chaque case par rapport au centre de l'écran (px), largeur de la case,
  // inclinaison ; sans cible (essai dans les Réglages), la carte se pose au centre et s'efface. `onpose(ids)` : les
  // cartes touchent leurs cases ; `onfini()` : fin de l'animation.
  import { onMount, onDestroy } from 'svelte'
  import Star from '@lucide/svelte/icons/star'
  import Users from '@lucide/svelte/icons/users'
  import Logo from '$lib/Logo.svelte'
  import Trame from '$lib/Trame.svelte'
  import { adoucir, ATTENTE, COEUR_CSS, deux, enRvb, rCase, teintes, VAGUES } from '$lib/coeurs.js'
  import * as sons from '$lib/sons.js'
  let { cartes = [], titre = '', qr = null, logo = null, plaque = '', cibles = {}, onpose = () => {}, onfini = () => {}, forcerSon = false } = $props()

  const DUREE = 13000                      // la vidéo de référence dure 13,05 s
  const POSE = 0.866                       // la carte touche sa case à 86,6 % (11,26 s)
  const DECALAGE = 90                      // ms entre deux cartes d'un même sachet
  let photos = $state({})                  // id → true (chargée) / false (pas de photo)
  let qrCasse = $state(false)
  let logoCasse = $state(false)
  let minuteries = []

  const n = $derived(Math.max(1, cartes.length))
  const bienvenue = $derived(
    cartes.length <= 1 ? `Bienvenue ${cartes[0]?.prenom ?? ''} !`
      : `Bienvenue ${cartes.slice(0, -1).map((c) => c.prenom).join(', ')} et ${cartes.at(-1).prenom} !`)
  // plusieurs cartes : réduites, côte à côte, sans dépasser la largeur de l'écran
  const reduc = $derived(n === 1 ? 1 : Math.min(0.72, 2.6 / n))
  function ecart(j) {
    if (n === 1) return '0px'
    const pas = Math.min(innerHeight * 0.5 * reduc * 1.1, (innerWidth * 0.9) / n)
    return `${(j - (n - 1) / 2) * pas}px`
  }
  function vol(c) {
    const t = cibles[c.id], largeur = innerHeight * 0.5          // la carte fait 50 vh de large
    if (!t) return '--vx: 0px; --vy: 0px; --vs: 0.3; --vr: 0deg'
    return `--vx: ${t.x}px; --vy: ${t.y}px; --vs: ${t.l / largeur}; --vr: ${t.r || 0}deg`
  }
  // 1.48 : le décor est la trame de cœurs de tous les écrans. Mêmes temps qu'avant : la bande de sachets file (0 à 2,9 s), le
  // sachet s'ouvre (3,9 s : deux ondes), les cœurs prennent les couleurs de l'invité, puis tout rend la place à l'accueil (9,9 s)
  const NAIT = 3.95, REND = 9.9
  const invite = $derived(deux(...teintes(cartes[0]?.prenom).map(enRvb), 2))
  function decor(h, age) {
    const large = Math.min(0.94, (n === 1 ? 0.36 : n * 0.36 * reduc))
    const trou = age < 2.9 ? { x: -0.2, y: 0.17, l: 1.4, h: 0.68, droit: true } : age < NAIT + 0.15 ? { x: 0.37, y: 0.2, l: 0.26, h: 0.66 }
      : { x: 0.5 - large / 2, y: 0.06, l: large, h: 0.84 }
    const part = (i) => adoucir((age - NAIT) * 1.5 - rCase(i), -0.03, 0.12) * (1 - adoucir(age, REND, REND + 0.8))
    return { trous: age < REND ? [trou] : [], ondes: [age - NAIT, age - NAIT - 0.4], couleur: (i, t) => { const a = ATTENTE(i, t), k = part(i); if (!k) return a; const b = invite(i, t); return a.map((x, c) => x + (b[c] - x) * k) },
             taille: (i, t) => VAGUES(i, t) }
  }
  function initiale(p) { return (p || '?').trim().charAt(0).toUpperCase() || '?' }

  onMount(() => {
    sons.jouer('ouverture', forcerSon ? { force: true } : {})
    minuteries.push(setTimeout(() => onpose(cartes.map((c) => c.id)), DUREE * POSE + DECALAGE * (n - 1)))
    minuteries.push(setTimeout(() => onfini(), DUREE + DECALAGE * (n - 1)))
  })
  onDestroy(() => minuteries.forEach(clearTimeout))
</script>

{#snippet devant(ouvrant)}
  <!-- le devant d'un sachet, le même pour toute la bande (1.37.1) ; `ouvrant` : celui du milieu, repéré pour les tests -->
  <div class="alu"><div class="contenu">
    {#if logo && !logoCasse}
      <span class="cartouche" style:background={plaque || null} data-logo-sachet={ouvrant ? '' : null}><img src={logo} alt="" onerror={() => (logoCasse = true)} /></span>
    {:else}<span class="gros12"><Logo /></span>{/if}
    <b>Douze points</b><small>{titre}</small>
  </div></div>
{/snippet}

<div class="sc" role="status" aria-live="polite" aria-label={bienvenue} data-sachet>
  <div class="fond" aria-hidden="true"><Trame nom="sachet" cle="sachet" dessin={decor} /></div>

  {#each ['fantome f2', 'fantome f1', ''] as f (f)}
    <div class="bande {f}" aria-hidden="true">
      {#each [-3, -2, -1, 1, 2, 3] as k (k)}
        <div class="paquet cote" style="--k: {k}">{@render devant(false)}</div>
      {/each}
      <div class="paquet {f ? 'cote' : 'milieu'}" style="--k: 0">
        {@render devant(!f)}
        {#if !f}
          <div class="lueur"></div><div class="ouvert"></div><div class="trait"></div><div class="languette"></div>
        {/if}
      </div>
    </div>
  {/each}

  {#each cartes as c, j (c.id)}
    <!-- .carte : opacité, montée, vol vers la case ; .tourne : le retournement (une opacité sur l'élément 3D l'aplatit) -->
    <div class="carte" class:jury={c.jury} data-carte={c.prenom} data-role={c.jury ? 'jury' : 'public'}
         style="--sz: {reduc}; --ex: {ecart(j)}; --dl: {j * DECALAGE}ms; {vol(c)}">
      <div class="tourne">
        <div class="dos" aria-hidden="true" style="clip-path: {COEUR_CSS}"><span class="logo-dos"><Logo sobre /></span>
          <span class="medaille" data-logo-role={c.jury ? 'jury' : 'public'}>{#if c.jury}<Star fill="currentColor" />{:else}<Users />{/if}</span><span class="reflet"></span></div>
        <div class="face" style="clip-path: {COEUR_CSS}">
          <div class="photo" style="clip-path: {COEUR_CSS}; --a: {teintes(c.prenom)[0]}; --b: {teintes(c.prenom)[1]}">
            {#if c.portrait && photos[c.id] !== false}
              <img src={c.portrait} alt="" class:vue={photos[c.id] === true}
                   onload={() => (photos[c.id] = true)} onerror={() => (photos[c.id] = false)} />
            {/if}
            {#if photos[c.id] !== true}<span class="initiale">{initiale(c.prenom)}</span>{/if}
            <span class="reflet" aria-hidden="true"></span>
          </div>
        </div>
      </div>
      <div class="bas"><p class="prenom titre-tele">{c.prenom}</p><p class="pastille">{c.jury ? 'Jury' : 'Public'}</p></div>
    </div>
  {/each}
  <div class="bienvenue" data-bienvenue><span>{bienvenue}</span></div>
</div>
{#if qr && !qrCasse}
  <!-- 1.17 : frère de l'animation, jamais dedans : rien ne l'anime, il reste net et immobile pour être scanné -->
  <div class="qr-arrivee" data-qr-arrivee>
    <img src={qr} alt="QR code des invités, pendant l'arrivée" onerror={() => (qrCasse = true)} />
    <span>Scanne pour noter</span>
  </div>
{/if}

<style>
  /* 13 s : 1 % = 130 ms. Les tailles suivent la hauteur de l'écran (vh) : la télé est en paysage. */
  .sc { --t: 13s; position: fixed; inset: 0; z-index: 45; overflow: hidden; perspective: 160vh; pointer-events: none; }
  .fond { position: absolute; inset: 0; animation: fond var(--t) linear both; }
  @keyframes fond { 0% { opacity: 0 } 3% { opacity: 1 } 78% { opacity: 1 } 84%, 100% { opacity: 0 } }

  /* la bande de sachets */
  .bande { position: absolute; left: 50%; top: 50%; width: 0; height: 0; transform-style: preserve-3d; animation: bande var(--t) both; }
  @keyframes bande { 0% { transform: translateX(290vh); animation-timing-function: cubic-bezier(.08,.55,.2,1) } 20%, 100% { transform: translateX(0) } }
  .bande.fantome { opacity: .22; animation: bande var(--t) both, fantome var(--t) linear both; }
  .bande.f1 { animation-delay: 90ms, 0s } .bande.f2 { opacity: .1; animation-delay: 180ms, 0s }
  @keyframes fantome { 0%, 17% { visibility: visible } 19%, 100% { visibility: hidden } }
  .paquet { position: absolute; width: 44.4vh; height: 66.7vh; left: -22.2vh; top: -33.3vh; transform-style: preserve-3d; }
  .paquet.cote { transform: translateX(calc(var(--k) * 45.8vh)) rotateY(calc(var(--k) * -6deg)); animation: cote var(--t) both; }
  @keyframes cote { 0%, 20% { opacity: 1; translate: 0 0 } 22.5% { opacity: 1 } 25%, 100% { opacity: 0; translate: calc(var(--k) * 6.7vh) 0 } }
  .paquet.milieu { animation: milieu var(--t) both; }
  @keyframes milieu { 0%, 21% { transform: none } 25.5% { transform: scale(1.12) translateY(4.4vh) } 30.2% { transform: scale(1.14) translateY(4.4vh) } 36%, 100% { transform: scale(1.14) translateY(91vh) } }
  .alu { position: absolute; inset: 0; border-radius: 2.4vh / 1.8vh; overflow: hidden;
    background: linear-gradient(115deg, transparent 18%, rgba(255,255,255,.75) 30%, transparent 42%), linear-gradient(160deg, rgba(255,120,200,.28), rgba(120,200,255,.3) 35%, rgba(180,255,200,.22) 60%, rgba(255,200,120,.28)), linear-gradient(100deg, #aeb4bd, #f1f2f5 16%, #9ea6b1 32%, #f6f7f9 50%, #98a0ab 66%, #eceef1 82%, #a9b0b9);
    box-shadow: 0 3.3vh 6.7vh rgba(0,0,0,.5), inset 0 0 0 1px rgba(255,255,255,.4); }
  .alu::before, .alu::after { content: ''; position: absolute; left: 0; right: 0; height: 3.3vh; background: repeating-linear-gradient(90deg, rgba(0,0,0,.18) 0 3px, rgba(255,255,255,.45) 3px 7px); }
  .alu::before { top: 0 } .alu::after { bottom: 0 }
  .contenu { position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 1.1vh; color: #251a39; text-align: center; padding: 0 2vh; }
  .gros12 { font-size: 18vh; line-height: 1; }
  /* 1.37 : le logo de l'évènement, entier dans son format (paysage, carré ou haut), jamais rogné */
  .cartouche { display: grid; place-items: center; padding: 1.3vh; border-radius: 1.8vh; background: radial-gradient(ellipse at 50% 40%, #6b1f4c 0%, #2a0f20 60%, #12060f 100%);
    box-shadow: 0 .8vh 2.2vh rgba(20,10,50,.4), 0 0 0 .3vh rgba(255,255,255,.75); }
  .cartouche img { display: block; max-width: 35vh; max-height: 20vh; width: auto; height: auto; object-fit: contain; border-radius: .8vh; }
  .contenu :global(g) { stroke: #2b1b3d; }
  .contenu b { font-size: 3.8vh; } .contenu small { font-size: 2vh; font-weight: 600; opacity: .8; }

  /* la déchirure (3,3 – 3,9 s), de DROITE à GAUCHE */
  .trait { position: absolute; left: -45%; right: -45%; top: 2.9vh; height: .7vh; z-index: 4; border-radius: 50%; opacity: 0;
    background: linear-gradient(90deg, transparent, rgba(255,140,230,.9) 20%, #fff 50%, rgba(255,140,230,.9) 80%, transparent); box-shadow: 0 0 2.4vh .9vh rgba(255,150,230,.7); animation: trait var(--t) both; }
  @keyframes trait { 0%, 25.4% { opacity: 0; transform: scaleX(.2) } 26.4% { opacity: 1; transform: scaleX(1) } 29.8% { opacity: 1 } 31%, 100% { opacity: 0 } }
  .ouvert { position: absolute; left: 0; right: 0; top: 1.6vh; height: 3.3vh; z-index: 3; border-radius: 40%;
    background: linear-gradient(#fff, rgba(255,170,240,.85)); box-shadow: 0 0 3.8vh 1.6vh rgba(255,140,230,.8), 0 -1.1vh 4.4vh 1.1vh rgba(200,100,255,.6); animation: ouvert var(--t) both; }
  @keyframes ouvert { 0%, 26.6% { clip-path: inset(0 0 0 100%); opacity: 1 } 29.8% { clip-path: inset(0 0 0 0); opacity: 1 } 33%, 100% { clip-path: inset(0 0 0 0); opacity: 0 } }
  .languette { position: absolute; top: 2vh; left: 0; width: 2.4vh; height: 25.5vh; margin: -25.5vh 0 0 -1.2vh; z-index: 5; transform-origin: 50% 100%; opacity: 0;
    background: linear-gradient(90deg, #9ea6b1, #f6f7f9 40%, #c9ced6 60%, #98a0ab); border-radius: .4vh .4vh 0 0; box-shadow: 0 0 1.3vh rgba(255,170,240,.8); animation: languette var(--t) both; }
  .languette::before { content: ''; position: absolute; left: 0; right: 0; top: 0; height: 2.9vh; background: repeating-linear-gradient(0deg, rgba(0,0,0,.18) 0 3px, rgba(255,255,255,.45) 3px 7px); }
  @keyframes languette {
    0%, 26.4% { opacity: 0; transform: translateX(44.4vh) rotate(35deg) scaleY(.1) }
    26.8% { opacity: 1; transform: translateX(43.3vh) rotate(35deg) scaleY(.35) }
    29.8% { opacity: 1; transform: translateX(0) rotate(28deg) scaleY(1) }
    31.5%, 100% { opacity: 0; transform: translate(-15.6vh, -28.9vh) rotate(10deg) scaleY(1) }
  }
  .lueur { position: absolute; left: -40%; right: -40%; top: -55%; height: 80%; z-index: 1; opacity: 0; filter: blur(1.4vh);
    background: radial-gradient(ellipse at 50% 72%, #fff 0%, rgba(255,170,240,.9) 16%, rgba(200,90,255,.45) 36%, transparent 64%); animation: lueur var(--t) both; }
  @keyframes lueur { 0%, 26.4% { opacity: 0 } 28.5% { opacity: .55 } 30.2% { opacity: 1 } 34% { opacity: .3 } 37%, 100% { opacity: 0 } }

  /* 1.48 : la carte est un cœur : bord crème (public) ou or (jury), la photo dedans, le prénom et le rôle dessous */
  .carte { --cadre: linear-gradient(135deg, #fffdf8, #e4e7ee 50%, #fffaf2); --pastille: linear-gradient(135deg,#f3f5f8,#c3c9d2);
    position: absolute; left: 50%; top: 50%; width: 50vh; height: 50vh; margin: -25vh 0 0 -25vh; perspective: 155vh; z-index: 5;
    animation: carte var(--t) both; animation-delay: var(--dl, 0ms); }
  .carte.jury { --cadre: linear-gradient(135deg, #ffe9a8, #ffc93c 45%, #d99413); --pastille: linear-gradient(135deg,#ffe28f,#ffc93c); }
  @keyframes carte {
    0%, 30% { opacity: 0; transform: translate(var(--ex), 30vh) scale(calc(var(--sz) * .6)) }
    31% { opacity: 1 }
    36% { transform: translate(var(--ex), -11.5vh) scale(var(--sz)); animation-timing-function: ease-out }
    38% { transform: translate(var(--ex), -9.5vh) scale(var(--sz)) }
    76% { transform: translate(var(--ex), -9.5vh) scale(var(--sz)) rotate(0); opacity: 1; animation-timing-function: cubic-bezier(.5,0,.25,1) }
    86% { transform: translate(var(--vx), var(--vy)) scale(var(--vs)) rotate(var(--vr)); opacity: 1 }
    86.6%, 100% { transform: translate(var(--vx), var(--vy)) scale(var(--vs)) rotate(var(--vr)); opacity: 0 }
  }
  .tourne { position: absolute; inset: 0; transform-style: preserve-3d; animation: tourne var(--t) both; animation-delay: var(--dl, 0ms); }
  @keyframes tourne {
    0%, 37% { transform: rotateY(180deg) } 41% { transform: rotateY(198deg) rotateX(3deg) } 44.5% { transform: rotateY(156deg) rotateX(-4deg) } 47.5% { transform: rotateY(185deg) rotateX(2deg) }
    48.5% { transform: rotateY(180deg); animation-timing-function: cubic-bezier(.55,0,.2,1) } 52.5% { transform: rotateY(0) }
    58% { transform: rotateY(-6deg) rotateX(2deg) } 65% { transform: rotateY(5deg) rotateX(-2deg) } 72% { transform: rotateY(-3deg) } 76%, 100% { transform: rotateY(0) }
  }
  .face, .dos { position: absolute; inset: 0; backface-visibility: hidden; -webkit-backface-visibility: hidden; background: var(--cadre); }
  .dos { transform: rotateY(180deg); display: grid; place-content: center; justify-items: center; color: #1a1210; }
  .logo-dos { font-size: 17vh; line-height: 1; margin-top: -5vh; }
  .logo-dos :global(g) { stroke: #1a1210; }
  .medaille { width: 6.5vh; height: 6.5vh; }
  .medaille :global(svg) { width: 100%; height: 100%; }
  .photo { position: absolute; inset: 2.2%; overflow: hidden; background: linear-gradient(150deg, var(--a), var(--b)); }
  .photo img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; opacity: 0; transition: opacity .2s; }
  .photo img.vue { opacity: 1; }
  .initiale { position: absolute; inset: 0 0 12%; display: grid; place-items: center; font-family: Gloock, Georgia, serif; font-size: 20vh; line-height: 1; color: #fffaf2; }
  .bas { position: absolute; left: -20%; right: -20%; top: 101%; text-align: center; animation: bas var(--t) both; animation-delay: var(--dl, 0ms); }
  @keyframes bas { 0%, 50% { opacity: 0; transform: translateY(2vh) } 54% { opacity: 1; transform: none } 75% { opacity: 1 } 78%, 100% { opacity: 0 } }
  .prenom { font-size: 11vh; line-height: 1.12; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .pastille { display: inline-block; margin-top: .8vh; padding: .7vh 2.8vh; border-radius: 999px; font-size: 3vh; font-weight: 650; color: #1a1210; background: var(--pastille); }
  .reflet { position: absolute; inset: 0; pointer-events: none; mix-blend-mode: overlay; background-size: 260% 100%; animation: reflet var(--t) both;
    background-image: linear-gradient(112deg, transparent 32%, rgba(255,255,255,.85) 44%, rgba(255,120,220,.5) 50%, rgba(120,220,255,.45) 55%, transparent 66%); }
  @keyframes reflet { 0%, 38% { background-position: 130% 0 } 46% { background-position: -40% 0 } 54% { background-position: 130% 0 } 63% { background-position: -40% 0 } 64% { background-position: 130% 0 } 72%, 100% { background-position: -40% 0 } }

  /* « Bienvenue … » sur l'accueil, quand le cœur est à sa place (à gauche du QR) */
  .bienvenue { position: absolute; left: 4vw; right: calc(min(26vh, 20vw) + 8vmin); bottom: 4vh; z-index: 6; text-align: center; opacity: 0; animation: bienvenue var(--t) both; }
  .bienvenue span { display: inline-block; padding: 1.6vh 3.8vh; border-radius: 999px; font-family: Gloock, Georgia, serif; font-size: 5vh; color: #fffaf2; background: #12060fe6; }
  @keyframes bienvenue { 0%, 85% { opacity: 0; transform: translateY(3.3vh) scale(.9) } 88% { opacity: 1; transform: translateY(0) scale(1.04) } 90% { transform: scale(1) } 97% { opacity: 1 } 100% { opacity: 0 } }

  .qr-arrivee { position: fixed; right: 3vmin; bottom: 3vmin; z-index: 46; width: min(26vh, 20vw);
    padding: calc(min(26vh, 20vw) * 0.07); border-radius: 1.4vmin; background: #fff;
    display: flex; flex-direction: column; align-items: center; gap: 0.6vh; box-shadow: 0 1vh 3vh rgba(0, 0, 0, 0.45); }
  .qr-arrivee img { display: block; width: 100%; height: auto; image-rendering: pixelated; }
  .qr-arrivee span { font-size: clamp(0.7rem, 2vh, 1.1rem); font-weight: 700; color: #120f22; }

  @media (prefers-reduced-motion: reduce) {
    .bande { display: none; }
    .tourne { animation: none; transform: none; }
    .dos { display: none; }
  }
</style>
