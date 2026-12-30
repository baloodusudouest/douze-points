import test from 'node:test'
import assert from 'node:assert/strict'
import { CASES, champRebours, champTrame, chiffreA, COEUR_CSS, copier, DORE, DRAPEAU, FETES, front, GH, GL, hautDrapeau, marcheDe, masque, monte, nouveauChamp, passer, PLEIN, rangeesDe, ROSES, teintes } from './coeurs.js'
import { departsOndes, etatFond, sceneCoeurs } from './fond.js'

const blancs = (ch) => Uint8Array.from({ length: CASES }, (_, i) => (ch.couleur[i * 3 + 1] > 130 ? 1 : 0))
const rayon = (i) => Math.hypot((((i % GL) + 0.5) / GL - 0.5) * 16 / 9, (Math.floor(i / GL) + 0.5) / GH - 0.5)
const egaux = (a, b) => a.every((x, i) => x === b[i])

test('six chiffres différents, lisibles, loin des bords', () => {
  for (let c = 0; c < 6; c++) {
    const m = masque(c), n = m.reduce((a, b) => a + b, 0)
    assert.ok(n > 60 && n < 250, `${c} : ${n} cœurs`)
    for (let i = 0; i < CASES; i++) if (m[i]) assert.ok(rayon(i) < 0.47, `${c} dépasse`)
    for (let d = 0; d < c; d++) assert.ok(!egaux(m, masque(d)))
  }
  assert.deepEqual([0, 0.99, 1, 4.2, 5, 5.999].map(chiffreA), [5, 5, 4, 1, 0, 0])
})

test("l'onde change le 5 en 4 : le 4 à l'intérieur, le 5 à l'extérieur, aucun cœur ne bouge", () => {
  const ch = nouveauChamp()
  for (const k of [0.15, 0.25, 0.35, 0.45]) {
    const vus = blancs(champRebours(ch, 1 + k, 0)), r = front(k)
    for (let i = 0; i < CASES; i++) if (Math.abs(rayon(i) - r) > 0.02) assert.equal(vus[i], masque(rayon(i) < r ? 4 : 5)[i], `case ${i} à ${k}`)
  }
})

test('chaque chiffre est entier au bout de 0,6 s et le reste, le premier naît du rouge', () => {
  const ch = nouveauChamp()
  assert.equal(blancs(champRebours(ch, 0, 0)).reduce((a, b) => a + b, 0), 0)
  for (let s = 0; s < 6; s++) for (const k of [0.6, 0.8, 0.99]) assert.ok(egaux(blancs(champRebours(ch, s + k, 3)), masque(5 - s)), `${5 - s} à ${k}`)
})

test('calme : le chiffre tout de suite, sans onde ni battement', () => {
  const a = champRebours(nouveauChamp(), 1.01, 0, { calme: true }), b = champRebours(nouveauChamp(), 1.9, 0, { calme: true })
  assert.ok(egaux(blancs(a), masque(4)) && egaux(a.taille, b.taille) && egaux(a.fond, b.fond))
})

const egale = (x) => () => x
const lumiere = (ch, i) => ch.couleur[i * 3] + ch.couleur[i * 3 + 1] + ch.couleur[i * 3 + 2]

test('les cœurs s\'écartent autour de ce qu\'on lit : vides dedans, entiers loin de là', () => {
  const trou = { x: 0.3, y: 0.35, l: 0.4, h: 0.3 }
  for (const droit of [false, true]) {
    const ch = champTrame(nouveauChamp(), 3, { taille: egale(1), trous: [{ ...trou, droit }] })
    for (let i = 0; i < CASES; i++) {
      const u = ((i % GL) + 0.5) / GL, v = (Math.floor(i / GL) + 0.5) / GH
      if (u > trou.x && u < 0.7 && v > trou.y && v < 0.65) assert.ok(ch.taille[i] < 0.02 && lumiere(ch, i) < 200, `${i} dedans`)
      if (u < 0.15 || u > 0.85 || v < 0.1 || v > 0.9) assert.ok(ch.taille[i] > 0.97, `${i} dehors`)
    }
  }
})

test('une onde grossit les cœurs, les blanchit, ou les dore', () => {
  const i = 13 * GL + 24 + 8                                        // à 0,3 du centre
  const o = { couleur: ROSES, taille: egale(0.5) }
  const sans = champTrame(nouveauChamp(), 2, o), avec = champTrame(nouveauChamp(), 2, { ...o, ondes: [0.2] }), or = champTrame(nouveauChamp(), 2, { ...o, ondes: [0.2], or: true })
  assert.ok(avec.taille[i] > sans.taille[i] + 0.4 && avec.couleur[i * 3 + 1] > sans.couleur[i * 3 + 1] + 50)
  assert.ok(or.couleur[i * 3 + 2] < avec.couleur[i * 3 + 2] - 20)
})

test('d\'un écran à l\'autre : le nouveau au centre, l\'ancien au bord, puis tout le nouveau', () => {
  const rouge = champTrame(nouveauChamp(), 0, { couleur: egale([255, 0, 0]), taille: egale(1) }), neuf = () => champTrame(nouveauChamp(), 0, { couleur: egale([0, 0, 255]), taille: egale(1) })
  const centre = 13 * GL + 24, ch = passer(rouge, neuf(), 0.25)
  assert.ok(ch.couleur[centre * 3 + 2] > 250 && ch.couleur[0] > 250)
  assert.ok(passer(rouge, neuf(), 0.85).couleur[2] > 250)
  const fini = neuf(); assert.equal(passer(rouge, fini, 1), fini)
  assert.notEqual(copier(rouge).taille, rouge.taille)
})

test('le drapeau dans son sens ; la jauge monte depuis le bas ; trois marches, le vainqueur au milieu et le plus haut', () => {
  const p = Uint8ClampedArray.from([200, 40, 40, 255, 40, 40, 200, 255]), f = DRAPEAU(p, 2, 1)
  assert.ok(f(GL * 13 + 2, 1)[0] > 110 && f(GL * 13 + 45, 1)[2] > 110)
  assert.ok(monte(GL * 26 + 5, 0, 0.3) > 0 && monte(5, 0, 0.3) < 0)
  const haut = (x) => { for (let y = 0; y < GH; y++) { const m = marcheDe(y * GL + x, 9); if (Array.isArray(m)) return [m[0], y] } }
  const [g, m, d] = [12, 24, 36].map(haut)
  assert.deepEqual([g[0], m[0], d[0]], [1, 0, 2]); assert.ok(m[1] < g[1] && g[1] < d[1])
  assert.equal(marcheDe(20 * GL + 24, 0.5), null); assert.equal(marcheDe(20 * GL, 9), null)
  assert.ok([15, 16, 17, 18, 29, 30, 31, 32].every((x) => Array.isArray(marcheDe(20 * GL + x, 9)) === [15, 18, 29, 32].includes(x)))          // 1.69.2 : entre deux marches, l'or continue
})

test('la remontée : le drapeau entier dès 3 rangées, puis une de plus à la fois', () => {
  assert.deepEqual([0, 5, 10, 55, 110, 200].map((p) => rangeesDe(p, 110)), [3, 4, 4, 9, 14, 14])
  const lus = (n) => Array.from({ length: n + 1 }, (_, y) => +hautDrapeau((GH - 1 - y) * GL + 7, n).toFixed(2)).reverse()
  assert.deepEqual(lus(3), [-1, 0.17, 0.5, 0.83])
  assert.deepEqual(lus(4), [-1, 0.13, 0.44, 0.56, 0.88])              // les bandes gardent leur ordre, la croix reste visible
})

test('des nombres partout : aucune case folle, quelle que soit l\'heure', () => {
  for (const couleur of [DORE, FETES, ROSES]) for (const h of [0, 3.3, 5000]) {
    const ch = champTrame(nouveauChamp(), h, { couleur, taille: PLEIN, ondes: [0.1, 2] })
    assert.ok(ch.taille.every((x) => x >= 0 && x < 2.4) && ch.couleur.every((x) => x >= 0 && x <= 255))
  }
  assert.deepEqual(teintes('Inès'), teintes('Inès')); assert.match(COEUR_CSS, /^polygon\(/)
})

test('la scène du dévoilement, en cœurs d\'un bout à l\'autre', () => {
  const plan = { rep: { jury: 10, public: 23, revelation: 122, remontee: 135, victoire: 149.65, podium: 154.65, fin: 168 }, jury: true, pays: [{ id: 1, debut: 23 }, { id: 2, debut: 60 }], dernier: 1, gagnant: 2 }
  assert.deepEqual([1, 9.9, 11, 60, 125, 128.5, 140, 150, 156].map((t) => sceneCoeurs(t, plan)), ['stop', 'stop', 'pays', 'pays', 'rebours', 'remontee', 'remontee', 'victoire', 'podium'])
  assert.equal(departsOndes('stop', plan).length, 7); assert.equal(departsOndes('pays', plan, 61)[0], 60); assert.equal(departsOndes('victoire', plan)[0], 149.65)
  assert.ok(etatFond(160, plan).force >= 0.6)
})
