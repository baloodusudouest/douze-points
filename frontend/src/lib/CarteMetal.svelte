<script>
  // L'arrivée d'un invité, carte « argent et or » (1.19 à 1.47, de retour en 1.50 au choix de l'hôte) : une carte de collection
  // entière, argent (public) ou or (jury), qui vole jusqu'au cœur de l'invité. `style` : donné par lib/Sachet.svelte.
  import Star from '@lucide/svelte/icons/star'
  import Users from '@lucide/svelte/icons/users'
  import { tenir } from './tenir.js'
  import Logo from '$lib/Logo.svelte'
  let { c, titre = '', style = '' } = $props()
  let vue = $state(null)
  const initiale = (p) => (p || '?').trim().charAt(0).toUpperCase() || '?'
  function teinte(p) { let h = 0; for (const x of p || '') h = (h * 31 + x.charCodeAt(0)) % 360; return h }
</script>

<!-- .carte : opacité, montée, vol vers la case ; .tourne : le retournement (une opacité sur l'élément 3D l'aplatit) -->
<div class="carte" class:jury={c.jury} data-carte={c.prenom} data-role={c.jury ? 'jury' : 'public'}
     style="--teinte: {teinte(c.prenom)}; {style}">
  <div class="tourne">
    <div class="dos" aria-hidden="true"><div class="int"><span class="logo-dos"><Logo /></span><i>DOUZE POINTS</i>
      <div class="role" data-logo-role={c.jury ? 'jury' : 'public'}>
        <span class="medaille">{#if c.jury}<Star fill="currentColor" />{:else}<Users />{/if}</span><b>{c.jury ? 'Jury' : 'Public'}</b>
      </div></div><span class="reflet"></span></div>
    <div class="face">
      <div class="photo">
        {#if c.portrait && vue !== false}
          <img src={c.portrait} alt="" class:vue={vue === true}
               onload={() => (vue = true)} onerror={() => (vue = false)} />
        {/if}
        {#if vue !== true}<span class="initiale">{initiale(c.prenom)}</span>{/if}
      </div>
      <div class="degrade"></div>
      <div class="coin-haut"><span>{titre}</span><span class="logo-coin"><Logo /></span></div>
      <div class="bas"><p class="prenom" use:tenir={c.prenom}>{c.prenom}</p><p class="pastille">{c.jury ? 'Jury' : 'Public'}</p></div>
      <span class="reflet" aria-hidden="true"></span>
    </div>
  </div>
</div>

<style>
  /* 1.38 : le logo Jury (or) ou Public (argent) au dos de la carte (1.36 : sur le sachet) */
  .role { --m: 11vh; --metal: conic-gradient(from 210deg, #fff, #c9ced6, #8c939e, #eef1f5, #a9b0ba, #f7f8fa, #fff); --plaque: linear-gradient(135deg, #2b303a, #4d5563 55%, #23272f); --mot: #f3f5f8; --encre: #1b2028;
    position: absolute; bottom: 4.6vh; display: flex; align-items: center; height: calc(var(--m) * .68); padding-right: calc(var(--m) * .3); border-radius: 999px;
    background: var(--plaque); color: var(--mot); box-shadow: 0 .8vh 2vh rgba(0,0,0,.45), inset 0 0 0 .25vh rgba(255,255,255,.35); }
  .carte.jury .role { --metal: conic-gradient(from 210deg, #fff4bf, #e9bb4c, #a8721b, #ffe28f, #c58f2b, #fff0b0, #fff4bf); --plaque: linear-gradient(135deg, #ffe28f, #d9a53a 55%, #b57d20); --mot: #2c1d04; --encre: #2c1d04; }
  .medaille { flex: none; display: grid; place-items: center; width: var(--m); height: var(--m); margin-right: calc(var(--m) * .14); border-radius: 50%; color: var(--encre);
    background: var(--metal); box-shadow: 0 .5vh 1.4vh rgba(0,0,0,.45), inset 0 0 0 .35vh rgba(255,255,255,.55); }
  .medaille :global(svg) { width: 58%; height: 58%; }
  .role b { font-size: calc(var(--m) * .44); font-weight: 900; line-height: 1; }

  /* la carte : argent (public) par défaut, or pour le jury */
  .carte { --cadre: conic-gradient(from 210deg, #fff, #c9ced6, #8c939e, #eef1f5, #a9b0ba, #f7f8fa, #fff); --dos: linear-gradient(155deg, #23272f, #808a98 45%, #1c1f25);
    --halo: rgba(200,210,230,.4); --pastille: linear-gradient(135deg,#f3f5f8,#a9b0ba); --encre: #1b2028;
    position: absolute; left: 50%; top: 50%; width: 50vh; height: 71.1vh; margin: -35.55vh 0 0 -25vh; perspective: 155vh; z-index: 5;
    animation: carte var(--t) both; animation-delay: var(--dl, 0ms); }
  .carte.jury { --cadre: conic-gradient(from 210deg, #fff4bf, #e9bb4c, #a8721b, #ffe28f, #c58f2b, #fff0b0, #fff4bf); --dos: linear-gradient(155deg, #3f2a07, #b5832a 45%, #2e1f05);
    --halo: rgba(255,200,90,.45); --pastille: linear-gradient(135deg,#ffe28f,#c58f2b); --encre: #2c1d04; }
  @keyframes carte {
    0%, 30% { opacity: 0; transform: translate(var(--ex), calc(var(--ey, 0px) + 36.7vh)) scale(calc(var(--sz) * .6)) }
    31% { opacity: 1 }
    36% { transform: translate(var(--ex), calc(var(--ey, 0px) + -2.2vh)) scale(var(--sz)); animation-timing-function: ease-out }
    38% { transform: translate(var(--ex), calc(var(--ey, 0px) + 0px)) scale(var(--sz)) }
    76% { transform: translate(var(--ex), calc(var(--ey, 0px) + 0px)) scale(var(--sz)) rotate(0); opacity: 1; animation-timing-function: cubic-bezier(.5,0,.25,1) }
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

  @media (prefers-reduced-motion: reduce) {
    .tourne { animation: none; transform: none; }
    .dos { display: none; }
  }
</style>
