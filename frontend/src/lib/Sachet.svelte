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
  // 1.50 : la carte est au choix de l'hôte (`modele`, Réglages › Arrivée des invités) : photo, collection, coeur ou metal ; le
  // sachet, le décor, les temps et « Bienvenue » sont les mêmes pour toutes.
  // 1.68 (demande du propriétaire du 29/12/2026) : dans une édition, toujours la photo entière sur la carte ; elle est découpée, puis réduite jusqu'à sa place.
  // `logo` (1.37) : le logo de l'évènement déposé dans la soirée (Eurovision de l'année), à la place du « 12 » sur tous
  // les sachets de la bande (1.37.1 ; la 1.37.0 ne le mettait que sur celui qui s'ouvre) ; sur un cartouche nuit, le fond pour lequel les logos sont faits, ou sur
  // `plaque` (couleur calculée à l'import) s'il s'y perdrait. Sans logo, ou s'il ne se charge pas : le « 12 ».
  // `qr` : le QR des invités en bas à droite, HORS de l'élément animé (net et immobile pour être scanné).
  // `cibles` : { id: { x, y, l, r } } centre de chaque case par rapport au centre de l'écran (px), largeur de la case,
  // inclinaison ; sans cible (essai dans les Réglages), la carte se pose au centre et s'efface. `onpose(ids)` : les
  // cartes touchent leurs cases ; `onfini()` : fin de l'animation.
  import { onMount, onDestroy, untrack } from 'svelte'
  import CarteCoeur from '$lib/CarteCoeur.svelte'
  import CarteDecoupee from '$lib/CarteDecoupee.svelte'
  import CarteMetal from '$lib/CarteMetal.svelte'
  import Logo from '$lib/Logo.svelte'
  import Trame from '$lib/Trame.svelte'
  import { adoucir, ATTENTE, deux, enRvb, rCase, teintes, VAGUES } from '$lib/coeurs.js'
  import { DEPART, E, enMonde } from '$lib/habillage.js'
  import * as sons from '$lib/sons.js'
  import { courbe } from '$lib/sachet.js'
  let { cartes = [], modele = 'photo', titre = '', qr = null, logo = null, plaque = '', cibles = {}, onpose = () => {}, onfini = () => {}, forcerSon = false, reperes = null, muet = false } = $props()

  // 1.76 : `reperes` : les moments calés sur la musique (Réglages › Habillage des émissions › Calage) ; rien : les temps de l'appli (13 s, la carte
  // touche sa case à 11,18 s). `muet` : la page de calage joue la musique elle-même.
  const temps = courbe(untrack(() => reperes))
  let scene
  const DECALAGE = 90                      // ms entre deux cartes d'un même sachet
  let qrCasse = $state(false)
  let logoCasse = $state(false)
  let minuteries = []

  const n = $derived(Math.max(1, cartes.length))
  const bienvenue = $derived(
    cartes.length <= 1 ? `Bienvenue ${cartes[0]?.prenom ?? ''} !`
      : `Bienvenue ${cartes.slice(0, -1).map((c) => c.prenom).join(', ')} et ${cartes.at(-1).prenom} !`)
  // 1.67 (demande du propriétaire du 29/12/2026 : neuf cartes toutes petites dans un grand cadre noir) : plusieurs cartes se rangent sur une, deux ou
  // trois lignes, aussi grandes que l'écran le permet ; la ligne du bas laisse sa place au QR. En vh ; `x`, `y` : le centre d'une carte.
  const HAUTE = 71.1
  const plan = $derived.by(() => {
    const L = (innerWidth / innerHeight) * 100, bas = qr ? L - Math.min(26, L / 5) * 1.14 - 6 : L - 3
    if (n === 1) return { sz: 1, places: [{ x: L / 2, y: 50 }], boites: [] }
    let mieux = null
    for (let r = 1; r <= Math.min(3, n); r++) {
      const c = Math.ceil(n / r), rangs = Array.from({ length: r }, (_, i) => Math.min(c, n - i * c)).filter((k) => k > 0), d = rangs.at(-1)
      const sz = Math.min(0.72, (L * 0.95) / (c * 54), 94 / (rangs.length * (HAUTE + 3)), rangs.length > 1 ? (bas - 3) / (d * 54) : 1)
      if (!mieux || sz > mieux.sz * 1.05) mieux = { sz, rangs }
    }
    const { sz, rangs } = mieux, pas = 54 * sz, ligne = (HAUTE + 3) * sz, places = [], boites = []
    rangs.forEach((k, i) => {
      const y = 50 + (i - (rangs.length - 1) / 2) * ligne, l = k * pas, x = rangs.length > 1 && i === rangs.length - 1 ? Math.min(L / 2, bas - l / 2) : L / 2
      for (let j = 0; j < k; j++) places.push({ x: x + (j - (k - 1) / 2) * pas, y })
      boites.push({ x: (x - l / 2) / L, y: (y - ligne / 2) / 100, l: l / L, h: ligne / 100, droit: true, serre: true })
    })
    return { sz, places, boites, L }
  })
  const reduc = $derived(plan.sz)
  // les cartes rapetissent autour d'un point plus haut que leur milieu (transform-origin de chaque modèle) : `y` vise leur vrai milieu
  function ecart(j) {
    if (n === 1) return '--ex: 0px; --ey: 0px'
    const p = plan.places[j], milieu = modele === 'coeur' ? 40.5 + 9.5 * reduc : modele === 'metal' ? 50 : 41.5 + 8.5 * reduc
    return `--ex: ${(p.x - plan.L / 2).toFixed(2)}vh; --ey: ${(p.y - milieu).toFixed(2)}vh`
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
  // 1.69.2 (demande du propriétaire du 30/12/2026) : les cœurs du décor viennent jusqu'au bord de la carte (50 × 71,1 vh), puis, quand elle
  // tombe, jusqu'au bord de la photo découpée (avant : un grand ovale noir). Une édition dessine son propre décor : sa place d'avant.
  function autour(age) {
    if (n > 1) return plan.boites
    if (enMonde()) return [{ x: 0.32, y: 0.06, l: 0.36, h: 0.84 }]
    const vh = innerHeight / innerWidth / 100, boite = (l, h, y, plus) => ({ x: 0.5 - (l * vh) / 2, y: (y - h / 2) / 100, l: l * vh, h: h / 100, ...plus })
    if (modele === 'coeur') {
      const mots = { serre: true, o: adoucir(age, 6.3, 6.8) * (1 - adoucir(age, 9.7, 10.1)) }
      return [boite(50, 50, 40.5, { rond: true }), boite(Math.min(66, 5.6 * (cartes[0]?.prenom ?? '').length), 9, 72.5, mots), boite(12, 5, 82, mots)]
    }
    const carte = boite(51, 72, 50, { droit: true })
    return modele === 'metal' ? [carte] : [{ ...carte, o: 1 - adoucir(age, 9.3, 9.8) }, boite(50.4, 50.4, 44, { rond: true })]
  }
  function decor(h, ageVrai) {
    const age = temps.visuel(ageVrai * 1000) / 1000
    const trous = age < 2.9 ? [{ x: -0.2, y: 0.17, l: 1.4, h: 0.68, droit: true }] : age < NAIT + 0.15 ? [{ x: 0.37, y: 0.2, l: 0.26, h: 0.66 }]
      : autour(age)
    const part = (i) => adoucir((age - NAIT) * 1.5 - rCase(i), -0.03, 0.12) * (1 - adoucir(age, REND, REND + 0.8))
    return { trous: age < REND ? trous.map((t) => ({ ...t, plein: true })) : [], ondes: [age - NAIT, age - NAIT - 0.4], couleur: (i, t) => { const a = ATTENTE(i, t), k = part(i); if (!k) return a; const b = invite(i, t); return a.map((x, c) => x + (b[c] - x) * k) },
             taille: (i, t) => VAGUES(i, t) }
  }

  onMount(() => {
    if (!muet) sons.jouer('ouverture', forcerSon ? { force: true } : {})
    // à chaque repère, toute l'animation est remise à l'heure et prend l'allure du tronçon ; entre deux, le navigateur la mène seul (fluide)
    if (!temps.pareil) {
      const debut = performance.now()
      const regler = () => {
        const ms = performance.now() - debut, s = temps.segments.findLast((x) => ms >= x.a - 4) ?? temps.segments[0]
        for (const a of scene.getAnimations({ subtree: true })) if (a.effect?.getTiming().duration === 13000) { a.playbackRate = s.pente; a.currentTime = temps.visuel(ms) }
      }
      regler()
      for (const s of temps.segments.slice(1)) minuteries.push(setTimeout(regler, s.a))
    }
    // 1.58 : chaque place se remplit quand SA carte s'y pose (avant : toutes avec la dernière, les premières photos clignotaient)
    cartes.forEach((c, j) => minuteries.push(setTimeout(() => onpose([c.id]), temps.pose + DECALAGE * j)))
    minuteries.push(setTimeout(() => onfini(), temps.fin + DECALAGE * (n - 1)))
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

<div class="sc" role="status" aria-live="polite" aria-label={bienvenue} bind:this={scene} data-sachet>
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
    {@const style = `--sz: ${reduc}; ${ecart(j)}; --dl: ${j * DECALAGE}ms; ${vol(c)}`}
    {#if modele === 'coeur'}<CarteCoeur {c} {style} />
    {:else if modele === 'metal'}<CarteMetal {c} {titre} {style} />
    {:else}<CarteDecoupee {c} modele={E === DEPART ? modele : 'photo'} detachement={E === DEPART ? (modele === 'collection' ? 'battement' : 'lumiere') : E.carte.detachement} {style} />{/if}
  {/each}
  <div class="bienvenue cerne" data-bienvenue><span>{bienvenue}</span></div>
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
    background: var(--e-sachet, linear-gradient(115deg, transparent 18%, rgba(255,255,255,.75) 30%, transparent 42%), linear-gradient(160deg, rgba(255,120,200,.28), rgba(120,200,255,.3) 35%, rgba(180,255,200,.22) 60%, rgba(255,200,120,.28)), linear-gradient(100deg, #aeb4bd, #f1f2f5 16%, #9ea6b1 32%, #f6f7f9 50%, #98a0ab 66%, #eceef1 82%, #a9b0b9));
    box-shadow: 0 3.3vh 6.7vh rgba(0,0,0,.5), inset 0 0 0 1px rgba(255,255,255,.4); }
  .alu::before, .alu::after { content: ''; position: absolute; left: 0; right: 0; height: 3.3vh; background: repeating-linear-gradient(90deg, rgba(0,0,0,.18) 0 3px, rgba(255,255,255,.45) 3px 7px); }
  .alu::before { top: 0 } .alu::after { bottom: 0 }
  .contenu { position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 1.1vh; color: var(--e-sachet-encre, #251a39); text-align: center; padding: 0 2vh; }
  .gros12 { font-size: 18vh; line-height: 1; }
  /* 1.37 : le logo de l'évènement, entier dans son format (paysage, carré ou haut), jamais rogné */
  .cartouche { display: grid; place-items: center; padding: 1.3vh; border-radius: 1.8vh; background: radial-gradient(ellipse at 50% 40%, #6b1f4c 0%, #2a0f20 60%, #12060f 100%);
    box-shadow: 0 .8vh 2.2vh rgba(20,10,50,.4), 0 0 0 .3vh rgba(255,255,255,.75); }
  .cartouche img { display: block; max-width: 35vh; max-height: 20vh; width: auto; height: auto; object-fit: contain; border-radius: .8vh; }
  .contenu :global(g) { stroke: var(--e-sachet-encre, #2b1b3d); }
  .contenu b { font-size: 3.8vh; } .contenu small { font-size: 2vh; font-weight: 600; opacity: .8; }

  /* la déchirure (3,3 – 3,9 s), de DROITE à GAUCHE */
  .trait { position: absolute; left: -45%; right: -45%; top: 2.9vh; height: .7vh; z-index: 4; border-radius: 50%; opacity: 0;
    background: linear-gradient(90deg, transparent, color-mix(in srgb, var(--e-lueur, #ff8ce6) 90%, transparent) 20%, #fff 50%, color-mix(in srgb, var(--e-lueur, #ff8ce6) 90%, transparent) 80%, transparent); box-shadow: 0 0 2.4vh .9vh color-mix(in srgb, var(--e-lueur, #ff8ce6) 70%, transparent); animation: trait var(--t) both; }
  @keyframes trait { 0%, 25.4% { opacity: 0; transform: scaleX(.2) } 26.4% { opacity: 1; transform: scaleX(1) } 29.8% { opacity: 1 } 31%, 100% { opacity: 0 } }
  .ouvert { position: absolute; left: 0; right: 0; top: 1.6vh; height: 3.3vh; z-index: 3; border-radius: 40%;
    background: linear-gradient(#fff, color-mix(in srgb, var(--e-lueur, #ff8ce6) 85%, transparent)); box-shadow: 0 0 3.8vh 1.6vh color-mix(in srgb, var(--e-lueur, #ff8ce6) 80%, transparent), 0 -1.1vh 4.4vh 1.1vh color-mix(in srgb, var(--e-lueur, #ff8ce6) 60%, transparent); animation: ouvert var(--t) both; }
  @keyframes ouvert { 0%, 26.6% { clip-path: inset(0 0 0 100%); opacity: 1 } 29.8% { clip-path: inset(0 0 0 0); opacity: 1 } 33%, 100% { clip-path: inset(0 0 0 0); opacity: 0 } }
  .languette { position: absolute; top: 2vh; left: 0; width: 2.4vh; height: 25.5vh; margin: -25.5vh 0 0 -1.2vh; z-index: 5; transform-origin: 50% 100%; opacity: 0;
    background: linear-gradient(90deg, #9ea6b1, #f6f7f9 40%, #c9ced6 60%, #98a0ab); border-radius: .4vh .4vh 0 0; box-shadow: 0 0 1.3vh color-mix(in srgb, var(--e-lueur, #ff8ce6) 80%, transparent); animation: languette var(--t) both; }
  .languette::before { content: ''; position: absolute; left: 0; right: 0; top: 0; height: 2.9vh; background: repeating-linear-gradient(0deg, rgba(0,0,0,.18) 0 3px, rgba(255,255,255,.45) 3px 7px); }
  @keyframes languette {
    0%, 26.4% { opacity: 0; transform: translateX(44.4vh) rotate(35deg) scaleY(.1) }
    26.8% { opacity: 1; transform: translateX(43.3vh) rotate(35deg) scaleY(.35) }
    29.8% { opacity: 1; transform: translateX(0) rotate(28deg) scaleY(1) }
    31.5%, 100% { opacity: 0; transform: translate(-15.6vh, -28.9vh) rotate(10deg) scaleY(1) }
  }
  .lueur { position: absolute; left: -40%; right: -40%; top: -55%; height: 80%; z-index: 1; opacity: 0; filter: blur(1.4vh);
    background: radial-gradient(ellipse at 50% 72%, #fff 0%, color-mix(in srgb, var(--e-lueur, #ff8ce6) 90%, transparent) 16%, color-mix(in srgb, var(--e-lueur, #ff8ce6) 45%, transparent) 36%, transparent 64%); animation: lueur var(--t) both; }
  @keyframes lueur { 0%, 26.4% { opacity: 0 } 28.5% { opacity: .55 } 30.2% { opacity: 1 } 34% { opacity: .3 } 37%, 100% { opacity: 0 } }

  /* « Bienvenue … » sur l'accueil, quand le cœur est à sa place (à gauche du QR) */
  .bienvenue { position: absolute; left: 4vw; right: calc(min(26vh, 20vw) + 8vmin); bottom: 4vh; z-index: 6; text-align: center; opacity: 0; animation: bienvenue var(--t) both; }
  .bienvenue span { display: inline-block; padding: 1.6vh 3.8vh; border-radius: 999px; font-family: var(--e-police, Gloock), Georgia, serif; font-weight: var(--e-graisse, 400); font-size: 5vh; color: var(--e-texte,#fffaf2); background: color-mix(in srgb, var(--e-clairiere, #12060f) 90%, transparent); }
  /* 1.67 : à droite des invités, au-dessus du QR code (avant : par-dessus la deuxième rangée des photos) */
  @media (orientation: landscape) { .bienvenue { left: 61vw; right: 3vw; top: 6vh; bottom: calc(min(26vh, 20vw) + 12vmin); display: grid; place-items: center; } .bienvenue span { max-width: 100%; padding: 1.6vh 2vh; border-radius: 3vh; text-wrap: balance; } }
  @keyframes bienvenue { 0%, 85% { opacity: 0; transform: translateY(3.3vh) scale(.9) } 88% { opacity: 1; transform: translateY(0) scale(1.04) } 90% { transform: scale(1) } 97% { opacity: 1 } 100% { opacity: 0 } }

  .qr-arrivee { position: fixed; right: 3vmin; bottom: 3vmin; z-index: 46; width: min(26vh, 20vw);
    padding: calc(min(26vh, 20vw) * 0.07); border-radius: 1.4vmin; background: #fff;
    display: flex; flex-direction: column; align-items: center; gap: 0.6vh; box-shadow: 0 1vh 3vh rgba(0, 0, 0, 0.45); }
  .qr-arrivee img { display: block; width: 100%; height: auto; image-rendering: pixelated; }
  .qr-arrivee span { font-size: clamp(0.7rem, 2vh, 1.1rem); font-weight: 700; color: #120f22; }

  @media (prefers-reduced-motion: reduce) {
    .bande { display: none; }
  }
</style>
