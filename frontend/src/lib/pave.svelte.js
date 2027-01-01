// 1.76 (demande du propriétaire du 01/01/2027) : chaque pavé des Réglages se replie sur son titre et sa description. `{@attach pave()}` sur la
// section : le titre est son premier h2, la description le paragraphe juste après. Le choix reste dans ce navigateur. Rien n'est démonté : un
// réglage en cours n'est pas perdu. Le style est dans app.css (`data-pave`).
import { mount, unmount } from 'svelte'
import { SvelteMap } from 'svelte/reactivity'
import PlierPave from './components/PlierPave.svelte'

const CLE = 'douze-points:paves-plies'
const lire = () => { try { return new Set(JSON.parse(localStorage.getItem(CLE)) ?? []) } catch { return new Set() } }
const paves = new SvelteMap()          // titre → { etat, poser(plie) }
function garder() { try { localStorage.setItem(CLE, JSON.stringify([...paves].filter(([, p]) => p.etat.plie).map(([t]) => t))) } catch { /* stockage fermé : le temps de la visite */ } }

export const toutPlie = () => paves.size > 0 && [...paves.values()].every((p) => p.etat.plie)
export function plierTout(plie) { for (const p of paves.values()) p.poser(plie); garder() }

/** `ouvrir` : ce pavé est demandé par un lien : déplié cette fois, sans changer le choix gardé. */
export const pave = (ouvrir = false) => (section) => {
  const h2 = section.querySelector('h2')
  if (!h2) return
  const titre = h2.textContent.trim(), etat = $state({ plie: false })
  let tete = h2
  while (tete.parentElement !== section && tete.nextElementSibling?.tagName !== 'P') tete = tete.parentElement
  tete.dataset.garde = ''; tete.style.paddingInlineEnd = '3.25rem'
  if (tete.nextElementSibling?.tagName === 'P') tete.nextElementSibling.dataset.garde = ''
  for (let e = tete.parentElement; e !== section; e = e.parentElement) e.dataset.corps = ''
  const poser = (plie) => { etat.plie = plie; section.dataset.pave = plie ? 'plie' : 'ouvert' }
  poser(!ouvrir && lire().has(titre))
  const bouton = mount(PlierPave, { target: section, props: { etat, titre, onplier: () => { poser(!etat.plie); garder() } } })
  paves.set(titre, { etat, poser })
  return () => { paves.delete(titre); unmount(bouton) }
}
