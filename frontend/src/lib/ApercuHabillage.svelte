<script>
  // 1.51 : un habillage vu dans la régie, sans toucher à la télé ni à l'allure de la page (tout se dessine sous `sous`).
  // Fixe : une image du décor (la vignette). `anime` : quatre moments à la suite, un écran calme, un drapeau, le rebours, le 12.
  import { champRebours, champTrame, DRAPEAU, FETES, nouveauChamp, passer, copier, PASSAGE_S } from './coeurs.js'
  import { creerPeintre } from './decors.js'
  import { bandes } from './fond.js'
  import { DEPART, police, sous } from './habillage.js'
  let { habillage, anime = false } = $props()        // { id, donnees } ; sans données : Cœurs
  let toile = $state(null), panne = $state(''), visible = $state(false)
  const DUREE = 3.2
  const cadre = { x: 0.3, y: 0.36, l: 0.4, h: 0.28 }
  // un drapeau inventé : trois bandes, dans les deux formes que lisent les décors
  const COULEURS = ['#0b6b4f', '#f7f2e4', '#c8402a']
  const plan = bandes({ couleurs: COULEURS.map((c) => [1, 3, 5].map((k) => parseInt(c.slice(k, k + 2), 16))) })
  function drapeau() {
    const c = Object.assign(document.createElement('canvas'), { width: 384, height: 216 }), g = c.getContext('2d')
    COULEURS.forEach((x, i) => { g.fillStyle = x; g.fillRect(i * 128, 0, 128, 216) })
    return c
  }

  // vingt décors d'un coup figeraient la page : chacun attend d'être à l'écran
  $effect(() => {
    if (!toile) return
    const guet = new IntersectionObserver((v) => { if (v.some((x) => x.isIntersecting)) { visible = true; guet.disconnect() } }, { rootMargin: '150px' })
    guet.observe(toile)
    return () => guet.disconnect()
  })
  $effect(() => {
    if (!toile || !visible) return
    const h = habillage?.donnees ? { id: habillage.id || 'apercu', donnees: habillage.donnees } : null, e = h?.donnees ?? DEPART, monde = e.decor.nom !== 'motif'
    const image = drapeau(), pays = DRAPEAU(plan.p, plan.L, plan.H, 3)
    const reduit = matchMedia('(prefers-reduced-motion: reduce)').matches
    const scene = (ch, n, s, t) => {
      if (n === 2) return monde ? champTrame(ch, s, { sujet: { type: 'rebours', t: 1 + t } }) : champRebours(ch, 1 + t, s)
      if (n === 1) return champTrame(ch, s, monde ? { trous: [cadre], sujet: { type: 'drapeau', image, force: 1, dose: 0 } } : { couleur: pays, trous: [cadre] })
      if (n === 3) return champTrame(ch, s, monde ? { trous: [{ x: 0.3, y: 0.74, l: 0.4, h: 0.14 }], sujet: { type: 'douze', feu: 1, s: t } } : { couleur: FETES, trous: [cadre] })
      return champTrame(ch, s, { trous: [cadre], vif: !!e.decor.vif })
    }
    let boucle = 0, vu = -1000, fini = false
    const g = toile.getContext('2d'), ecrire = (texte, n) => {
      if (n > 1 && monde) return
      const vif = n === 0 && e.decor.vif
      g.save(); g.fillStyle = vif ? vif.texte : e.textes.texte; g.textAlign = 'center'; g.textBaseline = 'middle'; g.shadowColor = vif ? 'transparent' : '#000'; g.shadowBlur = 14
      g.font = `${e.textes.police.graisse} ${Math.round(toile.height * 0.1)}px "${e.textes.police.famille}"`; g.fillText(texte, toile.width / 2, toile.height / 2, toile.width * 0.44); g.restore()
    }
    police(h?.donnees).then(() => {
      if (fini) return
      const debut = performance.now(), ch = nouveauChamp()
      let peindre, avant = null, n0 = 0
      const image1 = (ms) => {
        const s = ms / 1000, tour = Math.floor(s / DUREE), n = tour % 4, t = s % DUREE
        if (tour !== n0) { avant = copier(ch); n0 = tour }
        sous(h, () => {
          peindre ??= creerPeintre(toile)
          scene(ch, n, s + 7, t)
          if (t < PASSAGE_S && avant) passer(avant, ch, t)
          peindre(ch)
        })
        if (n !== 2) ecrire(['Bonsoir', 'Un pays', '', '12 points'][n], n)
      }
      const dessiner = (ms) => { try { image1(ms) } catch (x) { console.warn(x); panne = 'Ce décor ne se dessine pas sur cet appareil.'; return false } return true }
      if (!dessiner(0) || !anime || reduit) return
      const suite = (ms) => { if (ms - vu >= 40) { vu = ms; if (!dessiner(performance.now() - debut)) return } boucle = requestAnimationFrame(suite) }
      boucle = requestAnimationFrame(suite)
    })
    return () => { fini = true; cancelAnimationFrame(boucle) }
  })
</script>

{#if panne}<p class="text-petit text-muted-foreground" role="status">{panne}</p>{:else}
  {#key habillage}<canvas bind:this={toile} width={anime ? 960 : 480} height={anime ? 540 : 270} class="block aspect-video w-full rounded-lg" aria-hidden="true" data-apercu-habillage={habillage?.nom}></canvas>{/key}
{/if}
