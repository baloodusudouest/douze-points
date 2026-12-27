<script>
  // 1.53 (demande du propriétaire du 26/12/2026) : tous les écrans de la télé dans un habillage, joués en petit dans la régie. Les vrais écrans, dans
  // un cadre (pages/Visite.svelte) : ni la télé, ni l'allure de la régie, ni aucune soirée n'est touchée.
  import { SCENES } from './visite.js'
  import { Button } from './components/ui/button/index.js'
  let { habillage } = $props()               // { id, nom, donnees } ; sans données : Cœurs
  const L = 1280, H = 720
  let cadre = $state(null), scene = $state(null), largeur = $state(0), n = $state(0), note = $state('')
  let fois = 0
  const echelle = $derived(largeur / L)
  const envoyer = (m) => cadre?.contentWindow?.postMessage({ visite: m }, location.origin)
  const donner = () => envoyer({ ecran: n, fois, habillage: habillage?.donnees ? { id: habillage.id || 'apercu', donnees: $state.snapshot(habillage.donnees) } : null })
  function recevoir(e) {
    const m = e.data?.visite
    if (e.origin !== location.origin || e.source !== cadre?.contentWindow || !m) return
    if (m.pret) donner()
    if (m.note) note = m.note
    if (Number.isInteger(m.ecran) && m.fois === fois) n = m.ecran          // une réponse partie avant la dernière demande ne compte pas
  }
  const aller = (k) => { n = k; envoyer({ aller: k, fois: ++fois }) }
  const enGrand = () => scene?.requestFullscreen?.().catch(() => {})
</script>

<svelte:window onmessage={recevoir} />

<div class="grid gap-2" data-visite={SCENES[n].cle}>
  <div class="scene" bind:this={scene} bind:clientWidth={largeur}>
    <!-- un autre habillage : un autre cadre, qui montre le même écran : on compare -->
    {#key habillage}<iframe bind:this={cadre} src="/#/tele?visite=1" title="Les écrans de la télé, avec une soirée inventée" tabindex="-1" style="width: {L}px; height: {H}px; transform: translateY(-50%) scale({echelle})"></iframe>{/key}
  </div>
  <div class="flex flex-wrap items-center gap-2">
    <Button variant="outline" size="sm" disabled={n === 0} onclick={() => aller(n - 1)} data-visite-avant>Précédent</Button>
    <Button variant="outline" size="sm" disabled={n === SCENES.length - 1} onclick={() => aller(n + 1)} data-visite-apres>Suivant</Button>
    <label class="min-w-0 flex-1 basis-56"><span class="sr-only">Écran montré</span>
      <select class="saisie w-full" value={n} onchange={(e) => aller(+e.currentTarget.value)} data-visite-ecran>
        {#each SCENES as s, k (s.cle)}<option value={k}>{k + 1}/{SCENES.length} · {s.nom}</option>{/each}
      </select></label>
    {#if typeof document !== 'undefined' && document.fullscreenEnabled}<Button variant="outline" size="sm" onclick={enGrand}>Plein écran</Button>{/if}
  </div>
  <p class="text-petit text-muted-foreground">Les vrais écrans, sans le son, avec des invités et des votes inventés. Autour des prénoms, dans l'hymne : tes photos du tag des Réglages, au hasard. Tout s'enchaîne seul en quatre minutes.</p>
  {#if note}<p class="text-petit text-muted-foreground" role="status" data-visite-note>Photos dessinées à la place des tiennes : {note}</p>{/if}
</div>

<style>
  .scene { position: relative; overflow: hidden; aspect-ratio: 16 / 9; border-radius: 0.5rem; background: #000; }
  iframe { position: absolute; top: 50%; left: 0; transform-origin: 0 50%; border: 0; pointer-events: none; }
</style>
