<script>
  // 1.16 : l'ouverture du sachet, sur l'écran du QR code quand des invités arrivent (et dans Réglages › Sons pour
  // l'essayer). 1.19 : refaite d'après la vidéo de référence, image par image (essai 2 validé par le propriétaire le 05/12/2026) :
  //   0 – 2,6 s    la bande de sachets, tous pareils, file et ralentit (deux « fantômes » au lieu d'un flou : AirPlay)
  //   2,5 – 3,3 s  il n'en reste qu'un, il s'avance ; 1.36 : le logo Jury (or) ou Public (argent) se pose dessus,
  //                avant la déchirure (les deux logos si le sachet contient des cartes des deux)
  //   3,3 – 3,9 s  trait de lumière sur le haut ; la languette se soulève et la déchirure court de DROITE à GAUCHE
  //                (choix du propriétaire ; la vidéo va de gauche à droite), la lumière grossit dans l'ouverture
  //   3,9 – 4,6 s  gerbe de rayons, la carte sort côté dos, le sachet tombe
  //   4,6 – 6,3 s  dos de la carte sur les lasers, elle pivote · 6,3 – 6,8 s retournement · 6,8 – 9,9 s tenue, reflets
  //   9,9 – 11,2 s le fond s'efface sur l'album Panini, la carte vole se coller dans sa case (`cibles`)
  //   10,8 – 13 s  « Bienvenue … » sur l'album
  // Face : photo pleine carte (prise à l'arrivée ou portrait d'Immich ; sinon l'initiale), prénom, Jury (or) ou
  // Public (argent). Seulement des transformations et de l'opacité, une seule couche floue (la lueur).
  // `logo` (1.37) : le logo de l'évènement déposé dans la soirée (Eurovision de l'année), à la place du « 12 » sur le
  // sachet du milieu, celui qui s'ouvre ; sur un cartouche nuit, le fond pour lequel les logos sont faits, ou sur
  // `plaque` (couleur calculée à l'import) s'il s'y perdrait. Sans logo, ou s'il ne se charge pas : le « 12 ».
  // `qr` : le QR des invités en bas à droite, HORS de l'élément animé (net et immobile pour être scanné).
  // `cibles` : { id: { x, y, l, r } } centre de chaque case par rapport au centre de l'écran (px), largeur de la case,
  // inclinaison ; sans cible (essai dans les Réglages), la carte se pose au centre et s'efface. `onpose(ids)` : les
  // cartes touchent leurs cases ; `onfini()` : fin de l'animation.
  import { onMount, onDestroy } from 'svelte'
  import Star from '@lucide/svelte/icons/star'
  import Users from '@lucide/svelte/icons/users'
  import Logo from '$lib/Logo.svelte'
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
  const roles = $derived([cartes.some((c) => c.jury) && 'jury', cartes.some((c) => !c.jury) && 'public'].filter(Boolean))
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
  function initiale(p) { return (p || '?').trim().charAt(0).toUpperCase() || '?' }
  function teinte(p) { let h = 0; for (const c of p || '') h = (h * 31 + c.charCodeAt(0)) % 360; return h }

  onMount(() => {
    sons.jouer('ouverture', forcerSon ? { force: true } : {})
    minuteries.push(setTimeout(() => onpose(cartes.map((c) => c.id)), DUREE * POSE + DECALAGE * (n - 1)))
    minuteries.push(setTimeout(() => onfini(), DUREE + DECALAGE * (n - 1)))
  })
  onDestroy(() => minuteries.forEach(clearTimeout))
</script>

<div class="sc" role="status" aria-live="polite" aria-label={bienvenue} data-sachet>
  <div class="fond" aria-hidden="true"></div>
  <div class="trainees" aria-hidden="true"></div>
  <div class="nuit" aria-hidden="true"></div>
  <div class="lasers" aria-hidden="true"></div>

  {#each ['fantome f2', 'fantome f1', ''] as f (f)}
    <div class="bande {f}" aria-hidden="true">
      {#each [-3, -2, -1, 1, 2, 3] as k (k)}
        <div class="paquet cote" style="--k: {k}"><div class="alu"><div class="contenu"><span class="gros12"><Logo /></span><b>Douze points</b><small>{titre}</small></div></div></div>
      {/each}
      <div class="paquet {f ? 'cote' : 'milieu'}" style="--k: 0">
        <div class="alu"><div class="contenu">
          {#if logo && !logoCasse}
            <span class="cartouche" style:background={plaque || null} data-logo-sachet={f ? null : ''}><img src={logo} alt="" onerror={() => (logoCasse = true)} /></span>
          {:else}<span class="gros12"><Logo /></span>{/if}
          <b>Douze points</b><small>{titre}</small>
        </div></div>
        {#if !f}
          <div class="roles" class:deux={roles.length > 1}>
            {#each roles as role (role)}
              <div class="role {role}" data-logo-role={role}>
                <span class="medaille">{#if role === 'jury'}<Star fill="currentColor" />{:else}<Users />{/if}</span><b>{role === 'jury' ? 'Jury' : 'Public'}</b>
              </div>
            {/each}
          </div>
          <div class="lueur"></div><div class="ouvert"></div><div class="trait"></div><div class="languette"></div>
        {/if}
      </div>
    </div>
  {/each}
  <div class="gerbe" aria-hidden="true"></div>

  {#each cartes as c, j (c.id)}
    <!-- .carte : opacité, montée, vol vers la case ; .tourne : le retournement (une opacité sur l'élément 3D l'aplatit) -->
    <div class="carte" class:jury={c.jury} data-carte={c.prenom} data-role={c.jury ? 'jury' : 'public'}
         style="--teinte: {teinte(c.prenom)}; --sz: {reduc}; --ex: {ecart(j)}; --dl: {j * DECALAGE}ms; {vol(c)}">
      <div class="tourne">
        <div class="dos" aria-hidden="true"><div class="int"><span class="logo-dos"><Logo /></span><i>DOUZE POINTS</i></div><span class="reflet"></span></div>
        <div class="face">
          <div class="photo">
            {#if c.portrait && photos[c.id] !== false}
              <img src={c.portrait} alt="" class:vue={photos[c.id] === true}
                   onload={() => (photos[c.id] = true)} onerror={() => (photos[c.id] = false)} />
            {/if}
            {#if photos[c.id] !== true}<span class="initiale">{initiale(c.prenom)}</span>{/if}
          </div>
          <div class="degrade"></div>
          <div class="coin-haut"><span>{titre}</span><span class="logo-coin"><Logo /></span></div>
          <div class="bas"><p class="prenom">{c.prenom}</p><p class="pastille">{c.jury ? 'Jury' : 'Public'}</p></div>
          <span class="reflet" aria-hidden="true"></span>
        </div>
      </div>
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
  .fond { position: absolute; inset: 0; background: radial-gradient(ellipse at 50% 50%, #1b1d5c 0%, #0c0d34 45%, #05061a 100%); animation: fond var(--t) linear both; }
  @keyframes fond { 0% { opacity: 0 } 1.5% { opacity: 1 } 76% { opacity: 1 } 83%, 100% { opacity: 0 } }
  .trainees { position: absolute; inset: -40%; animation: trainees var(--t) linear both;
    background: repeating-conic-gradient(from 3deg at 50% 50%, rgba(255,90,150,.55) 0 .7deg, transparent .7deg 5deg, rgba(255,255,255,.35) 5deg 5.4deg, transparent 5.4deg 9deg, rgba(120,140,255,.35) 9deg 9.6deg, transparent 9.6deg 14deg);
    -webkit-mask-image: radial-gradient(circle at 50% 50%, transparent 10%, #000 28%, #000 55%, transparent 75%); mask-image: radial-gradient(circle at 50% 50%, transparent 10%, #000 28%, #000 55%, transparent 75%); }
  @keyframes trainees { 0% { opacity: 0; transform: scale(1.1) } 2% { opacity: 1 } 20% { opacity: 1; transform: scale(1) } 25%, 100% { opacity: 0; transform: scale(.95) } }
  .nuit { position: absolute; inset: 0; opacity: 0; animation: nuit var(--t) linear both; background: radial-gradient(ellipse at 50% 22%, rgba(229,85,159,.5), rgba(90,20,120,.35) 30%, #05040b 70%); }
  @keyframes nuit { 0%, 23% { opacity: 0 } 26% { opacity: 1 } 32% { opacity: 1 } 36%, 100% { opacity: 0 } }
  .lasers { position: absolute; inset: 0; opacity: 0; animation: lasers var(--t) linear both;
    background:
      radial-gradient(ellipse 70% 40% at 50% -5%, transparent 55%, rgba(255,80,180,.35) 60%, rgba(80,200,255,.35) 64%, rgba(120,255,160,.3) 68%, transparent 74%),
      repeating-conic-gradient(from -50deg at 50% 112%, transparent 0 3deg, rgba(255,70,170,.55) 3deg 3.5deg, transparent 3.5deg 7deg, rgba(90,190,255,.55) 7deg 7.5deg, transparent 7.5deg 10deg, rgba(150,255,170,.5) 10deg 10.4deg, transparent 10.4deg 14deg, rgba(255,230,120,.45) 14deg 14.4deg, transparent 14.4deg 18deg),
      radial-gradient(ellipse at 50% 60%, #1a1c6a 0%, #0b0c33 55%, #04051a 100%); }
  @keyframes lasers { 0%, 33% { opacity: 0 } 37% { opacity: 1 } 76% { opacity: 1 } 82%, 100% { opacity: 0 } }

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
  .contenu { position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 1.1vh; color: #251a39; text-align: center; padding: 0 2vh 6vh; }
  .gros12 { font-size: 18vh; line-height: 1; }
  /* 1.37 : le logo de l'évènement, entier dans son format (paysage, carré ou haut), jamais rogné */
  .cartouche { display: grid; place-items: center; padding: 1.3vh; border-radius: 1.8vh; background: radial-gradient(ellipse at 50% 40%, #1b1d5c 0%, #0c0d34 60%, #05061a 100%);
    box-shadow: 0 .8vh 2.2vh rgba(20,10,50,.4), 0 0 0 .3vh rgba(255,255,255,.75); }
  .cartouche img { display: block; max-width: 35vh; max-height: 20vh; width: auto; height: auto; object-fit: contain; border-radius: .8vh; }
  .contenu :global(g) { stroke: #2b1b3d; }
  .contenu b { font-size: 3.8vh; } .contenu small { font-size: 2vh; font-weight: 600; opacity: .8; }

  /* 1.36 : le logo Jury (or) ou Public (argent), posé sur le sachet du milieu une fois arrêté, avant la déchirure */
  .roles { --m: 11vh; position: absolute; left: 0; right: 0; bottom: 5.6vh; display: flex; justify-content: center; gap: 1.2vh; animation: roles var(--t) both; }
  .roles.deux { --m: 7.4vh; }
  @keyframes roles { 0%, 19% { opacity: 0; transform: scale(1.9) rotate(-7deg); animation-timing-function: cubic-bezier(.3,0,.2,1) } 21.5% { opacity: 1; transform: scale(.95) rotate(0) } 22.5%, 100% { opacity: 1; transform: none } }
  .role { --metal: conic-gradient(from 210deg, #fff, #c9ced6, #8c939e, #eef1f5, #a9b0ba, #f7f8fa, #fff); --plaque: linear-gradient(135deg, #2b303a, #4d5563 55%, #23272f); --mot: #f3f5f8; --encre: #1b2028;
    display: flex; align-items: center; height: calc(var(--m) * .68); margin: calc(var(--m) * .16) 0; padding-right: calc(var(--m) * .3); border-radius: 999px;
    background: var(--plaque); color: var(--mot); box-shadow: 0 .8vh 2vh rgba(0,0,0,.45), inset 0 0 0 .25vh rgba(255,255,255,.35); }
  .role.jury { --metal: conic-gradient(from 210deg, #fff4bf, #e9bb4c, #a8721b, #ffe28f, #c58f2b, #fff0b0, #fff4bf); --plaque: linear-gradient(135deg, #ffe28f, #d9a53a 55%, #b57d20); --mot: #2c1d04; --encre: #2c1d04; }
  .medaille { flex: none; display: grid; place-items: center; width: var(--m); height: var(--m); margin-right: calc(var(--m) * .14); border-radius: 50%; color: var(--encre);
    background: var(--metal); box-shadow: 0 .5vh 1.4vh rgba(0,0,0,.45), inset 0 0 0 .35vh rgba(255,255,255,.55); }
  .medaille :global(svg) { width: 58%; height: 58%; }
  .role b { font-size: calc(var(--m) * .44); font-weight: 900; line-height: 1; }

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
  .gerbe { position: absolute; left: 50%; top: 24%; width: 245vh; height: 245vh; margin: -122.5vh 0 0 -122.5vh; opacity: 0;
    background: repeating-conic-gradient(from 0deg, #ff4fa3 0 1.2deg, transparent 1.2deg 3deg, #ffd25a 3deg 3.8deg, transparent 3.8deg 5.5deg, #5ad1ff 5.5deg 6.6deg, transparent 6.6deg 8.4deg, #8cff8a 8.4deg 9.2deg, transparent 9.2deg 11deg, #b48cff 11deg 12deg, transparent 12deg 14deg);
    -webkit-mask-image: radial-gradient(circle, #000 0%, rgba(0,0,0,.9) 20%, transparent 52%); mask-image: radial-gradient(circle, #000 0%, rgba(0,0,0,.9) 20%, transparent 52%); animation: gerbe var(--t) both; }
  @keyframes gerbe { 0%, 29.8% { opacity: 0; transform: scale(.25) } 31% { opacity: 1 } 35% { opacity: .9; transform: scale(1) rotate(8deg) } 39%, 100% { opacity: 0; transform: scale(1.3) rotate(14deg) } }

  /* la carte : argent (public) par défaut, or pour le jury */
  .carte { --cadre: conic-gradient(from 210deg, #fff, #c9ced6, #8c939e, #eef1f5, #a9b0ba, #f7f8fa, #fff); --dos: linear-gradient(155deg, #23272f, #808a98 45%, #1c1f25);
    --halo: rgba(200,210,230,.4); --pastille: linear-gradient(135deg,#f3f5f8,#a9b0ba); --encre: #1b2028;
    position: absolute; left: 50%; top: 50%; width: 50vh; height: 71.1vh; margin: -35.55vh 0 0 -25vh; perspective: 155vh; z-index: 5;
    animation: carte var(--t) both; animation-delay: var(--dl, 0ms); }
  .carte.jury { --cadre: conic-gradient(from 210deg, #fff4bf, #e9bb4c, #a8721b, #ffe28f, #c58f2b, #fff0b0, #fff4bf); --dos: linear-gradient(155deg, #3f2a07, #b5832a 45%, #2e1f05);
    --halo: rgba(255,200,90,.45); --pastille: linear-gradient(135deg,#ffe28f,#c58f2b); --encre: #2c1d04; }
  @keyframes carte {
    0%, 30% { opacity: 0; transform: translate(var(--ex), 36.7vh) scale(calc(var(--sz) * .6)) }
    31% { opacity: 1 }
    36% { transform: translate(var(--ex), -2.2vh) scale(var(--sz)); animation-timing-function: ease-out }
    38% { transform: translate(var(--ex), 0) scale(var(--sz)) }
    76% { transform: translate(var(--ex), 0) scale(var(--sz)) rotate(0); opacity: 1; animation-timing-function: cubic-bezier(.5,0,.25,1) }
    86% { transform: translate(var(--vx), var(--vy)) scale(var(--vs)) rotate(var(--vr)); opacity: 1 }
    86.6%, 100% { transform: translate(var(--vx), var(--vy)) scale(var(--vs)) rotate(var(--vr)); opacity: 0 }
  }
  .tourne { position: absolute; inset: 0; transform-style: preserve-3d; animation: tourne var(--t) both; animation-delay: var(--dl, 0ms); }
  @keyframes tourne {
    0%, 37% { transform: rotateY(180deg) } 41% { transform: rotateY(198deg) rotateX(3deg) } 44.5% { transform: rotateY(156deg) rotateX(-4deg) } 47.5% { transform: rotateY(185deg) rotateX(2deg) }
    48.5% { transform: rotateY(180deg); animation-timing-function: cubic-bezier(.55,0,.2,1) } 52.5% { transform: rotateY(0) }
    58% { transform: rotateY(-6deg) rotateX(2deg) } 65% { transform: rotateY(5deg) rotateX(-2deg) } 72% { transform: rotateY(-3deg) } 76%, 100% { transform: rotateY(0) }
  }
  .face, .dos { position: absolute; inset: 0; border-radius: 2.4vh; backface-visibility: hidden; -webkit-backface-visibility: hidden; overflow: hidden;
    padding: .8vh; background: var(--cadre); box-shadow: 0 2.8vh 6.7vh rgba(0,0,0,.55), 0 0 4.4vh var(--halo); }
  .dos { transform: rotateY(180deg); }
  .dos .int { position: absolute; inset: .8vh; border-radius: 1.8vh; display: grid; place-items: center;
    background: linear-gradient(115deg, transparent 20%, rgba(255,255,255,.18) 30%, transparent 40%), repeating-linear-gradient(120deg, rgba(255,255,255,.05) 0 1.6vh, transparent 1.6vh 3.3vh), var(--dos); }
  .logo-dos { font-size: 20vh; line-height: 1; }
  .dos i { position: absolute; bottom: 15.6vh; font-style: normal; font-weight: 800; letter-spacing: .25em; font-size: 1.8vh; color: rgba(255,255,255,.75); }
  .face::after, .dos::after { content: ''; position: absolute; inset: 0; border-radius: 2.4vh; pointer-events: none; padding: .35vh;
    background: conic-gradient(from 0deg, #ff6fb5, #ffd36f, #8cff9e, #6fd8ff, #a78bff, #ff6fb5);
    -webkit-mask: linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0); -webkit-mask-composite: xor; mask-composite: exclude; opacity: .8; }
  .photo { position: absolute; inset: .8vh; border-radius: 1.8vh; overflow: hidden; background: #2a2f47; }
  .photo img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; opacity: 0; transition: opacity .2s; }
  .photo img.vue { opacity: 1; }
  .initiale { position: absolute; inset: 0; display: grid; place-items: center; font-size: 26vh; font-weight: 200; color: rgba(255,255,255,.92);
    background: radial-gradient(circle at 50% 35%, hsl(var(--teinte) 50% 52%), hsl(var(--teinte) 50% 28%)); }
  .degrade { position: absolute; inset: auto .8vh .8vh .8vh; height: 52%; border-radius: 0 0 1.8vh 1.8vh; background: linear-gradient(transparent, rgba(8,6,16,.88) 62%); }
  .coin-haut { position: absolute; left: 2.4vh; right: 2.4vh; top: 2vh; display: flex; justify-content: space-between; align-items: flex-start; gap: 1vh;
    font-size: 1.6vh; font-weight: 700; color: #fff; text-shadow: 0 1px 4px rgba(0,0,0,.6); }
  .logo-coin { font-size: 5.5vh; line-height: 1; }
  .bas { position: absolute; left: 0; right: 0; bottom: 4.4vh; text-align: center; padding: 0 2vh; }
  .prenom { font-size: 6.9vh; font-weight: 900; color: #fff; text-shadow: 0 .3vh 1.3vh rgba(0,0,0,.6); line-height: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .pastille { display: inline-block; margin-top: 1.3vh; padding: .6vh 2vh; border-radius: 999px; font-size: 2.3vh; font-weight: 900; color: var(--encre); background: var(--pastille); }
  .reflet { position: absolute; inset: 0; pointer-events: none; mix-blend-mode: overlay; background-size: 260% 100%; animation: reflet var(--t) both;
    background-image: linear-gradient(112deg, transparent 32%, rgba(255,255,255,.85) 44%, rgba(255,120,220,.5) 50%, rgba(120,220,255,.45) 55%, transparent 66%); }
  @keyframes reflet { 0%, 38% { background-position: 130% 0 } 46% { background-position: -40% 0 } 54% { background-position: 130% 0 } 63% { background-position: -40% 0 } 64% { background-position: 130% 0 } 72%, 100% { background-position: -40% 0 } }

  /* « Bienvenue … » sur l'album, après le collage (à gauche du QR) */
  .bienvenue { position: absolute; left: 4vw; right: calc(min(26vh, 20vw) + 8vmin); bottom: 4vh; z-index: 6; text-align: center; opacity: 0; animation: bienvenue var(--t) both; }
  .bienvenue span { display: inline-block; padding: 1.6vh 3.8vh; border-radius: 999px; font-size: 4.4vh; font-weight: 900; color: #fff;
    background: linear-gradient(100deg, #24206b, #4d2a8a 45%, #c23c86); box-shadow: 0 1.1vh 3.3vh rgba(60,20,60,.35), 0 0 0 .45vh #f2c94c; }
  @keyframes bienvenue { 0%, 85% { opacity: 0; transform: translateY(3.3vh) scale(.9) } 88% { opacity: 1; transform: translateY(0) scale(1.04) } 90% { transform: scale(1) } 97% { opacity: 1 } 100% { opacity: 0 } }

  .qr-arrivee { position: fixed; right: 3vmin; bottom: 3vmin; z-index: 46; width: min(26vh, 20vw);
    padding: calc(min(26vh, 20vw) * 0.07); border-radius: 1.4vmin; background: #fff;
    display: flex; flex-direction: column; align-items: center; gap: 0.6vh; box-shadow: 0 1vh 3vh rgba(0, 0, 0, 0.45); }
  .qr-arrivee img { display: block; width: 100%; height: auto; image-rendering: pixelated; }
  .qr-arrivee span { font-size: clamp(0.7rem, 2vh, 1.1rem); font-weight: 700; color: #120f22; }

  @media (prefers-reduced-motion: reduce) {
    .bande, .gerbe, .trainees, .lasers { display: none; }
    .tourne { animation: none; transform: none; }
    .dos { display: none; }
  }
</style>
