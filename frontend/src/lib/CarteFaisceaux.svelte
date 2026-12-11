<script>
  // 1.21 : la carte de l'ouverture. Sur la carte embarquée (aucun réseau), un faisceau part de chaque pays de la soirée
  // et file vers notre pays, aux couleurs de son drapeau (une bande par couleur, table app/drapeaux.json) ; à
  // l'arrivée du dernier, notre pays s'illumine ; puis la carte plonge vers la France (le cadre des invités et de chez
  // nous). Environ 6 à 8 s selon le nombre de pays.
  import { onMount, onDestroy } from 'svelte'
  import { cadre, projeter, interpoler, doux, calendrierFaisceaux, faisceaux, arrivee } from './ouverture.js'
  import { regler, terres, faisceau, onde } from './dessinCarte.js'

  // `cadreFrance` : le cadre où la carte finit (fourni par OuvertureSoiree, le même que celui des zooms) ;
  // `onfin` : appelé une fois la plongée finie
  let { donnees, monde, cadreFrance, onfin = () => {} } = $props()

  let canvas = $state()
  let raf = 0, t0 = 0, fini = false
  const PLONGEE = 1700

  const liste = faisceaux(donnees, monde)
  const cible = monde.pays[donnees.notre_pays]?.c ?? arrivee(donnees, monde)
  const cadreEurope = cadre([...liste.map((f) => f.de), cible], { marge: 0.12, largeurMin: 18 })
  const cal = calendrierFaisceaux(liste.length)
  const allumes = new Set(liste.map((f) => f.code))
  const notre = donnees.notre_pays

  // le fond (terres) du cadre fixe, dessiné une fois : chaque image ne redessine que les faisceaux
  let fond = null, fondTaille = ''
  function fondFixe(L, H) {
    const cle = `${canvas.width}x${canvas.height}`
    if (fond && fondTaille === cle) return fond
    fond = document.createElement('canvas')
    fond.width = canvas.width; fond.height = canvas.height
    const g = fond.getContext('2d')
    const r = canvas.width / L
    g.setTransform(r, 0, 0, r, 0, 0)
    terres(g, monde, cadreEurope, L, H, { allumes, notre })
    fondTaille = cle
    return fond
  }

  function image(maintenant) {
    if (fini) return
    if (!t0) t0 = maintenant
    const ms = maintenant - t0
    const { g, L, H } = regler(canvas)
    if (ms < cal.fin) {
      g.save(); g.setTransform(1, 0, 0, 1, 0, 0); g.drawImage(fondFixe(L, H), 0, 0); g.restore()
      g.globalAlpha = Math.min(1, ms / 700)
      const b = projeter(cadreEurope, cible[0], cible[1], L, H)
      for (let i = 0; i < liste.length; i++) {
        const f = liste[i]
        const tt = (ms - cal.departs[i]) / cal.trajet
        if (tt <= 0) continue
        const a = projeter(cadreEurope, f.de[0], f.de[1], L, H)
        if (tt >= 1) faisceau(g, a, b, f.couleurs, 1, { traine: 1, alpha: 0.28, halo: 6, largeur: 2.2 })
        else faisceau(g, a, b, f.couleurs, doux(tt) * 1.0001, {})
        // le point de départ reste allumé
        g.save(); g.globalCompositeOperation = 'lighter'; g.fillStyle = 'rgba(255, 245, 235, 0.85)'
        g.beginPath(); g.arc(a[0], a[1], 3.2, 0, Math.PI * 2); g.fill(); g.restore()
      }
      if (ms > cal.arrivee - 300) onde(g, b, (ms - cal.arrivee + 300) / (cal.fin - cal.arrivee + 300), { rayon: 120 })
      g.globalAlpha = 1
    } else {
      // la plongée vers la France : les faisceaux s'effacent, la carte zoome
      const t = Math.min(1, (ms - cal.fin) / PLONGEE)
      const c = interpoler(cadreEurope, cadreFrance, doux(t))
      terres(g, monde, c, L, H, { allumes, notre })
      const b = projeter(c, cible[0], cible[1], L, H)
      for (const f of liste) {
        const a = projeter(c, f.de[0], f.de[1], L, H)
        faisceau(g, a, b, f.couleurs, 1, { traine: 1, alpha: 0.28 * (1 - t), halo: 6, largeur: 2.2 })
      }
      if (t >= 1) { finir(); return }
    }
    raf = requestAnimationFrame(image)
  }

  function finir() {
    if (fini) return
    fini = true
    cancelAnimationFrame(raf)
    onfin()
  }

  /** Télécommande « Passer l'étape ». */
  export function passer() { finir() }

  onMount(() => { raf = requestAnimationFrame(image) })
  onDestroy(() => { fini = true; cancelAnimationFrame(raf) })
</script>

<canvas bind:this={canvas} class="fixed inset-0 h-full w-full" data-carte-faisceaux={liste.length} aria-label="Les pays de la soirée envoient leurs faisceaux vers notre pays"></canvas>
