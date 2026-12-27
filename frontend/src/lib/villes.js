// 1.55 (demande du propriétaire du 27/12/2026) : le pays d'une ville, d'après la table du serveur (app/villes.json, GET /api/villes :
// les grandes villes d'Europe et toutes celles qui ont reçu l'Eurovision, avec leurs écritures : Vienne, Vienna, Wien).
import { api } from './api.js'

const LETTRES = { 'ø': 'o', 'ł': 'l', 'đ': 'd', 'ð': 'd', 'þ': 'th', 'æ': 'ae', 'œ': 'oe', 'ı': 'i', 'ß': 'ss' }
/** « Saint-Étienne », « saint etienne » : la même ville (même règle que `cle_ville`, app/main.py). */
export const cleVille = (nom) => (nom || '').toLowerCase().normalize('NFD').replace(/\p{Mn}/gu, '')
  .replace(/[øłđðþæœıß]/g, (x) => LETTRES[x]).replace(/['’.-]/g, ' ').trim().split(/\s+/).join(' ')

/** { noms : à proposer, trouver(ville) : son code de pays, ou '' }. */
export function annuaire(villes) {
  const codes = new Map(), noms = []
  for (const [code, liste] of Object.entries(villes))
    for (const formes of liste) { noms.push({ nom: formes[0], code }); for (const f of formes) codes.set(cleVille(f), code) }
  return { noms: noms.sort((a, b) => a.nom.localeCompare(b.nom, 'fr')), trouver: (ville) => codes.get(cleVille(ville)) ?? '' }
}

let promesse = null
export const chargerVilles = () => (promesse ??= api.get('/api/villes').then(annuaire).catch(() => { promesse = null; return annuaire({}) }))
