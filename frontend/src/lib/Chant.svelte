<script>
  // 1.72 (demande du propriétaire du 31/12/2026) : « On veut les notes ! » : l'écran d'attente du dévoilement. Il reste tant que l'hôte n'a pas
  // lancé depuis la télécommande. Les mots suivent le chant de l'appli (lib/sons.js) ; avec un autre fichier, dont l'appli ne connaît pas le
  // rythme, ils restent tous allumés ; sans son, ils battent la mesure.
  import { onDestroy, onMount } from 'svelte'
  import Trame from '$lib/Trame.svelte'
  import * as sons from '$lib/sons.js'
  let { leger = false } = $props()
  const MOTS = ['On veut', 'On veut', 'les notes !']
  let actif = $state(-1), libre = $state(false)
  let image, debut = 0
  // une phrase par ligne, dans toutes les polices des habillages : la plus large tient dans l'écran
  let bloc = $state(), k = $state(1)
  function tenir() {
    if (!bloc) return
    const large = Math.max(...[...bloc.children].map((x) => x.offsetWidth)) / k
    if (large) k = Math.min(1, (innerWidth * 0.82) / large)
  }
  function suivre() {
    const mot = sons.motDuChant(), p = (((performance.now() - debut) / 1000 / sons.MESURE_CHANT) % 1) * 4
    libre = mot === null
    actif = mot ?? (libre ? -1 : p < 1 ? 0 : p < 2 ? 1 : p < 3.5 ? 2 : -1)
    image = requestAnimationFrame(suivre)
  }
  onMount(() => { debut = performance.now(); suivre(); tenir(); document.fonts?.ready.then(tenir) })
  onDestroy(() => cancelAnimationFrame(image))
</script>

<svelte:window onresize={tenir} />

<div class="chant" role="status" data-chant>
  <Trame {leger} nom="attente" cle="chant" />
  <div class="texte" data-trou>
    <p class="consigne">Tapez dans vos mains en rythme pour lancer le dévoilement</p>
    <p class="mots titre-tele" bind:this={bloc} style:--k={k} aria-label="On veut, on veut, les notes !">
      {#each MOTS as mot, i (i)}<span class:actif={actif === i} class:libre aria-hidden="true">{mot}</span>{/each}
    </p>
  </div>
</div>

<style>
  .chant { position: fixed; inset: 0; display: grid; place-content: center; background: var(--e-nuit,#0b0a09); text-align: center; text-transform: none; }
  .texte { position: relative; max-width: 90vw; }
  .consigne { font-size: clamp(1rem, 4.4vh, 3rem); color: var(--e-doux,#e4d8d1); }
  .mots { display: grid; justify-items: center; margin-top: 2vh; text-transform: uppercase; font-size: calc(min(19vh, 13vw) * var(--k)); }
  .mots span { display: block; white-space: nowrap; opacity: 0.45; transform: scale(0.9); transition: transform 0.28s ease-out, opacity 0.28s ease-out; }
  .mots span.libre { opacity: 1; transform: none; }
  .mots span.actif { opacity: 1; transform: scale(1.06); color: var(--e-or,#ffc93c); transition-duration: 0.05s; }
</style>
