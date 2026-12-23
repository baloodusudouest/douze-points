<script>
  // 1.43 : le fond animé du dévoilement (lib/fond.js), que la Hue Sync Box recopie sur les lampes. `d` : le dévoilement lu ;
  // `ms` : rend où en est la musique (ms), ou null (pause : le drapeau ondule encore, l'histoire attend). Sans `d` : tout en
  // rose (les jumeaux). `leger` : image plus petite (téléphone, miniature de la télécommande).
  import { untrack } from 'svelte'
  import { prefersReducedMotion } from 'svelte/motion'
  import { bandes, etatFond, peintreFond, planFond, tissu } from './fond.js'
  import { chargerDrapeaux } from './drapeaux.js'
  import { codePays } from './pays.js'
  let { d = null, ms = () => null, leger = false } = $props()
  const [L, H] = untrack(() => (leger ? [320, 180] : [640, 360]))
  const ROSES = { de: 'rose', vers: 'rose', passage: 1, force: 0.95, teinte: [255, 255, 255], dose: 0 }
  let toile = $state(null)
  const plan = $derived(d ? planFond(d) : null)
  let prets = $state(0)
  const tissus = new Map()                               // chanson → drapeau prêt à onduler

  const codes = untrack(() => new Map((d?.chansons ?? []).map((c) => [c.id, codePays(c.pays, c.code_pays)])))
  chargerDrapeaux([...new Set([...codes.values()].filter(Boolean))], { largeur: L, hauteur: H }).then((images) => {
    for (const [id, code] of codes) {
      const c = images.get(code)
      if (c) tissus.set(id, tissu(c.getContext('2d').getImageData(0, 0, L, H).data, L, H))
    }
    prets = tissus.size
  }).catch(() => {})                                     // sans image : les bandes de couleur du serveur
  const secours = new Map()
  function tissuDe(id) {
    if (tissus.has(id)) return tissus.get(id)
    if (!secours.has(id)) secours.set(id, bandes(d?.bords.drapeaux[id]))
    return secours.get(id)
  }

  $effect(() => {
    if (!toile) return
    const g = toile.getContext('2d'), peindre = peintreFond(L, H), image = g.createImageData(L, H)
    let boucle = 0, dernier = 0, t = null
    const tour = (h) => {
      boucle = requestAnimationFrame(tour)
      if (h - dernier < (leger ? 60 : 30)) return        // 30 images par seconde : la Sync Box n'en lit pas plus
      dernier = h
      const calme = prefersReducedMotion.current
      t = ms() ?? t
      if (plan && t === null) return
      image.data.set(peindre(plan ? etatFond(t / 1000, plan, { calme }) : ROSES, tissuDe, calme ? 0 : h / 1000))
      g.putImageData(image, 0, 0)
    }
    boucle = requestAnimationFrame(tour)
    return () => cancelAnimationFrame(boucle)
  })
</script>

<canvas bind:this={toile} width={L} height={H} aria-hidden="true" data-fond data-drapeaux={prets}></canvas>

<style>
  canvas { pointer-events: none; position: absolute; inset: 0; width: 100%; height: 100%; }
</style>
