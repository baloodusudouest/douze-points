<script>
  // Le fond du dévoilement, que la Hue Sync Box recopie sur les lampes. 1.48 : tout en cœurs, du premier mot au podium (la
  // mise en scène : lib/fond.js ; le décor : lib/coeurs.js), avec plus de lumière entre les cœurs qu'ailleurs : ce sont les
  // lampes qui en vivent. `d` : le dévoilement lu ; `ms` : rend où en est la musique (ms), ou null (pause : l'histoire attend).
  // `jauge` : rend { rangees, ligne } (en rangées de cœurs) pendant la remontée ; `marches` : les chansons du podium, null pour le cacher.
  // Sans `d` : l'attente (les jumeaux). `leger` : téléphone, miniature de la télécommande.
  import { untrack } from 'svelte'
  import { prefersReducedMotion } from 'svelte/motion'
  import { heureDuStop, bandes, departsOndes, etatFond, planFond, sceneCoeurs, tissu } from './fond.js'
  import { lireJuste } from './drapeauJuste.js'
  import { adoucir, ATTENTE, champRebours, champTrame, DORE, DRAPEAU, hautDrapeau, MARCHE_L, marcheDe, MARCHES, PLEIN, rangeeDe, rCase, ROSES, uCase, VAGUES, vague } from './coeurs.js'
  import { chargerDrapeaux } from './drapeaux.js'
  import { codePays } from './pays.js'
  import { C, enMonde } from './habillage.js'
  import { remontee } from './decors.js'
  import Trame from './Trame.svelte'
  let { d = null, ms = () => null, jauge = () => null, marches = null, leger = false } = $props()
  const L = 96, H = 54
  const plan = $derived(d ? planFond(d) : null)
  const tissus = new Map(), couleurs = new Map()          // chanson → drapeau { L, H, p } ; chanson → couleur d'une case
  const codes = untrack(() => new Map((d?.chansons ?? []).map((c) => [c.id, codePays(c.pays, c.code_pays)])))
  // 1.51 : les éditions montrent le vrai drapeau, net ; « Cœurs » n'en lit que les couleurs, case par case
  const images = new Map(), fin = untrack(() => (enMonde() ? 8 : 1))
  function imageDe(id) {
    if (!images.has(id)) { const x = tissuDe(id), c = Object.assign(document.createElement('canvas'), { width: x.L, height: x.H }), g = c.getContext('2d'), im = g.createImageData(x.L, x.H); for (let i = 0; i < x.L * x.H; i++) { for (let k = 0; k < 3; k++) im.data[i * 4 + k] = x.p[i * 3 + k]; im.data[i * 4 + 3] = 255 } g.putImageData(im, 0, 0); images.set(id, c) }
    return images.get(id)
  }
  const sujetDe = (nom, e) => (['rose', 'bleu', 'rouge'].includes(nom) ? { type: 'calme', couleur: couleurDe(nom), propre: nom === 'bleu' ? 0 : 0.7 }
    : { type: 'drapeau', image: imageDe(nom), force: e.force, teinte: e.teinte, dose: e.dose })
  chargerDrapeaux([...new Set([...codes.values()].filter(Boolean))], { largeur: L * fin, hauteur: H * fin }).then((lus) => {
    for (const [id, code] of codes) {
      const c = lus.get(code)
      if (c && fin > 1) images.set(id, c)
      else if (c) { tissus.set(id, tissu(c.getContext('2d').getImageData(0, 0, L, H).data, L, H)); couleurs.delete(id) }
    }
  }).catch(() => {})                                     // sans image : les bandes de couleur du serveur
  function tissuDe(id) {
    if (!tissus.has(id)) tissus.set(id, bandes(d?.bords.drapeaux[id]))
    return tissus.get(id)
  }
  const ROUGE = () => C.rebours
  function couleurDe(nom) {
    if (nom === 'rose') return ROSES
    if (nom === 'bleu') return ATTENTE                   // les points du jury : les couleurs de tous les jours
    if (nom === 'rouge') return ROUGE
    if (!couleurs.has(nom)) { const x = tissuDe(nom); couleurs.set(nom, DRAPEAU(x.p, x.L, x.H, 3)) }
    return couleurs.get(nom)
  }
  const DOUX = () => C.douce
  const mele = (a, b, k) => (k <= 0 ? a : k >= 1 ? b : a.map((x, c) => x + (b[c] - x) * k))

  let t = null, niveau = 0
  // 1.67 : le retard pris par le décor pendant « Stop voting now! » ; il le garde ensuite : le mouvement reprend où il s'était arrêté
  function dessin(heure) {
    const x = (plan && (ms() ?? t)) ?? null, fige = x === null || prefersReducedMotion.current ? 0 : Math.min(x / 1000, plan.rep.jury), h = heure - (fige - heureDuStop(fige))
    return { ...dessiner(h), h }
  }
  function dessiner(h) {
    if (!plan) return {}
    const calme = prefersReducedMotion.current
    t = ms() ?? t
    if (t === null) return { couleur: ROSES }
    const s = t / 1000, scene = sceneCoeurs(s, plan), e = etatFond(s, plan, { calme })
    const ondes = departsOndes(scene, plan, s).map((x) => (scene === 'stop' ? heureDuStop(s) - heureDuStop(x) : s - x)).filter((x) => x > 0)
    if (scene === 'rebours') return { scene, peint: (ch) => champRebours(ch, Math.min(5.999, s - plan.rep.revelation), h, { calme }) }
    if (scene === 'podium' && marches) {
      const k = calme ? 9 : s - plan.rep.podium, m = (i) => marcheDe(i, k)
      return { scene, ondes, sujet: enMonde() ? { type: 'podium', k, images: marches.map(imageDe) } : null, prec: { sujet: { ...sujetDe(e.vers, e), fete: true }, trous: [] }, part: k / 0.7, vif: true, or: true, fond: 0.5, taille: (i, x) => { const q = m(i); return q === 'vide' || q === 'allee' ? 0.03 : q ? 1.02 + 0.1 * vague(i, x) : 0.12 + 0.35 * VAGUES(i, x) },
        couleur: (i, x) => {
          const q = m(i)
          if (q === 'allee') return C.clairiere
          if (!q || q === 'vide' || !marches[q[0]]) return DORE(i, x).map((c) => c * 0.8)
          const f = tissuDe(marches[q[0]]), [v, jour] = lireJuste(q[2], (MARCHE_L * 16) / 9 / (1 - MARCHES[q[0]].haut), 4 / 3), o = (Math.min(f.H - 1, Math.max(0, Math.floor(v * f.H))) * f.L + Math.min(f.L - 1, Math.max(0, Math.floor(q[1] * f.L)))) * 3
          return jour ? [f.p[o], f.p[o + 1], f.p[o + 2]] : C.clairiere.map((c) => c * 0.8)
        } }
    }
    const de = couleurDe(e.de), vers = couleurDe(e.vers), devant = e.passage * 1.25
    const plein = (i, x) => {
      const c = mele(de(i, x), vers(i, x), e.passage >= 1 ? 1 : adoucir(devant - rCase(i), -0.02, 0.05))
      return mele(c, e.teinte, e.dose).map((y) => y * e.force)
    }
    if (scene === 'remontee') {
      const j = jauge()
      if (j && remontee()) return { scene, sujet: { type: 'calme', bas: 0.82 }, prec: { sujet: { type: 'rebours', t: 5.99, calme }, trous: [] }, part: (s - plan.rep.revelation - 6) / 0.6 }      // 1.51 : la remontée de l'édition (lib/Remontee.svelte)
      if (j) {
        // le drapeau du dernier pays, entier, tout en bas : il grandit d'une rangée à la fois vers la ligne d'or du premier
        niveau += (j.rangees - niveau) * (calme ? 1 : 0.2)
        const n = Math.ceil(niveau - 0.04), pousse = Math.min(1, niveau - n + 1.04), f = tissuDe(e.vers)
        const or = (i) => rangeeDe(i) === j.ligne
        return { scene, ondes, fond: 0.5,
          taille: (i, x) => (or(i) ? 1.05 : rangeeDe(i) < n ? (1 + 0.12 * vague(i, x)) * (rangeeDe(i) === n - 1 ? pousse : 1) : 0.16 + 0.1 * vague(i, x)),
          couleur: (i, x) => {
            if (or(i)) return C.ligne
            const v = hautDrapeau(i, n)
            if (v < 0) return DOUX(i, x)
            const o = (Math.min(f.H - 1, Math.floor(v * f.H)) * f.L + Math.min(f.L - 1, Math.floor(uCase(i) * f.L))) * 3, clair = (0.94 + 0.06 * vague(i, x)) * Math.max(0.94, e.force)
            return mele([Math.max(34, f.p[o]), Math.max(30, f.p[o + 1]), Math.max(38, f.p[o + 2])], e.teinte, e.dose).map((y) => y * clair)
          } }
      }
    } else niveau = 0
    const gagne = scene === 'victoire' || scene === 'podium'
    // la place de tous les mots de « Stop voting now! », dès le premier : un creux de décor s'ouvre une fois et ne bouge plus
    if (enMonde()) return { scene, vif: scene === 'stop', trous: scene === 'stop' ? [{ x: 0.2, y: 0.3, l: 0.6, h: 0.35, plein: true }, { x: 0.25, y: 0.13, l: 0.5, h: 0.74, plein: true }] : [], sujet: { ...sujetDe(e.vers, e), fete: gagne }, prec: e.passage < 1 ? { sujet: sujetDe(e.de, { ...e, dose: 0 }) } : null, part: e.passage }
    return { scene, ondes, or: gagne, fond: 0.55, taille: PLEIN,
             couleur: gagne ? (i, x) => mele(plein(i, x), DORE(i, x), 0.55 * adoucir(vague(i, x * 1.6, 1.3, 4), 0.62, 0.8)) : plein }
  }
</script>

<Trame {dessin} {leger} nom={d ? 'devoilement' : 'jumeaux'} cle={d ? 'devoilement' : 'jumeaux'} />
