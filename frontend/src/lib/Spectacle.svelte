<script>
  // 1.59 : une scène en volume, plein écran, par-dessus l'écran habituel (lib/spectacles). `donnees` : la soirée vue par les scènes
  // (spectacles/donnees.js) ; `quand()` rend { m, t, ecrire } (le moment, son heure en secondes), ou null (on garde la dernière image) ;
  // `portraits` : [{ id, portrait }] ; `qr` : son adresse ; `scenes` : celles à préparer d'avance. `onpret` : la première image est là.
  import { onMount, untrack } from 'svelte'
  import { prefersReducedMotion } from 'svelte/motion'
  import { chargerPortraits } from './dessinPhotos.js'
  import { E } from './habillage.js'
  import { images } from './spectacles/index.js'
  import { casse, envoyerVue, preparer } from './spectacles/direct.svelte.js'
  // 1.69 : `version` : à chaque changement, les données et les images sont relues sans arrêter l'écran (`onrelu` : c'est fait) ;
  // `enrichir(images, donnees)` : ce que cet écran ajoute aux images.
  let { donnees, quand, portraits = [], qr = null, scenes = [], onpret = () => {}, nom = 'spectacle', version = 0, enrichir = (a) => a, onrelu = () => {} } = $props()
  let boite = $state(null), pret = $state(false), fige = $state(false), moment = $state('')
  const lent = globalThis.__DOUZE_POINTS_SPECTACLE?.lent ?? true          // les tests d'écran, sans carte graphique : pas de mesure
  const image = (src) => new Promise((ok) => { if (!src) return ok(null); const i = new Image(); i.onload = () => ok(i); i.onerror = () => ok(null); i.src = src })

  let relire = () => {}
  $effect(() => { const v = version; untrack(() => relire(v)) })
  onMount(() => {
    let fini = false, boucle = 0, avant = 0, mesures = [], derniere = null, vu = 0
    ;(async () => {
      const m = await preparer(E.decor.scene)
      if (!m || fini) return
      // un décor à plat garde sa dernière image d'un écran à l'autre : elle reste là pendant que le suivant se prépare
      if (m.plat && m.peint) { boite.append(m.d); m.d.style.cssText = 'position:absolute;inset:0;width:100%;height:100%'; fige = true }
      try {
        // 1.69.1 : à plat, une photo lente ne retient plus l'écran (« Stop voting now! » manquait) : l'initiale d'abord, la photo dès qu'elle est là
        const lire = async (delai) => { const D = donnees, [p, q] = await Promise.all([chargerPortraits(portraits, delai), image(qr)]); return [D, await enrichir(await images(D, { portraits: p, qr: q }), D)] }
        let lue = version
        m.charger(...await lire(m.plat ? 400 : undefined))
        if (fini) return
        if (m.plat && portraits.length) lire().then((lu) => { if (!fini && lue === version) m.charger(...lu) }).catch(() => {})
        relire = async (v) => {
          if (v === lue) return
          lue = v
          const lu = await lire()
          if (fini || v !== lue) return          // une version plus récente est en route
          m.charger(...lu); onrelu(v)
        }
        relire(version)
        boite.append(m.g, m.d)
        for (const c of [m.g, m.d]) c.style.cssText = 'position:absolute;inset:0;width:100%;height:100%'
        const calme = prefersReducedMotion.current
        // 1.62 : la première scène est prête (images sur la carte graphique, programmes) avant que son heure commence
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

<div bind:this={boite} class="boite" class:pret={pret || fige} data-spectacle={nom} data-moment={moment} aria-hidden="true"></div>

<style>
  .boite { position: absolute; inset: 0; z-index: 60; overflow: hidden; pointer-events: none; visibility: hidden; background: #04040c; }
  .boite.pret { visibility: visible; }
</style>
