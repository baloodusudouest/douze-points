<script>
  // L'arrivée d'un invité, carte « le cœur seul » (1.48) : la carte est elle-même un cœur, avec le prénom dessous. Choisie dans
  // Réglages › Arrivée des invités ; `style` : place, taille, retard et vol, donnés par lib/Sachet.svelte (dont la durée --t).
  import Star from '@lucide/svelte/icons/star'
  import Users from '@lucide/svelte/icons/users'
  import { tenir } from './tenir.js'
  import Logo from '$lib/Logo.svelte'
  import { COEUR_CSS, teintes } from './coeurs.js'
  let { c, style = '' } = $props()
  let vue = $state(null)                   // la photo : true (chargée), false (pas de photo)
  const initiale = (p) => (p || '?').trim().charAt(0).toUpperCase() || '?'
</script>

<!-- .carte : opacité, montée, vol vers la case ; .tourne : le retournement (une opacité sur l'élément 3D l'aplatit) -->
<div class="carte" class:jury={c.jury} data-carte={c.prenom} data-role={c.jury ? 'jury' : 'public'}
     {style}>
  <div class="tourne">
    <div class="dos" aria-hidden="true" style="clip-path: {COEUR_CSS}"><span class="logo-dos"><Logo sobre /></span>
      <span class="medaille" data-logo-role={c.jury ? 'jury' : 'public'}>{#if c.jury}<Star fill="currentColor" />{:else}<Users />{/if}</span><span class="reflet"></span></div>
    <div class="face" style="clip-path: {COEUR_CSS}">
      <div class="photo" style="clip-path: {COEUR_CSS}; --a: {teintes(c.prenom)[0]}; --b: {teintes(c.prenom)[1]}">
        {#if c.portrait && vue !== false}
          <img src={c.portrait} alt="" class:vue={vue === true}
               onload={() => (vue = true)} onerror={() => (vue = false)} />
        {/if}
        {#if vue !== true}<span class="initiale">{initiale(c.prenom)}</span>{/if}
        <span class="reflet" aria-hidden="true"></span>
      </div>
    </div>
  </div>
  <div class="bas"><p class="prenom titre-tele" use:tenir={c.prenom}>{c.prenom}</p><p class="pastille">{c.jury ? 'Jury' : 'Public'}</p></div>
</div>

<style>
  /* 1.48 : la carte est un cœur : bord crème (public) ou or (jury), la photo dedans, le prénom et le rôle dessous */
  .carte { --cadre: linear-gradient(135deg, #fffdf8, #e4e7ee 50%, #fffaf2); --pastille: linear-gradient(135deg,#f3f5f8,#c3c9d2);
    position: absolute; left: 50%; top: 50%; width: 50vh; height: 50vh; margin: -25vh 0 0 -25vh; perspective: 155vh; z-index: 5;
    animation: carte var(--t) both; animation-delay: var(--dl, 0ms); }
  .carte.jury { --cadre: linear-gradient(135deg, #ffe9a8, #ffc93c 45%, #d99413); --pastille: linear-gradient(135deg,#ffe28f,var(--e-or,#ffc93c)); }
  @keyframes carte {
    0%, 30% { opacity: 0; transform: translate(var(--ex), calc(var(--ey, 0px) + 30vh)) scale(calc(var(--sz) * .6)) }
    31% { opacity: 1 }
    36% { transform: translate(var(--ex), calc(var(--ey, 0px) + -11.5vh)) scale(var(--sz)); animation-timing-function: ease-out }
    38% { transform: translate(var(--ex), calc(var(--ey, 0px) + -9.5vh)) scale(var(--sz)) }
    76% { transform: translate(var(--ex), calc(var(--ey, 0px) + -9.5vh)) scale(var(--sz)) rotate(0); opacity: 1; animation-timing-function: cubic-bezier(.5,0,.25,1) }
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
  .initiale { position: absolute; inset: 0 0 12%; display: grid; place-items: center; font-family: var(--e-police, Gloock), Georgia, serif; font-weight: var(--e-graisse, 400); font-size: 20vh; line-height: 1; color: var(--e-texte,#fffaf2); }
  .bas { position: absolute; left: -20%; right: -20%; top: 101%; text-align: center; animation: bas var(--t) both; animation-delay: var(--dl, 0ms); }
  @keyframes bas { 0%, 50% { opacity: 0; transform: translateY(2vh) } 54% { opacity: 1; transform: none } 75% { opacity: 1 } 78%, 100% { opacity: 0 } }
  .prenom { font-size: 11vh; line-height: 1.12; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .pastille { display: inline-block; margin-top: .8vh; padding: .7vh 2.8vh; border-radius: 999px; font-size: 3vh; font-weight: 650; color: #1a1210; background: var(--pastille); }
  .reflet { position: absolute; inset: 0; pointer-events: none; mix-blend-mode: overlay; background-size: 260% 100%; animation: reflet var(--t) both;
    background-image: linear-gradient(112deg, transparent 32%, rgba(255,255,255,.85) 44%, rgba(255,120,220,.5) 50%, rgba(120,220,255,.45) 55%, transparent 66%); }
  @keyframes reflet { 0%, 38% { background-position: 130% 0 } 46% { background-position: -40% 0 } 54% { background-position: 130% 0 } 63% { background-position: -40% 0 } 64% { background-position: 130% 0 } 72%, 100% { background-position: -40% 0 } }

  @media (prefers-reduced-motion: reduce) {
    .tourne { animation: none; transform: none; }
    .dos { display: none; }
  }
</style>
