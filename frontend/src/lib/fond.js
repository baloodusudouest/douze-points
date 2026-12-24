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

/** 1.44 : la part de l'écran prise par la trame de cœurs (coeurs.js), de 0 à 1 : { part, scene: 'stop' | 'rebours' | 'podium' }.
 * Elle s'efface en fondu dans le drapeau qui ondule, et inversement. */
export function partCoeurs(t, plan) {
  const { rep } = plan, fin = rep.revelation + 6
  if (t < rep.jury + 0.5) return { scene: 'stop', part: 1 - doux((t - rep.jury) / 0.5) }
  if (t >= rep.revelation && t < fin + 0.4) return { scene: 'rebours', part: t < fin ? doux((t - rep.revelation) / 0.12) : 1 - doux((t - fin) / 0.4) }
  if (t >= rep.podium) return { scene: 'podium', part: doux((t - rep.podium) / 0.6) }
  return { scene: null, part: 0 }
}
/** Les départs des ondes de cœurs (s) : les mots de « Stop voting », puis l'arrivée du podium. */
export const departsOndes = (scene, plan) => (scene === 'stop' ? MOTS.map(([a]) => a) : scene === 'podium' ? [0, 0.7, 1.4].map((x) => plan.rep.podium + x) : [])

/** Un peintre pour une image de L × H points : peindre(état, tissuDe, h) → RVBA. `tissuDe(nom)` rend un tissu ; `h` (s) fait
 * onduler (constante : immobile). Le vent est calculé tous les 8 points, puis étiré : assez léger pour un téléphone. */
export function peintreFond(L, H) {
  const P = 8, GL = Math.ceil(L / P) + 2, GH = Math.ceil(H / P) + 2, image = new Uint8ClampedArray(L * H * 4).fill(255)
  const champs = Array.from({ length: 5 }, () => new Float32Array(GL * GH)), rang = Array.from({ length: 5 }, () => new Float32Array(GL))
  const T = 2 * Math.PI, S = Math.sin
  const lu = new Float32Array(3)
  const lit = (tx, uni, u, v) => {         // un point du drapeau dans `lu`, adouci entre ses quatre voisins
    if (uni) { lu[0] = uni[0]; lu[1] = uni[1]; lu[2] = uni[2]; return }
    const x = u * (tx.L - 1), y = v * (tx.H - 1), x0 = x | 0, y0 = y | 0, a = x - x0, b = y - y0, p = tx.p
    const i = (y0 * tx.L + x0) * 3, dx = x0 + 1 < tx.L ? 3 : 0, dy = y0 + 1 < tx.H ? tx.L * 3 : 0
    const p00 = (1 - a) * (1 - b), p10 = a * (1 - b), p01 = (1 - a) * b, p11 = a * b
    for (let c = 0; c < 3; c++) lu[c] = p[i + c] * p00 + p[i + dx + c] * p10 + p[i + dy + c] * p01 + p[i + dx + dy + c] * p11
  }
  return ({ de, vers, passage, force, teinte, dose }, tissuDe, h = 0) => {
    const uA = UNIS[de], uB = UNIS[vers], tA = uA ? null : tissuDe(de), tB = uB ? null : tissuDe(vers), k0 = passage * 1.35 - 0.25
    const net = 1 - dose, [t0, t1, t2] = teinte.map((x) => x * dose)
    for (let j = 0, i = 0; j < GH; j++) for (let g = 0; g < GL; g++, i++) {
      const u = (g * P) / (L - 1), v = (j * P) / (H - 1), vent = 0.35 + 0.65 * u
      champs[0][i] = u + 0.020 * S(T * (0.9 * v + 0.33 * h)) + 0.012 * S(T * (1.7 * v + 0.8 * u - 0.55 * h))
      champs[1][i] = v + vent * (0.034 * S(T * (1.15 * u - 0.42 * h)) + 0.015 * S(T * (2.3 * u + 0.5 * v - 0.71 * h)))
      const pli = 0.6 * S(T * (1.6 * u + 0.35 * v - 0.55 * h) + 1.2 * S(T * (0.5 * v + 0.13 * h))) + 0.4 * S(T * (2.7 * u - 0.6 * v - 0.83 * h))
      champs[2][i] = (0.85 + 0.15 * pli) * force                                    // l'ombre des plis
      champs[3][i] = 24 * Math.max(0, pli - 0.5) * force                            // leur reflet
      champs[4][i] = passage >= 1 ? 1 : 1 - doux((u + 0.12 * (v - 0.5) + 0.02 * S(9 * v + 4 * h) - k0) / 0.2)     // le nouveau entre par la gauche
    }
    for (let y = 0, o = 0; y < H; y++) {
      const j = (y / P) | 0, b = y / P - j
      for (let c = 0; c < 5; c++) for (let g = 0; g < GL; g++) rang[c][g] = champs[c][j * GL + g] * (1 - b) + champs[c][(j + 1) * GL + g] * b
      const [ru, rv, ro, rl, rm] = rang
      for (let x = 0; x < L; x++, o += 4) {
        const g = (x / P) | 0, a = x / P - g, a1 = 1 - a
        const u = borne(ru[g] * a1 + ru[g + 1] * a), v = borne(rv[g] * a1 + rv[g + 1] * a)
        const ombre = ro[g] * a1 + ro[g + 1] * a, reflet = rl[g] * a1 + rl[g + 1] * a, m = rm[g] * a1 + rm[g + 1] * a
        lit(m > 0 ? tB : tA, m > 0 ? uB : uA, u, v)
        let r = lu[0], n = lu[1], q = lu[2]
        if (m > 0 && m < 1) { lit(tA, uA, u, v); r = r * m + lu[0] * (1 - m); n = n * m + lu[1] * (1 - m); q = q * m + lu[2] * (1 - m) }
        image[o] = (r * net + t0) * ombre + reflet; image[o + 1] = (n * net + t1) * ombre + reflet; image[o + 2] = (q * net + t2) * ombre + reflet
      }
    }
    return image
  }
}
