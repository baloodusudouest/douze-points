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
  import { champTrame, copier, nouveauChamp, passer, PASSAGE_S } from './coeurs.js'
  import { creerPeintre } from './decors.js'
  import { ID, secours } from './habillage.js'
  let { dessin = () => ({}), cle = '', leger = false, nom = 'trame', vite = false } = $props()
  let toile = $state(null)
  // 1.84.2 : l'heure du décor ne passe jamais sous zéro. Le dévoilement la recule du temps déjà joué ; juste après l'ouverture de la page, elle devenait
  // négative, le dessin de Burgas échouait et toute la télé repassait en cœurs.
  const AVANCE = 3600
  let change = 0, avant = null, cleVue

  // 1.58 (demande du propriétaire du 28/12/2026) : le décor ne s'efface que derrière ce qui est écrit. Dans un `data-trou`, chaque ligne de
  // texte et chaque image donne sa place à elle ; une boîte opaque (un téléphone, une carte) se cache toute seule : rien derrière.
  // `data-trou="droit"` reste un seul rectangle (un tableau), comme un `data-trou` sans rien dedans.
  // Un texte encore invisible ne prend pas de place ; elle s'ouvre à mesure qu'il apparaît (`o`, son opacité ; un prénom à demi transparent a toute sa place). Un cœur, un médaillon : `rond`.
  const vus = new WeakMap(), styles = new WeakMap()
  const style = (e) => { let s = styles.get(e); if (!s) styles.set(e, (s = getComputedStyle(e))); return s }          // un style se tient à jour seul
  function genre(e) {                     // 'boite' : opaque ; 'image' ou 'rond' : à contourner ; '' : on regarde dedans
    if (vus.has(e)) return vus.get(e)
    const c = style(e), f = c.backgroundColor, a = f.startsWith('rgba') ? parseFloat(f.slice(f.lastIndexOf(',') + 1)) : f === 'transparent' ? 0 : / \/ /.test(f) ? parseFloat(f.slice(f.indexOf('/') + 1)) : 1
    const g = /^SVG$/i.test(e.tagName) || c.clipPath !== 'none' ? 'rond' : /^(IMG|CANVAS|VIDEO)$/i.test(e.tagName) ? 'image' : a < 0.85 ? '' : 'boite'
    vus.set(e, g)
    if (g === 'boite' || (g === 'rond' && c.backgroundImage !== 'none')) e.dataset.boite = ''
    return g
  }
  // 1.67 : un médaillon peint d'un bord à l'autre (une photo, une teinte) : le décor va jusqu'à son bord ; une place vide garde la sienne
  const plein = (e) => style(e).clipPath !== 'none' && (style(e).backgroundImage !== 'none' || !!e.querySelector('img'))
  function lignes(e, cadre) {
    const u = 1080 / (cadre.height || 1), boites = [], ronds = [], portee = document.createRange()
    const voir = (n, o) => {
      if (n.nodeType === 3) {
        if (!n.data.trim()) return
        portee.selectNodeContents(n)
        for (const r of portee.getClientRects()) boites.push({ g: r.left, d: r.right, h: r.top + r.height * 0.08, b: r.bottom - r.height * 0.08, o })
      } else if (n.nodeType === 1) {
        o *= style(n).opacity
        if (o < 0.04 || style(n).visibility === 'hidden') return
        const g = genre(n)
        if (g === 'boite') return
        if (g) { const r = n.getBoundingClientRect(); (g === 'rond' ? ronds : boites).push({ g: r.left, d: r.right, h: r.top, b: r.bottom, o, rond: g === 'rond', plein: g === 'rond' && o > 0.9 && plein(n) }); return }
        for (const x of n.childNodes) voir(x, o)
      }
    }
    if (genre(e) !== 'boite') for (const x of e.childNodes) voir(x, +style(e).opacity)
    // les morceaux d'une même ligne n'en font qu'un, et deux lignes qui se suivent ne laissent pas de jour entre elles
    const l = []
    for (const r of boites.filter((r) => r.d - r.g > 4 && r.b - r.h > 4).sort((a, b) => a.h - b.h || a.g - b.g)) {
      const m = l.find((q) => Math.min(q.b, r.b) - Math.max(q.h, r.h) > 0.6 * Math.min(q.b - q.h, r.b - r.h) && Math.max(q.g, r.g) - Math.min(q.d, r.d) < 60 / u)
      if (m) { m.g = Math.min(m.g, r.g); m.d = Math.max(m.d, r.d); m.h = Math.min(m.h, r.h); m.b = Math.max(m.b, r.b); m.o = Math.max(m.o, r.o) } else l.push({ ...r })
    }
    const ponts = []
    for (const a of l) for (const b of l) {
      const vide = b.h - a.b, g = Math.max(a.g, b.g), d = Math.min(a.d, b.d)
      if (a !== b && vide > 0 && vide * u < 56 && d > g) ponts.push({ g, d, h: a.b, b: b.h, o: Math.min(a.o, b.o) })
    }
    return [...l, ...ponts, ...ronds]
  }
  function lireTrous(parent, cadre) {
    const L = cadre.width || 1, H = cadre.height || 1, part = (r, plus) => ({ x: (r.g - cadre.left) / L, y: (r.h - cadre.top) / H, l: (r.d - r.g) / L, h: (r.b - r.h) / H, droit: true, ...plus })
    return [...parent.querySelectorAll('[data-trou]')].flatMap((e) => {
      const r = e.getBoundingClientRect(), tout = { g: r.left, d: r.right, h: r.top, b: r.bottom }
      if (!r.width || !r.height) return []
      if (e.dataset.trou === 'droit') return [part(tout)]
      if (e.dataset.trou === 'voile') return [part(tout, { o: 0.45 })]                     // un dessin posé sur le décor : il pâlit, sans disparaître
      const l = lignes(e, cadre)
      return l.length || e.childElementCount || e.textContent.trim() ? l.map((q) => part(q, { serre: !q.rond, rond: q.rond, plein: q.plein, o: Math.min(1, q.o * 2.2) })) : [part(tout, { droit: false })]
    })
  }
  $effect(() => {
    if (!toile) return
    let peindre = creerPeintre(toile), pour = ID, lents = 0
    const ch = nouveauChamp(), calme = prefersReducedMotion.current
    let boucle = 0, vu = -1000, mesure = -1000, trous = []
    const tour = (ms) => {
      boucle = requestAnimationFrame(tour)
      if (ms - vu < (calme ? 400 : leger ? 60 : 30)) return
      vu = ms
      if (ms - mesure > 120) { mesure = ms; trous = lireTrous(toile.parentElement, toile.getBoundingClientRect()) }
      const s = performance.now() / 1000
      if (cleVue !== cle) { avant = dernier && s - dernier.le < 1.5 ? dernier.ch : null; change = s; cleVue = cle }
      const age = s - change, h = calme ? 0 : s + AVANCE, o = dessin(h, age)
      toile.dataset.scene = o.scene ?? ''
      if (o.peint) o.peint(ch, trous)
      else champTrame(ch, o.h ?? h, { ...o, trous: [...(o.trous ?? []), ...trous], ondes: calme ? [] : o.ondes })
      if (!calme && age < PASSAGE_S) passer(avant, ch, age, vite)
      dernier = { ch: age < PASSAGE_S && !calme ? copier(ch) : ch, le: s }
      if (pour !== ID) { pour = ID; peindre = creerPeintre(toile) }                     // 1.51 : l'habillage a changé
      const avantDessin = performance.now()
      try { peindre(ch) } catch (e) { if (!ID) throw e; secours(e.message); return }
      // 1.51 : un décor trop lent sur cet ordinateur (plus de 60 ms par image pendant deux secondes) : retour aux cœurs
      if (ID) { lents = performance.now() - avantDessin > 60 ? lents + 1 : 0; if (lents > 30) secours('trop lent') }
    }
    // 1.84.2 : la carte graphique a redémarré : ce que le décor avait peint d'avance est perdu, il le refait
    const refaire = () => { peindre = creerPeintre(toile) }, ici = toile
    ici.addEventListener('contextrestored', refaire)
    boucle = requestAnimationFrame(tour)
    return () => { ici.removeEventListener('contextrestored', refaire); cancelAnimationFrame(boucle); if (dernier) dernier = { ...dernier, ch: copier(dernier.ch) } }
  })
</script>

<canvas bind:this={toile} width={leger ? 640 : 1280} height={leger ? 360 : 720} aria-hidden="true" data-coeurs={nom}></canvas>

<style>
  canvas { pointer-events: none; position: absolute; inset: 0; width: 100%; height: 100%; }
</style>
