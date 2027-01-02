// 1.77 (demande du propriétaire du 01/01/2027) : « une vidéo des différents écrans pour les invités ». La vraie page du téléphone
// (pages/DemoInvite.svelte, soirée inventée de demoInvite.js), menée par un doigt dessiné : elle note, écrit, lit, range et envoie pour de vrai.
// Un film : l'étape où la page s'ouvre, ce qu'on lit à côté, et ses gestes. Un geste qui ne trouve pas son bouton passe : le film continue.
export const FILMS = [
  { cle: 'noter', etape: 'noter', nom: 'Invité : noter', dit: 'Chacun note sur 20, au quart de point, et voit où tombe la chanson.', gestes: [['pause', 900], ['curseur', 17], ['pause', 500], ['clic', '[aria-label="Un cran de plus"]'], ['clic', '[aria-label="Un cran de plus"]'], ['pause', 1400]] },
  { cle: 'commentaire', etape: 'noter', nom: 'Invité : commenter', dit: 'Un mot signé sur la chanson, lu au dévoilement.', gestes: [['curseur', 16.5], ['ecrire', 'textarea', 'Le refrain me reste en tête !'], ['pause', 900], ['clic', '[data-suite]'], ['pause', 1800]] },
  { cle: 'paroles', etape: 'paroles', nom: 'Invité : les paroles', dit: "Les paroles et leur traduction, sans quitter l'écran de note.", gestes: [['pause', 1800], ['defiler', '[data-corps]', 260], ['pause', 1800]] },
  { cle: 'infos', etape: 'paroles', nom: 'Invité : les infos', dit: "L'artiste, la chanson et le passé du pays au concours.", gestes: [['pause', 500], ['clic', '[data-volet="infos"]'], ['pause', 2000], ['defiler', '[data-corps]', 260], ['pause', 1600]] },
  // 1.84.2 (demande du propriétaire du 02/01/2027) : d'où viennent le décor et le « 12 », et les clins d'œil à repérer
  { cle: 'decor', etape: 'liste', nom: 'Invité : les clins d\'œil', dit: "En haut de la liste, l'épingle raconte le décor de la télé, le « 12 » et les clins d'œil à repérer.", gestes: [['pause', 900], ['clic', '[data-clins]'], ['pause', 2600], ['defiler', '[data-clins-feuille] .texte', 300], ['pause', 2400], ['defiler', '[data-clins-feuille] .texte', 420], ['pause', 2400], ['bouton', 'Fermer', '[data-clins-feuille]'], ['pause', 600]] },
  { cle: 'classement', etape: 'classement', nom: 'Invité : son classement', dit: "Dans l'ordre de ses notes ou du passage, et chaque ligne se glisse où l'on veut.", gestes: [['pause', 700], ['clic', '[data-tri="passage"]'], ['pause', 1900], ['clic', '[data-tri="classement"]'], ['pause', 1000], ['tirer', 'ol .rang:nth-child(3) [data-poignee]', -2], ['pause', 1000], ['tirer', 'ol .rang:nth-child(2) [data-poignee]', 1], ['pause', 1500]] },
  { cle: 'envoyer', etape: 'classement', nom: 'Invité : envoyer', dit: 'Un dernier regard, et le classement part.', gestes: [['pause', 500], ['bouton', 'Envoyer mon classement'], ['pause', 1100], ['bouton', 'Envoyer mon classement', '[role="alertdialog"]'], ['pause', 2200]] },
  { cle: 'jumeaux', etape: 'jumeaux', nom: 'Invité : son jumeau de vote', dit: 'Après le dévoilement : son jumeau de vote, puis le podium et le classement.', gestes: [['pause', 3000], ['defiler', null, 420], ['pause', 1900], ['defiler', null, 1000], ['pause', 1800]] },
  { cle: 'explorer', etape: 'jumeaux', nom: 'Invité : explorer les notes', dit: 'Toutes les notes et tous les mots, pays par pays et invité par invité.', gestes: [['pause', 400], ['bouton', 'Les pays'], ['pause', 1500], ['clic', '[aria-label="Pays suivant"]'], ['pause', 1700], ['bouton', 'Les invités'], ['pause', 2400]] },
]

const doux = (u) => u * u * (3 - 2 * u), borne = (u) => Math.min(1, Math.max(0, u))
/** Le temps d'un trajet de `d` pixels : ni saut sur un court, ni longueur sur un grand. */
export const dureeTrajet = (d) => Math.round(Math.min(900, 320 + d * 1.25))
/** Où est le doigt à la part `u` du trajet, de `a` vers `b` ; `b` peut bouger en route (la page glisse) : on arrive toujours dessus. */
export const entre = (a, b, u) => { const k = doux(borne(u)); return { x: a.x + (b.x - a.x) * k, y: a.y + (b.y - a.y) * k } }

/** Joue un film dans cette page. `vivant()` : faux dès qu'on passe à autre chose.
 * 1.79.2 (remarque du propriétaire : le doigt et le curseur sautaient) : le doigt garde sa place d'un geste à l'autre, avance image par image,
 * et vise son bouton là où il est à cet instant, pas là où il était au départ. */
export async function jouerFilm({ gestes }, vivant) {
  const attendre = (ms) => new Promise((ok) => setTimeout(ok, ms)), image = () => new Promise((ok) => requestAnimationFrame(ok)), voir = (e) => e && e.getClientRects().length > 0
  const doigt = Object.assign(document.createElement('div'), { className: 'doigt-film', ariaHidden: 'true' })
  document.body.append(doigt)
  let ici = null          // où est le doigt ; rien : il n'est pas encore entré
  // `translate`, jamais `transform` : `scale` (l'appui) multiplie `transform`, et le doigt filait de 22 % vers le coin à chaque clic
  const mettre = (p) => { ici = p; doigt.style.translate = `${p.x}px ${p.y}px` }
  const montrer = (oui) => { doigt.style.opacity = oui ? '1' : '0' }
  /** `f(u)` à chaque image pendant `ms`, de 0 à 1. Une image en retard (la page travaille) ralentit le geste ; elle ne le fait pas sauter. */
  async function animer(ms, f) { for (let fait = 0, t = performance.now(); fait < ms && vivant(); ) { await image(); const n = performance.now(); fait += Math.min(n - t, 24); t = n; f(borne(fait / ms)) } }
  const centre = (e) => { const r = e.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2 } }
  /** Attend qu'un élément ne bouge plus (la page qui se met en place, un défilement). */
  async function pose(e, max = 1500) {
    const debut = performance.now()
    for (let calme = 0, a = centre(e); calme < 8 && vivant() && performance.now() - debut < max; ) { await image(); const b = centre(e); calme = Math.abs(a.x - b.x) + Math.abs(a.y - b.y) < 0.5 ? calme + 1 : 0; a = b }
  }
  async function rejoindre(cible) {
    const b = cible()
    if (!ici) mettre({ x: b.x + 40, y: Math.min(innerHeight - 30, b.y + 110) })          // il entre d'un peu plus bas, pas du coin de l'écran
    const a = ici
    montrer(true)
    await animer(dureeTrajet(Math.hypot(b.x - a.x, b.y - a.y)), (u) => mettre(entre(a, cible(), u)))
  }
  const trouver = async (chercher) => { for (let k = 0; k < 40 && vivant(); k++) { const e = chercher(); if (voir(e)) return e; await attendre(100) } return null }
  const parTexte = (texte, dans) => () => [...(dans ? document.querySelector(dans) : document)?.querySelectorAll('button') ?? []].find((b) => b.textContent.trim().startsWith(texte))
  async function toucher(e) {
    if (!e) return
    e.scrollIntoView({ block: 'nearest', behavior: 'smooth' }); await pose(e)
    await rejoindre(() => centre(e)); await attendre(120)
    doigt.classList.add('appuie'); await attendre(170)
    if (vivant()) e.click()
    doigt.classList.remove('appuie'); await attendre(220)
  }
  const FAIRE = {
    pause: attendre,
    clic: async (sel) => toucher(await trouver(() => document.querySelector(sel))),
    bouton: async (texte, dans) => toucher(await trouver(parTexte(texte, dans))),
    curseur: async (vers, ms = 2400) => {
      const c = await trouver(() => document.querySelector('input.curseur'))
      if (!c) return
      await pose(c)
      // le milieu du bouton du curseur (2,25 rem, pages invite/Invite.svelte) pour la note `v`
      const bouton = (v) => { const r = c.getBoundingClientRect(), d = 2.25 * parseFloat(getComputedStyle(document.documentElement).fontSize); return { x: r.left + d / 2 + (r.width - d) * (v / 20), y: r.top + r.height / 2 } }
      const a = +c.value
      await rejoindre(() => bouton(a)); await attendre(120)
      doigt.classList.add('appuie'); await attendre(170)
      await animer(ms, (u) => {
        const v = a + (vers - a) * doux(u), cran = Math.round(v * 4) / 4
        if (+c.value !== cran) { c.value = cran; c.dispatchEvent(new Event('input', { bubbles: true })) }
        mettre(bouton(v))
      })
      await attendre(150); doigt.classList.remove('appuie'); await attendre(220)
    },
    // une ligne du classement tenue par sa poignée, de `lignes` places (négatif : vers le haut)
    tirer: async (sel, lignes) => {
      const p = await trouver(() => document.querySelector(sel))
      if (!p) return
      p.scrollIntoView({ block: 'nearest' }); await pose(p)
      await rejoindre(() => centre(p)); await attendre(120)
      const a = centre(p), loin = lignes * p.closest('li').offsetHeight
      const dire = (type, y) => p.dispatchEvent(new PointerEvent(type, { bubbles: true, cancelable: true, isPrimary: true, pointerId: 1, button: type === 'pointermove' ? -1 : 0, clientX: a.x, clientY: y }))
      doigt.classList.add('appuie'); dire('pointerdown', a.y); await attendre(220)
      await animer(900, (u) => { const y = a.y + loin * doux(u); dire('pointermove', y); mettre({ x: a.x, y }) })
      await attendre(200); dire('pointerup', a.y + loin)
      doigt.classList.remove('appuie'); await attendre(260)
    },
    ecrire: async (sel, texte) => {
      const t = await trouver(() => document.querySelector(sel))
      await toucher(t)
      if (!t) return
      montrer(false)          // le doigt s'efface : on lit ce qui s'écrit
      t.value = ''
      for (const l of texte) { if (!vivant()) return; t.value += l; t.dispatchEvent(new Event('input', { bubbles: true })); await attendre(55) }
    },
    defiler: async (sel, de) => {
      const e = sel ? await trouver(() => document.querySelector(sel)) : document.scrollingElement
      if (!e) return
      const a = e.scrollTop, b = Math.min(a + de, e.scrollHeight - e.clientHeight)
      montrer(false)
      await animer(1600, (u) => { e.scrollTop = a + (b - a) * doux(u) })
    },
  }
  document.documentElement.classList.add('film-invite')
  try { await document.fonts?.ready; for (const [quoi, ...args] of gestes) { if (!vivant()) return; await FAIRE[quoi](...args) } } finally { doigt.remove(); document.documentElement.classList.remove('film-invite') }
}
