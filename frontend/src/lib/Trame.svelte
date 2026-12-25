<script module>
  // Le dernier décor peint, gardé d'un écran à l'autre : le suivant part de là (l'onde de `passer`).
  let dernier = null            // { ch, le }
</script>
<script>
  // 1.48 : le décor de tous les écrans de la télé (lib/coeurs.js). Les cœurs s'écartent autour des éléments marqués `data-trou`
  // (`data-trou="droit"` : un tableau) dans l'élément parent : rien à mesurer à la main, même si un texte change de longueur.
  // `dessin(h, age)` : les réglages de `champTrame` à l'heure h, `age` secondes après `cle` ; ou un champ déjà rempli (`peint`).
  // `cle` change : une onde fait passer de l'ancien décor au nouveau. Mouvement réduit : une image fixe, refaite au changement.
  import { prefersReducedMotion } from 'svelte/motion'
  import { champTrame, copier, nouveauChamp, passer, peintreCoeurs, PASSAGE_S } from './coeurs.js'
  let { dessin = () => ({}), cle = '', leger = false, nom = 'trame', vite = false } = $props()
  let toile = $state(null)
  let change = 0, avant = null, cleVue

  function lireTrous(parent, cadre) {
    const L = cadre.width || 1, H = cadre.height || 1
    return [...parent.querySelectorAll('[data-trou]')].map((e) => {
      const r = e.getBoundingClientRect()
      return r.width && r.height ? { x: (r.left - cadre.left) / L, y: (r.top - cadre.top) / H, l: r.width / L, h: r.height / H, droit: e.dataset.trou === 'droit' } : null
    }).filter(Boolean)
  }
  $effect(() => {
    if (!toile) return
    const peindre = peintreCoeurs(toile), ch = nouveauChamp(), calme = prefersReducedMotion.current
    let boucle = 0, vu = -1000, mesure = -1000, trous = []
    const tour = (ms) => {
      boucle = requestAnimationFrame(tour)
      if (ms - vu < (calme ? 400 : leger ? 60 : 30)) return
      vu = ms
      if (ms - mesure > 120) { mesure = ms; trous = lireTrous(toile.parentElement, toile.getBoundingClientRect()) }
      const s = performance.now() / 1000
      if (cleVue !== cle) { avant = dernier && s - dernier.le < 1.5 ? dernier.ch : null; change = s; cleVue = cle }
      const age = s - change, h = calme ? 0 : s, o = dessin(h, age)
      toile.dataset.scene = o.scene ?? ''
      if (o.peint) o.peint(ch, trous)
      else champTrame(ch, h, { ...o, trous: [...(o.trous ?? []), ...trous], ondes: calme ? [] : o.ondes })
      if (!calme && age < PASSAGE_S) passer(avant, ch, age, vite)
      dernier = { ch: age < PASSAGE_S && !calme ? copier(ch) : ch, le: s }
      peindre(ch)
    }
    boucle = requestAnimationFrame(tour)
    return () => { cancelAnimationFrame(boucle); if (dernier) dernier = { ...dernier, ch: copier(dernier.ch) } }
  })
</script>

<canvas bind:this={toile} width={leger ? 640 : 1280} height={leger ? 360 : 720} aria-hidden="true" data-coeurs={nom}></canvas>

<style>
  canvas { pointer-events: none; position: absolute; inset: 0; width: 100%; height: 100%; }
</style>
