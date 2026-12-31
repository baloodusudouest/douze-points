// 1.75 (choix du propriétaire du 31/12/2026) : ce qui se dépose par émission (génériques, mode d'emploi, sons). L'ordre de choix est
// partout le même : le fichier de l'émission, sinon le repli, sinon ce que l'appli fournit.
export const PAR_EMISSION = [{ cle: 'demi1', nom: 'Première demi-finale' }, { cle: 'demi2', nom: 'Seconde demi-finale' }, { cle: 'finale', nom: 'Finale' }]
export const nomEmission = (cle) => PAR_EMISSION.find((e) => e.cle === cle)?.nom ?? ''
/** « hymne_demi1 » → ['hymne', 'demi1'] ; « hymne » → ['hymne', '']. */
export function separer(nom) {
  const m = String(nom).match(/^(.*)_(demi1|demi2|finale)$/)
  return m ? [m[1], m[2]] : [String(nom), '']
}
