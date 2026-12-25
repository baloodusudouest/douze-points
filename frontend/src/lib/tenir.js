/** 1.50 : un nom tient toujours en entier : trop large pour sa place, il rétrécit (jamais de « Autric… »). Pour un élément sur une
 * ligne, à la largeur bornée ; refait quand la police arrive et quand la place change. `use:tenir={texte}`. */
export function tenir(n) {
  let mort = false
  const ajuster = () => {
    if (mort || !n.isConnected) return
    n.style.fontSize = ''
    if (n.scrollWidth <= n.clientWidth || !n.clientWidth) return
    const taille = parseFloat(getComputedStyle(n).fontSize)
    n.style.fontSize = `${Math.max(taille * 0.35, Math.floor((taille * n.clientWidth) / n.scrollWidth * 0.98 * 10) / 10)}px`
  }
  ajuster()
  document.fonts?.ready.then(ajuster)
  addEventListener('resize', ajuster)
  return { update: ajuster, destroy() { mort = true; removeEventListener('resize', ajuster) } }
}
