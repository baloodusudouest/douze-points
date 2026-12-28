<script>
  // 1.60 : le logo « 12 points, la soirée » de la ville hôte, dessiné comme dans le générique. Hauteur : 1em, comme Logo.
  import { douze, peindreDouze, srcDouze } from './douze.svelte.js'
  import { E, police } from './habillage.js'
  let toile = $state(null)
  const L = 900, H = Math.ceil(peindreDouze(null, null, '', 0, 0, L))
  $effect(() => {
    const { id, ville } = douze, c = toile
    if (!c || !id) return
    let fini = false
    const img = new Image(); img.src = srcDouze(id)
    const peindre = () => { if (fini) return; const g = c.getContext('2d'); g.clearRect(0, 0, L, H); peindreDouze(g, img, ville, 0, 0, L); c.dataset.pret = id }
    Promise.all([img.decode(), police(E), document.fonts.load('500 40px "Inter Variable"')]).then(peindre).catch(() => {})
    return () => { fini = true }
  })
</script>

<canvas bind:this={toile} width={L} height={H} role="img" aria-label="12 points, la soirée : {douze.ville}" data-douze={douze.id} style="height: 1em; width: auto; aspect-ratio: {L} / {H}"></canvas>
