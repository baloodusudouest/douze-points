// 1.52 : copier un texte. En http sur le Wi-Fi, pas de presse-papiers moderne : `montrer(texte)` l'affiche dans une zone, que l'on sélectionne.
export async function copier(texte, montrer) {
  try {
    if (!window.isSecureContext || !navigator.clipboard) throw new Error('pas de presse-papiers moderne')
    await navigator.clipboard.writeText(texte)
    return 'Copié.'
  } catch {
    const zone = await montrer(texte)
    zone?.select()
    try { return document.execCommand('copy') ? 'Copié.' : 'Sélectionné : copie-le à la main.' } catch { return 'Sélectionné : copie-le à la main.' }
  }
}
/** Le texte d'un fichier choisi (la réponse d'une IA, enregistrée) ; 120 Ko au plus. */
export async function lireFichier(e) {
  const f = e.currentTarget.files[0]; e.currentTarget.value = ''
  if (!f) return null
  if (f.size > 120 * 1024) throw new Error('Ce fichier est trop lourd pour un habillage.')
  return f.text()
}
