/** Vrai si ce navigateur peut faire le film tout seul : un ordinateur, page sûre (https), WebCodecs. Jamais un téléphone
 * ni une tablette (lent, et l'écran se verrouille) : le bouton « Préparer la vidéo » y reste possible. */
export function ordinateurCapable() {
  if (typeof window === 'undefined' || !window.isSecureContext || !('VideoEncoder' in window) || !('VideoFrame' in window)) return false
  return !/Android|iPhone|iPad|iPod|Mobile/i.test(navigator.userAgent) && !(/Macintosh/.test(navigator.userAgent) && navigator.maxTouchPoints > 1)
}
