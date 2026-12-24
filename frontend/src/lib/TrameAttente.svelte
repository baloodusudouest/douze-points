<script>
  // 1.44 : l'écran d'attente de la télé : des vagues de cœurs autour du « 12 » (lib/coeurs.js). `leger` : la miniature de la
  // télécommande. Mouvement réduit : une image fixe.
  import { prefersReducedMotion } from 'svelte/motion'
  import { champAttente, nouveauChamp, peintreCoeurs } from './coeurs.js'
  let { leger = false } = $props()
  let toile = $state(null)
  $effect(() => {
    if (!toile) return
    const peindre = peintreCoeurs(toile), ch = nouveauChamp(), calme = prefersReducedMotion.current
    let boucle = 0, dernier = -1000
    const tour = (h) => {
      if (!calme) boucle = requestAnimationFrame(tour)
      if (h - dernier < (leger ? 60 : 30)) return
      dernier = h
      peindre(champAttente(ch, calme ? 0 : h / 1000))
    }
    boucle = requestAnimationFrame(tour)
    return () => cancelAnimationFrame(boucle)
  })
</script>

<canvas bind:this={toile} width={leger ? 640 : 1280} height={leger ? 360 : 720} aria-hidden="true" data-coeurs="attente"></canvas>

<style>
  canvas { pointer-events: none; position: absolute; inset: 0; width: 100%; height: 100%; }
</style>
