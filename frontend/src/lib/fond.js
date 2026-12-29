// 1.48 : le drapeau est dessiné en cœurs (coeurs.js, Fond.svelte) ; ici, la mise en scène et les couleurs. 
// 1.43 (demandes du propriétaire du 23/12/2026, cinq essais filmés sur sa télé) : le fond animé du dévoilement. La Hue Sync
// Box recopie le pourtour de l'image sur les lampes : le vrai drapeau du pays ondule donc sur tout l'écran, et les textes
// sont posés sur des panneaux sombres qui laissent le tour libre (la box fait la moyenne d'une bande d'environ 15 %).
// Tout ne dépend que du temps `t` (s) sur la musique : même image sur la télé, dans l'essai et dans les tests.
export const ROSE = [255, 40, 160], BLEU = [70, 120, 255], OR = [255, 190, 40], ROUGE = [255, 20, 20], BLANC = [255, 245, 225]
export const UNIS = { rose: ROSE, bleu: BLEU, rouge: ROUGE }

const borne = (x) => Math.min(1, Math.max(0, x))
const doux = (x) => { const v = borne(x); return v * v * (3 - 2 * v) }
const eclat = (t, t0, duree) => (t >= t0 ? Math.exp(-(t - t0) / duree) : 0)
// les mots de « Stop voting » (StopVote.svelte) : [début, force]
const MOTS = [[0.3, 0.45], [1.4, 0.35], [1.95, 0.35], [2.6, 0.55], [3.4, 1], [4.1, 0.75], [4.8, 1]]
/** 1.67 (demande du propriétaire du 29/12/2026) : pendant « Stop voting now! », le décor ralentit d'un cran à chaque mot et ne bouge plus du tout à « now! ».
 * L'heure du décor (s), `t` secondes après le début du dévoilement. */
export function heureDuStop(t) {
  let h = Math.min(t, MOTS[0][0])
  MOTS.forEach(([a], i) => { const b = MOTS[i + 1]?.[0]; if (b !== undefined && t > a) h += (Math.min(t, b) - a) * (1 - (i + 1) / MOTS.length) })
  return h
}
const TOTAL = 1.35                         // le total d'un pays s'affiche (Devoilement.svelte, TOTAL_POSE)

/** Une couleur sombre (bleu de la Serbie) allume mal une lampe : même teinte, plus vive. Le noir devient une lueur. */
export function vif(r, v, b) {
  const m = Math.max(r, v, b), n = Math.min(r, v, b)
  if (m < 38) return [r + 38 - m, v + 38 - m, b + 38 - m]
  if (m > 50 && m < 225 && (m - n) / m > 0.35) { const k = 225 / m; return [r * k, v * k, b * k] }
  return [r, v, b]
}

/** Un drapeau prêt à onduler : { L, H, p: RVB } depuis une image RVBA. */
export function tissu(rgba, L, H) {
  const p = new Uint8ClampedArray(L * H * 3)
  for (let i = 0; i < L * H; i++) p.set(vif(rgba[i * 4], rgba[i * 4 + 1], rgba[i * 4 + 2]), i * 3)
  return { L, H, p }
}
/** Sans image (pays inconnu, image pas encore chargée) : les bandes de couleur données par le serveur, dans leur sens. */
export function bandes({ couleurs = [], sens = 'vertical' } = {}) {
  const c = couleurs.length ? couleurs : [ROSE], L = 48, H = 27, rgba = new Uint8ClampedArray(L * H * 4)
  for (let y = 0; y < H; y++) for (let x = 0; x < L; x++)
    rgba.set(c[Math.floor((sens === 'horizontal' ? y / H : x / L) * c.length)], (y * L + x) * 4)
  return tissu(rgba, L, H)
}

/** Le plan d'un dévoilement : `d` du serveur (marche, bords, invites, classement). Un pays est nommé par sa chanson. */
export function planFond(d) {
  const rep = Object.fromEntries(Object.entries(d.bords.reperes).map(([k, v]) => [k, v / 1000]))
  const jures = new Set(d.marche.jures), lots = {}
  for (const i of d.invites) if (!jures.has(i.id)) for (const p of i.points) (lots[p.chanson] ??= []).push(p.points)
  const premier = jures.size ? 2 : 1
  const pays = d.marche.public.map((id, k) => ({ id, debut: d.bords.debuts[premier + k],
    total: (lots[id] ?? []).reduce((x, y) => x + y, 0), douze: (lots[id] ?? []).includes(12) }))
  return { rep, jury: jures.size > 0, pays: pays.slice(0, -1), dernier: pays.at(-1)?.id ?? 'rose',
           gagnant: d.classement?.length ? d.classement[0].chanson : 'rose' }
}

/** À l'instant `t` (s) : { de, vers, passage: 0 à 1, teinte, dose: 0 à 1, force: 0 à 1 } ; `de` et `vers` : une chanson, ou
 * 'rose', 'bleu', 'rouge'. `calme` (mouvement réduit) : ni éclat ni battement.
 * Essai filmé : la Sync Box n'allume franchement qu'au-dessus d'environ 0,6. Hors du suspense, ne pas redescendre dessous. */
export function etatFond(t, plan, { calme = false } = {}) {
  const { rep, pays } = plan, e0 = calme ? () => 0 : eclat
  const sortie = (de, vers, passage, force, teinte = BLANC, dose = 0) =>
    ({ de, vers, passage: calme ? 1 : borne(passage), force: borne(force), teinte, dose: borne(dose) })
  if (t < rep.jury) {
    const e = Math.max(...MOTS.map(([a, f]) => e0(t, a, 0.35) * f))
    return sortie('rose', 'rose', 1, 0.85 * doux(t / 0.6) + 0.15 * e, BLANC, 0.15 * e)
  }
  const public0 = pays[0]?.debut ?? rep.revelation
  if (t < public0) {                       // les points du jury : le bleu monte du 5e au 1er
    const k = t - rep.jury, e = Math.max(...[0, 1, 2, 3, 4].map((i) => e0(k, 0.3 + i * 0.45, 0.3) * (0.45 + 0.13 * i)))
    return sortie('rose', 'bleu', k / 0.5, 0.65 + 0.05 * Math.min(5, k / 0.45) + 0.2 * e)
  }
  const avant = plan.jury ? 'bleu' : 'rose'
  if (t < rep.revelation && pays.length) {
    let i = pays.length - 1
    while (i > 0 && pays[i].debut > t) i--
    const p = pays[i], k = t - p.debut, or = p.douze && k > TOTAL && !calme
    return sortie(i ? pays[i - 1].id : avant, p.id, k / 0.7, 0.95 + 0.05 * e0(k, TOTAL, 0.45),
                  or ? OR : BLANC, or ? 0.92 * Math.exp(-(k - TOTAL) / 0.9) : 0.22 * e0(k, TOTAL, 0.45))
  }
  if (t < rep.revelation + 6) {            // le compte à rebours : un battement par chiffre, presque noir entre deux
    const k = t - rep.revelation
    return sortie(pays.at(-1)?.id ?? avant, 'rouge', k / 0.25, calme ? 0.7 : 0.12 + 0.88 * eclat(k % 1, 0, 0.35))
  }
  if (t < rep.remontee) {
    const k = t - rep.revelation - 6
    return sortie('rouge', plan.dernier, k / 2.2, 0.6 + 0.1 * (k / Math.max(0.5, rep.remontee - rep.revelation - 6)))
  }
  if (t < rep.victoire) {                  // la lumière monte avec le dernier pays
    const k = (t - rep.remontee) / (rep.victoire - rep.remontee)
    const b = calme ? 0 : 0.5 + 0.5 * Math.sin(2 * Math.PI * (1.2 * k + 1.6 * k * k) * 0.478 * (rep.victoire - rep.remontee))
    return sortie(plan.dernier, plan.dernier, 1, 0.7 + 0.2 * k + 0.1 * k * b)
  }
  const e = e0(t, rep.victoire, 1.1)       // l'éclat, puis le drapeau du vainqueur jusqu'aux jumeaux
  return sortie(plan.dernier, plan.gagnant, (t - rep.victoire) / 0.35, 0.92 + 0.08 * e, BLANC, 0.75 * e0(t, rep.victoire, 0.35))
}

/** 1.48 : la scène dessinée en cœurs (coeurs.js), d'un bout à l'autre du dévoilement (avant : seulement trois moments). */
export function sceneCoeurs(t, { rep }) {
  if (t < rep.jury) return 'stop'
  if (t < rep.revelation) return 'pays'
  if (t < rep.revelation + 6) return 'rebours'
  if (t < rep.victoire) return 'remontee'
  return t < rep.podium ? 'victoire' : 'podium'
}
/** Les départs des ondes (s) : les mots de « Stop voting », l'arrivée d'un pays puis son total, la victoire, les marches du podium. */
export function departsOndes(scene, plan, t = 0) {
  const { rep, pays } = plan
  if (scene === 'stop') return MOTS.map(([a]) => a)
  if (scene === 'pays') { const p = pays.filter((x) => x.debut <= t).at(-1); return p ? [p.debut, p.debut + TOTAL] : [rep.jury] }
  if (scene === 'victoire') return [0, 0.85, 1.7, 2.55, 3.4].map((x) => rep.victoire + x)
  return scene === 'podium' ? [0.4, 1.2, 2, 2.4].map((x) => rep.podium + x) : []
}
