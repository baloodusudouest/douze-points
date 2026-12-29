<script>
  // 1.59 : une scène en volume, plein écran, par-dessus l'écran habituel (lib/spectacles). `donnees` : la soirée vue par les scènes
  // (spectacles/donnees.js) ; `quand()` rend { m, t, ecrire } (le moment, son heure en secondes), ou null (on garde la dernière image) ;
  // `portraits` : [{ id, portrait }] ; `qr` : son adresse ; `scenes` : celles à préparer d'avance. `onpret` : la première image est là.
  import { onMount } from 'svelte'
  import { prefersReducedMotion } from 'svelte/motion'
  import { chargerPortraits } from './dessinPhotos.js'
  import { E } from './habillage.js'
  import { images } from './spectacles/index.js'
  import { casse, envoyerVue, preparer } from './spectacles/direct.svelte.js'
  let { donnees, quand, portraits = [], qr = null, scenes = [], onpret = () => {}, nom = 'spectacle' } = $props()
  let boite = $state(null), pret = $state(false), moment = $state('')
  const lent = globalThis.__DOUZE_POINTS_SPECTACLE?.lent ?? true          // les tests d'écran, sans carte graphique : pas de mesure
  const image = (src) => new Promise((ok) => { if (!src) return ok(null); const i = new Image(); i.onload = () => ok(i); i.onerror = () => ok(null); i.src = src })

  onMount(() => {
    let fini = false, boucle = 0, avant = 0, mesures = [], derniere = null, vu = 0
    ;(async () => {
      const m = await preparer(E.decor.scene)
      if (!m || fini) return
      try {
        const [p, q] = await Promise.all([chargerPortraits(portraits), image(qr)])
        m.charger(donnees, await images(donnees, { portraits: p, qr: q }))
        if (fini) return
        boite.append(m.g, m.d)
        for (const c of [m.g, m.d]) c.style.cssText = 'position:absolute;inset:0;width:100%;height:100%'
        const calme = prefersReducedMotion.current
        // 1.60 : la première scène est prête (images sur la carte graphique, programmes) avant que son heure commence
        const premiere = quand()?.m
        if (lent && premiere !== undefined) await m.chauffer(premiere).catch(() => {})
        if (fini) return
        const tour = (ms) => {
          if (fini) return
          boucle = requestAnimationFrame(tour)
          // 1.59.1 : trente images par seconde, régulières, et la carte graphique garde de quoi envoyer l'image à la télé
          if (ms - vu < (calme ? 400 : lent ? 30 : 0)) return
          vu = ms
          const q = quand() ?? derniere
          if (!q) return
          try {
            if (m.perdu) throw new Error('la carte graphique a lâché')
            m.peindre(q.m, q.t, ms / 1000, { passe: !calme, ecrire: q.ecrire, propre: q.propre ?? true })
          } catch (e) { fini = true; cancelAnimationFrame(boucle); casse(e.message); return }
          derniere = q
          if (!pret) { pret = true; onpret() }
          if (moment !== String(q.m)) moment = String(q.m)
          mesurer(m, ms - avant); avant = ms
          envoyerVue(m, ms)
        }
        // les scènes suivantes se préparent pendant la première : pas d'arrêt sur image au moment où elles arrivent
        boucle = requestAnimationFrame(tour)
        for (const s of lent ? scenes : []) { await new Promise((ok) => setTimeout(ok, 700)); if (fini) return; await m.chauffer(s, () => new Promise((ok) => setTimeout(ok, 40))).catch(() => {}) }
      } catch (e) { if (!fini) casse(e.message) }
    })()
    // trop lent : une image plus petite, puis l'écran habituel
    function mesurer(m, d) {
      if (!lent || calmeOuCache() || d > 2000) { mesures = []; return }
      mesures.push(d)
      if (mesures.length < 45) return
      const tri = mesures.sort((a, b) => a - b), s = tri[22]
      mesures = []
      // une image sur huit en retard se voit déjà à la télé
      if ((s > 42 || tri[39] > 58) && m.largeur > 720) m.taille(m.largeur > 960 ? 960 : 720)
      else if (s > 140) { fini = true; casse('trop lent sur cet ordinateur') }
    }
    const calmeOuCache = () => document.hidden || prefersReducedMotion.current
    return () => { fini = true; cancelAnimationFrame(boucle) }
  })
</script>

<div bind:this={boite} class="boite" class:pret data-spectacle={nom} data-moment={moment} aria-hidden="true"></div>

<style>
  .boite { position: absolute; inset: 0; z-index: 60; overflow: hidden; pointer-events: none; visibility: hidden; background: #04040c; }
  .boite.pret { visibility: visible; }
</style>
