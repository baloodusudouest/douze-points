// 1.68 : la place des mots de « Stop voting now! » à l'écran, en parts de l'écran (mesurée) : un décor qui a un creux s'ouvre une fois, dès le premier mot.
// Le cœur de Düsseldorf est pointu en bas : les mots y sont plus petits et plus hauts, pour tenir dedans.
const MOTS = [[0.4, 0.18, 0.19, 0.09], [0.245, 0.27, 0.505, 0.15], [0.365, 0.44, 0.27, 0.21], [0.305, 0.65, 0.385, 0.13], [0.29, 0.8, 0.42, 0.06]]
const REDUITS = { battements: { taille: 0.74, haut: -0.14 } }
/** `nom` : le décor. { taille, haut } pour l'écran, et les `trous` du décor. */
export function placeStop(nom) {
  const { taille, haut } = REDUITS[nom] ?? { taille: 1, haut: 0 }
  return { taille, haut, trous: MOTS.map(([x, y, l, h]) => ({ x: 0.5 + (x - 0.5) * taille, y: 0.52 + (y - 0.52) * taille + haut, l: l * taille, h: h * taille, plein: true })) }
}
