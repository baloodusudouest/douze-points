// 1.77 (demande du propriétaire du 01/01/2027) : « une vidéo des différents écrans pour les invités ». La vraie page du téléphone
// (pages/DemoInvite.svelte, soirée inventée de demoInvite.js), menée par un doigt dessiné : elle note, écrit, lit, range et envoie pour de vrai.
// Un film : l'étape où la page s'ouvre, ce qu'on lit à côté, et ses gestes. Un geste qui ne trouve pas son bouton passe : le film continue.
export const FILMS = [
  { cle: 'noter', etape: 'noter', nom: 'Invité : noter', dit: 'Chacun note sur 20, au curseur ou au quart de point.', gestes: [['pause', 900], ['curseur', 17], ['pause', 500], ['clic', '[aria-label="Un cran de plus"]'], ['clic', '[aria-label="Un cran de plus"]'], ['pause', 1400]] },
  { cle: 'commentaire', etape: 'noter', nom: 'Invité : commenter', dit: 'Un mot signé sur la chanson, lu au dévoilement.', gestes: [['curseur', 16.5, 300], ['ecrire', 'textarea', 'Le refrain me reste en tête !'], ['pause', 900], ['clic', '[data-suite]'], ['pause', 1800]] },
  { cle: 'paroles', etape: 'paroles', nom: 'Invité : les paroles', dit: "Les paroles et leur traduction, sans quitter l'écran de note.", gestes: [['pause', 1800], ['defiler', '[data-corps]', 260], ['pause', 1800]] },
  { cle: 'infos', etape: 'paroles', nom: 'Invité : les infos', dit: "L'artiste, la chanson et le passé du pays au concours.", gestes: [['pause', 500], ['clic', '[data-volet="infos"]'], ['pause', 2000], ['defiler', '[data-corps]', 260], ['pause', 1600]] },
  { cle: 'classement', etape: 'classement', nom: 'Invité : son classement', dit: 'Par passage, par note, ou son classement, à ranger comme il veut.', gestes: [['pause', 700], ['clic', '[data-tri="passage"]'], ['pause', 1900], ['clic', '[data-tri="note"]'], ['pause', 1900], ['clic', '[data-tri="classement"]'], ['pause', 1000], ['clic', 'ol .rang:nth-child(3) [aria-label^="Monter"]'], ['pause', 1000], ['clic', 'ol .rang:nth-child(2) [aria-label^="Monter"]'], ['pause', 1500]] },
  { cle: 'envoyer', etape: 'classement', nom: 'Invité : envoyer', dit: 'Un dernier regard, et le classement part.', gestes: [['pause', 500], ['bouton', 'Envoyer mon classement'], ['pause', 1100], ['bouton', 'Envoyer mon classement', '[role="alertdialog"]'], ['pause', 2200]] },
  { cle: 'jumeaux', etape: 'jumeaux', nom: 'Invité : son jumeau de vote', dit: 'Après le dévoilement : son jumeau de vote, puis le podium et le classement.', gestes: [['pause', 3000], ['defiler', null, 420], ['pause', 1900], ['defiler', null, 1000], ['pause', 1800]] },
  { cle: 'explorer', etape: 'jumeaux', nom: 'Invité : explorer les notes', dit: 'Toutes les notes et tous les mots, pays par pays et invité par invité.', gestes: [['pause', 400], ['bouton', 'Les pays'], ['pause', 1500], ['clic', '[aria-label="Pays suivant"]'], ['pause', 1700], ['bouton', 'Les invités'], ['pause', 2400]] },
]

/** Joue un film dans cette page. `vivant()` : faux dès qu'on passe à autre chose. */
export async function jouerFilm({ gestes }, vivant) {
  const attendre = (ms) => new Promise((ok) => setTimeout(ok, ms)), voir = (e) => e && e.getClientRects().length > 0
  const doigt = Object.assign(document.createElement('div'), { className: 'doigt-film', ariaHidden: 'true' })
  document.body.append(doigt)
  const trouver = async (chercher) => { for (let k = 0; k < 40 && vivant(); k++) { const e = chercher(); if (voir(e)) return e; await attendre(100) } return null }
  const parTexte = (texte, dans) => () => [...(dans ? document.querySelector(dans) : document)?.querySelectorAll('button') ?? []].find((b) => b.textContent.trim().startsWith(texte))
  const poser = async (x, y, ms = 550) => { doigt.style.transitionDuration = `${ms}ms`; doigt.style.transform = `translate(${x}px, ${y}px)`; doigt.style.opacity = '1'; await attendre(ms + 60) }
  async function toucher(e) {
    if (!e) return
    e.scrollIntoView({ block: 'nearest', behavior: 'smooth' }); await attendre(250)
    const r = e.getBoundingClientRect()
    await poser(r.left + r.width / 2, r.top + r.height / 2)
    doigt.classList.add('appuie'); await attendre(130)
    if (vivant()) e.click()
    doigt.classList.remove('appuie'); await attendre(180)
  }
  const FAIRE = {
    pause: attendre,
    clic: async (sel) => toucher(await trouver(() => document.querySelector(sel))),
    bouton: async (texte, dans) => toucher(await trouver(parTexte(texte, dans))),
    curseur: async (vers, ms = 1900) => {
      const c = await trouver(() => document.querySelector('input.curseur'))
      if (!c) return
      const r = c.getBoundingClientRect(), a = +c.value, x = (v) => r.left + 14 + (r.width - 28) * (v / 20), y = r.top + r.height / 2
      await poser(x(a), y); doigt.classList.add('appuie')
      const debut = performance.now()
      for (let u = 0; u < 1 && vivant(); ) {
        u = Math.min(1, (performance.now() - debut) / ms)
        const v = Math.round((a + (vers - a) * (u * u * (3 - 2 * u))) * 4) / 4
        c.value = v; c.dispatchEvent(new Event('input', { bubbles: true }))
        doigt.style.transitionDuration = '0ms'; doigt.style.transform = `translate(${x(v)}px, ${y}px)`
        await attendre(30)
      }
      doigt.classList.remove('appuie')
    },
    ecrire: async (sel, texte) => {
      const t = await trouver(() => document.querySelector(sel))
      await toucher(t)
      if (!t) return
      t.value = ''
      for (const l of texte) { if (!vivant()) return; t.value += l; t.dispatchEvent(new Event('input', { bubbles: true })); await attendre(55) }
    },
    defiler: async (sel, de) => {
      const e = sel ? await trouver(() => document.querySelector(sel)) : document.scrollingElement
      if (!e) return
      const a = e.scrollTop, b = Math.min(a + de, e.scrollHeight - e.clientHeight), debut = performance.now(), ms = 1400
      doigt.style.opacity = '0'
      for (let u = 0; u < 1 && vivant(); ) { u = Math.min(1, (performance.now() - debut) / ms); e.scrollTop = a + (b - a) * (u * u * (3 - 2 * u)); await attendre(16) }
    },
  }
  try { for (const [quoi, ...args] of gestes) { if (!vivant()) return; await FAIRE[quoi](...args) } } finally { doigt.remove() }
}
