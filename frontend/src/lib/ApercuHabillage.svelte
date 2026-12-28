<script>
  // 1.51 : la vignette d'un habillage : une image de son décor, sans toucher à la télé ni à l'allure de la page (tout se dessine sous
  // `sous`). 1.53 : fixe ; pour tout voir bouger, lib/VisiteHabillage.svelte joue les vrais écrans.
  import { champTrame, nouveauChamp } from './coeurs.js'
  import { creerPeintre } from './decors.js'
  import { DEPART, police, sous } from './habillage.js'
  import { preparerPhotos } from './mondes/photo.js'
  let { habillage } = $props()        // { id, donnees } ; sans données : Cœurs
  let toile = $state(null), panne = $state(''), visible = $state(false)
  const cadre = { x: 0.3, y: 0.36, l: 0.4, h: 0.28 }

  // quinze décors d'un coup figeraient la page : chacun attend d'être à l'écran
  $effect(() => {
    if (!toile) return
    const guet = new IntersectionObserver((v) => { if (v.some((x) => x.isIntersecting)) { visible = true; guet.disconnect() } }, { rootMargin: '150px' })
    guet.observe(toile)
    return () => guet.disconnect()
  })
  $effect(() => {
    if (!toile || !visible) return
    const h = habillage?.donnees ? { id: habillage.id || 'apercu', donnees: habillage.donnees } : null, e = h?.donnees ?? DEPART, vif = e.decor.vif
    let fini = false
    Promise.all([police(h?.donnees), preparerPhotos(h?.donnees)]).then(() => {
      if (fini) return
      const g = toile.getContext('2d'), ch = nouveauChamp()
      try { sous(h, () => { champTrame(ch, 7, { trous: [cadre], vif: !!vif }); creerPeintre(toile)(ch) }) } catch (x) { console.warn(x); panne = 'Ce décor ne se dessine pas sur cet appareil.'; return }
      g.save(); g.fillStyle = vif ? vif.texte : e.textes.texte; g.textAlign = 'center'; g.textBaseline = 'middle'; g.shadowColor = vif ? 'transparent' : '#000'; g.shadowBlur = 14
      g.font = `${e.textes.police.graisse} ${Math.round(toile.height * 0.1)}px "${e.textes.police.famille}"`; g.fillText('Bonsoir', toile.width / 2, toile.height / 2, toile.width * 0.44); g.restore()
    })
    return () => { fini = true }
  })
</script>

{#if panne}<p class="text-petit text-muted-foreground" role="status">{panne}</p>{:else}
  {#key habillage}<canvas bind:this={toile} width="480" height="270" class="block aspect-video w-full rounded-lg" aria-hidden="true" data-apercu-habillage={habillage?.nom}></canvas>{/key}
{/if}
