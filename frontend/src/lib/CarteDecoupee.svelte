<script>
  // 1.50 (demande du propriétaire du 25/12/2026) : l'arrivée d'un invité, carte au cœur prédécoupé. Elle sort du sachet, se
  // retourne, le cœur s'en détache et vole jusqu'à sa place ; la carte percée tombe. `modele` :
  //   photo       (« A », choisie par lui) la photo remplit la carte, une lumière découpe le cœur dedans
  //   collection  (« B ») la photo est dans le cœur seulement, qui bat deux fois et saute en tournant
  // Deux éléments superposés (la carte percée, le cœur) font les mêmes mouvements jusqu'à la découpe. `style` : lib/Sachet.svelte.
  import Star from '@lucide/svelte/icons/star'
  import Users from '@lucide/svelte/icons/users'
  import { tenir } from './tenir.js'
  import Logo from '$lib/Logo.svelte'
  import { E } from './habillage.js'
  import { COEUR_CSS, COEUR_SVG, MOTIF_SVG, teintes } from './coeurs.js'
  let { c, modele = 'photo', detachement = 'lumiere', style = '' } = $props()
  let vue = $state(null)
  const initiale = (p) => (p || '?').trim().charAt(0).toUpperCase() || '?'
  // la découpe, en vh : carte de 50 × 71,1 ; cœur de 42 à 4 du bord et 6,05 du haut
  let k = 0
  const DECOUPE = COEUR_SVG.replace(/-?\d+(\.\d+)?/g, (x) => (k++ % 2 ? +x * 0.42 + 6.05 : +x * 0.42 + 4).toFixed(2))
  const url = (svg) => `url("data:image/svg+xml,${encodeURIComponent(svg)}")`
  const TROU = url(`<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 50 71.1' preserveAspectRatio='none'><path fill-rule='evenodd' d='M0 0H50V71.1H0Z${DECOUPE}'/></svg>`)
  const SEMIS = url(`<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 200 200'><g fill='white'><path transform='translate(22 22) scale(.5)' d='${MOTIF_SVG}'/><path transform='translate(122 122) scale(.5)' d='${MOTIF_SVG}'/><path transform='translate(136 36) scale(.22)' d='${MOTIF_SVG}'/><path transform='translate(36 136) scale(.22)' d='${MOTIF_SVG}'/></g></svg>`)
  const classe = $derived((modele === 'photo' ? 'photo-pleine' : 'collection') + (detachement === 'battement' ? ' bat' : ' coupee') + ' ' + E.carte.sortie)
  const place = $derived(`${style}; --a: ${teintes(c.prenom)[0]}; --b: ${teintes(c.prenom)[1]}; --semis: ${SEMIS}`)
</script>

<!-- la carte, percée ; elle tombe quand le cœur s'en va -->
<div class="carte {classe}" class:jury={c.jury} data-carte={c.prenom} data-role={c.jury ? 'jury' : 'public'} style={place}>
  <div class="tourne">
    <div class="dos" aria-hidden="true"><span class="semis"></span><span class="logo-dos"><Logo sobre /></span>
      <span class="medaille" data-logo-role={c.jury ? 'jury' : 'public'}>{#if c.jury}<Star fill="currentColor" />{:else}<Users />{/if}</span>
      <svg class="pointille" viewBox="0 0 50 71.1"><path d={DECOUPE} /></svg><span class="reflet"></span></div>
    <div class="face" style="mask-image: {TROU}; -webkit-mask-image: {TROU}">
      <div class="dessin"><span class="semis"></span>
        {#if modele === 'photo' && c.portrait && vue === true}<img class="grande-photo" src={c.portrait} alt="" />{/if}
        <span class="ombre"></span>
      </div>
      <div class="bas"><p class="prenom titre-tele" use:tenir={c.prenom}>{c.prenom}</p><p class="pastille">{c.jury ? 'Jury' : 'Public'}</p></div>
      <span class="reflet" aria-hidden="true"></span>
    </div>
  </div>
</div>
<!-- le cœur : posé dans le trou de la carte, il s'en détache et vole jusqu'à sa place -->
<div class="carte envol {classe}" data-coeur-carte={c.prenom} class:jury={c.jury} style={place}>
  <div class="tourne"><div class="recto"><div class="elan">
    <div class="coeur" style="clip-path: {COEUR_CSS}"><div class="photo" style="clip-path: {COEUR_CSS}">
      {#if c.portrait && vue !== false}
        <img src={c.portrait} alt="" class:vue={vue === true} onload={() => (vue = true)} onerror={() => (vue = false)} />
      {/if}
      {#if vue !== true}<span class="initiale">{initiale(c.prenom)}</span>{/if}
      <span class="reflet" aria-hidden="true"></span>
    </div></div></div>
    <svg class="pointille" viewBox="0 0 50 71.1"><path d={DECOUPE} /></svg>
    <svg class="coupe" viewBox="0 0 50 71.1"><path class="ligne" d={DECOUPE} pathLength="1" /><path class="lame" d={DECOUPE} pathLength="1" /></svg>
  </div></div>
</div>

<style>
  /* la carte et son cœur prédécoupé : deux éléments superposés, mêmes mouvements jusqu'à la découpe (8,2 – 9,2 s) */
  .carte { --cadre: var(--e-cadre-public, linear-gradient(135deg, #fffdf8, #dfe3ea 50%, #fffaf2)); --pastille: linear-gradient(135deg,#f3f5f8,#c3c9d2);
    position: absolute; left: 50%; top: 50%; width: 50vh; height: 71.1vh; margin: -35.55vh 0 0 -25vh; perspective: 155vh; z-index: 5; transform-origin: 50% 27.05vh;
    animation: carte var(--t) both; animation-delay: var(--dl, 0ms); }
  .carte.jury { --cadre: var(--e-cadre-jury, linear-gradient(135deg, #ffe9a8, #ffc93c 45%, #d99413)); --pastille: linear-gradient(135deg,#ffe28f,var(--e-or,#ffc93c)); }
  .envol { z-index: 6; animation-name: envol; }
  @keyframes carte {
    0%, 30% { opacity: 0; transform: translate(var(--ex), calc(var(--ey, 0px) + 36vh)) scale(calc(var(--sz) * .6)) }
    31% { opacity: 1 }
    36% { transform: translate(var(--ex), calc(var(--ey, 0px) + -2.2vh)) scale(var(--sz)); animation-timing-function: ease-out }
    38%, 71% { transform: translate(var(--ex), calc(var(--ey, 0px) + 0px)) scale(var(--sz)); animation-timing-function: ease-out }
    72.5% { transform: translate(var(--ex), calc(var(--ey, 0px) + 1.6vh)) scale(calc(var(--sz) * .97)) rotate(-1.5deg); animation-timing-function: cubic-bezier(.5,0,.9,.5) }
    79% { transform: translate(calc(var(--ex) - 9vh), calc(var(--ey, 0px) + 118vh)) scale(calc(var(--sz) * .92)) rotate(-17deg); opacity: 1 }
    79.1%, 100% { opacity: 0; transform: translate(var(--ex), calc(var(--ey, 0px) + 118vh)) }
  }
  .glisse:not(.envol) { animation-name: carte-glisse; } .fond:not(.envol) { animation-name: carte-fond; }
  @keyframes carte-glisse {
    0%, 30% { opacity: 0; transform: translate(var(--ex), calc(var(--ey, 0px) + 36vh)) scale(calc(var(--sz) * .6)) } 31% { opacity: 1 }
    36% { transform: translate(var(--ex), calc(var(--ey, 0px) + -2.2vh)) scale(var(--sz)); animation-timing-function: ease-out }
    38%, 71.5% { transform: translate(var(--ex), calc(var(--ey, 0px) + 0px)) scale(var(--sz)); animation-timing-function: cubic-bezier(.6,0,.9,.4) }
    78.5% { transform: translate(calc(var(--ex) - 125vh), calc(var(--ey, 0px) + 0px)) scale(calc(var(--sz) * .94)) rotate(-5deg); opacity: 1 } 78.6%, 100% { opacity: 0; transform: translate(-125vh, 0) }
  }
  @keyframes carte-fond {
    0%, 30% { opacity: 0; transform: translate(var(--ex), calc(var(--ey, 0px) + 36vh)) scale(calc(var(--sz) * .6)) } 31% { opacity: 1 }
    36% { transform: translate(var(--ex), calc(var(--ey, 0px) + -2.2vh)) scale(var(--sz)); animation-timing-function: ease-out }
    38%, 71.5% { transform: translate(var(--ex), calc(var(--ey, 0px) + 0px)) scale(var(--sz)); opacity: 1 } 78%, 100% { transform: translate(var(--ex), calc(var(--ey, 0px) + 0px)) scale(calc(var(--sz) * .8)); opacity: 0 }
  }
  @keyframes envol {
    0%, 30% { opacity: 0; transform: translate(var(--ex), calc(var(--ey, 0px) + 36vh)) scale(calc(var(--sz) * .6)) }
    31% { opacity: 1 }
    36% { transform: translate(var(--ex), calc(var(--ey, 0px) + -2.2vh)) scale(var(--sz)); animation-timing-function: ease-out }
    38%, 71% { transform: translate(var(--ex), calc(var(--ey, 0px) + 0px)) scale(var(--sz)); animation-timing-function: cubic-bezier(.2,.9,.3,1) }
    73.5% { transform: translate(var(--ex), calc(var(--ey, 0px) + 3vh)) scale(calc(var(--sz) * 1.2)) }
    77.5% { transform: translate(var(--ex), calc(var(--ey, 0px) + 4.5vh)) scale(calc(var(--sz) * 1.16)); opacity: 1; animation-timing-function: cubic-bezier(.5,0,.25,1) }
    86% { transform: translate(var(--vx), calc(var(--vy) + 8.5vh)) scale(calc(var(--vs) * 1.1905)); opacity: 1 }
    86.6%, 100% { transform: translate(var(--vx), calc(var(--vy) + 8.5vh)) scale(calc(var(--vs) * 1.1905)); opacity: 0 }
  }
  .tourne { position: absolute; inset: 0; transform-style: preserve-3d; animation: tourne var(--t) both; animation-delay: var(--dl, 0ms); }
  @keyframes tourne {
    0%, 37% { transform: rotateY(180deg) } 41% { transform: rotateY(198deg) rotateX(3deg) } 44.5% { transform: rotateY(156deg) rotateX(-4deg) } 47.5% { transform: rotateY(185deg) rotateX(2deg) }
    48.5% { transform: rotateY(180deg); animation-timing-function: cubic-bezier(.55,0,.2,1) } 52.5% { transform: rotateY(0) }
    56% { transform: rotateY(-7deg) rotateX(2deg) } 60% { transform: rotateY(5deg) rotateX(-1deg) } 63.5%, 100% { transform: rotateY(0) }
  }
  .face, .dos, .recto { position: absolute; inset: 0; backface-visibility: hidden; -webkit-backface-visibility: hidden; }
  .face, .dos { border-radius: var(--e-arrondi, 2.4vh); overflow: hidden; background: var(--cadre); }
  .face { mask-size: 100% 100%; -webkit-mask-size: 100% 100%; }
  .dos { transform: rotateY(180deg); color: var(--e-encre, #1a1210); }
  .semis { position: absolute; inset: 0; background: var(--semis) 0 0 / 9vh 9vh; opacity: var(--e-semis, .16); }
  .dos .semis { opacity: .5; }
  .logo-dos { position: absolute; left: 0; right: 0; top: 14vh; display: grid; justify-items: center; font-size: 17vh; line-height: 1; }
  .logo-dos :global(g) { stroke: var(--e-encre, #1a1210); }
  .medaille { position: absolute; left: 50%; bottom: 6.5vh; width: 8vh; height: 8vh; margin-left: -4vh; }
  .medaille :global(svg) { width: 100%; height: 100%; }
  .dessin { position: absolute; inset: .9vh; border-radius: max(0px, calc(var(--e-arrondi, 2.4vh) - .8vh)); overflow: hidden; background: linear-gradient(160deg, var(--a), var(--b)); }
  .collection .dessin { background: linear-gradient(160deg, var(--b), color-mix(in oklab, var(--b) 45%, #0d0610)); }
  .grande-photo { position: absolute; left: 50%; top: -.9vh; width: 71.1vh; height: 71.1vh; max-width: none; margin-left: -35.55vh; object-fit: cover; }
  .ombre { position: absolute; inset: auto 0 0; height: 46%; background: linear-gradient(transparent, rgba(12,6,15,.9) 66%); }
  .collection .ombre { display: none; }
  .elan { position: absolute; left: 4vh; top: 6.05vh; width: 42vh; height: 42vh; }
  .bat .elan { animation: elan var(--t) both; animation-delay: var(--dl, 0ms); }
  /* B : le cœur bat deux fois dans la carte, puis saute en tournant */
  @keyframes elan { 0%, 64% { transform: none } 65.5% { transform: scale(1.06) } 67% { transform: none } 68.2% { transform: scale(1.09) } 69.8% { transform: scale(.98) } 71% { transform: rotateY(0) } 77.5%, 100% { transform: rotateY(360deg) } }
  .coeur { position: absolute; inset: 0; background: var(--cadre); }
  .photo { position: absolute; inset: 2.2%; overflow: hidden; background: linear-gradient(150deg, var(--a), var(--b)); }
  .photo img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; opacity: 0; }
  .photo img.vue { opacity: 1; }
  /* A : le cœur est découpé dans la grande photo ; en volant, la photo se recadre sur le visage entier */
  .photo-pleine .photo img { animation: recadre var(--t) both; animation-delay: var(--dl, 0ms); }
  @keyframes recadre { 0%, 74% { transform: translateY(21.2%) scale(1.771); animation-timing-function: ease-in-out } 85%, 100% { transform: none } }
  .initiale { position: absolute; inset: 0 0 12%; display: grid; place-items: center; font-family: var(--e-police, Gloock), Georgia, serif; font-weight: var(--e-graisse, 400); font-size: 18vh; line-height: 1; color: var(--e-texte,#fffaf2); }
  .pointille, .coupe { position: absolute; inset: 0; width: 100%; height: 100%; overflow: visible; fill: none; }
  .pointille path { stroke: var(--e-pointilles, #fffaf2); stroke-width: .42; stroke-dasharray: 1.1 .8; }
  .dos .pointille path { stroke: var(--e-encre, #1a1210); opacity: .7; }
  .envol .pointille { filter: drop-shadow(0 0 .3vh #0008); animation: finit var(--t) linear both; animation-delay: var(--dl, 0ms); }
  @keyframes finit { 0%, 70.5% { opacity: 1 } 71.5%, 100% { opacity: 0 } }
  .coupe path { stroke: #fff; stroke-linecap: round; animation: ligne var(--t) linear both; animation-delay: var(--dl, 0ms); }
  .coupe .ligne { stroke-width: .5; stroke-dasharray: 1 1; filter: drop-shadow(0 0 .8vh #ffd98a); }
  .coupe .lame { stroke: color-mix(in srgb, var(--e-lumiere, #ffc93c) 60%, white); stroke-width: 1.3; stroke-dasharray: .035 2; filter: drop-shadow(0 0 1.2vh var(--e-lumiere, #ffc93c)) drop-shadow(0 0 .5vh #fff); animation-name: lame; }
  .bat .coupe { display: none; }
  @keyframes ligne { 0%, 62.9% { stroke-dashoffset: 1; opacity: 0 } 63% { stroke-dashoffset: 1; opacity: 1 } 70.5% { stroke-dashoffset: 0; opacity: 1 } 72.5%, 100% { stroke-dashoffset: 0; opacity: 0 } }
  @keyframes lame { 0%, 62.9% { stroke-dashoffset: 0; opacity: 0 } 63% { stroke-dashoffset: 0; opacity: 1 } 70.5% { stroke-dashoffset: -1; opacity: 1 } 71.2%, 100% { stroke-dashoffset: -1; opacity: 0 } }
  .bas { position: absolute; left: 0; right: 0; top: 49.5vh; padding: 0 2.5vh; text-align: center; }
  .prenom { font-size: 9vh; line-height: 1.12; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .pastille { display: inline-block; margin-top: .6vh; padding: .5vh 2.4vh; border-radius: 999px; font-size: 2.7vh; font-weight: 650; color: var(--e-encre, #1a1210); background: var(--pastille); }
  .reflet { position: absolute; inset: 0; pointer-events: none; mix-blend-mode: overlay; background-size: 260% 100%; animation: reflet var(--t) both;
    background-image: linear-gradient(112deg, transparent 32%, rgba(255,255,255,.85) 44%, rgba(255,120,220,.5) 50%, rgba(120,220,255,.45) 55%, transparent 66%); }
  @keyframes reflet { 0%, 38% { background-position: 130% 0 } 46% { background-position: -40% 0 } 54% { background-position: 130% 0 } 63% { background-position: -40% 0 } 64% { background-position: 130% 0 } 72%, 100% { background-position: -40% 0 } }

  @media (prefers-reduced-motion: reduce) {
    .tourne { animation: none; transform: none; }
    .dos { display: none; }
  }
</style>
