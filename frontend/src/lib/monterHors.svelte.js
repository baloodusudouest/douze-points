// 1.86 : un composant monté hors de la page, mis à jour à la demande : la vidéo du dévoilement y lit le dessin du direct (svgToile.js).
import { flushSync, mount, unmount } from 'svelte'
/** Rend { boite, poser(valeurs), detruire() }. À appeler sous l'habillage voulu (habillage.js, `sous`). */
export function monterHors(Composant, valeurs) {
  const props = $state({ ...valeurs }), boite = document.createElement('div'), c = mount(Composant, { target: boite, props })
  flushSync()
  return { boite, poser(v) { Object.assign(props, v); flushSync() }, detruire() { unmount(c) } }
}
