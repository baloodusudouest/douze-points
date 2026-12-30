<script module>
  // la chanson, lue d'avance pendant les arrivées : { version, url }
  let garde = null
  const adresse = (version) => `/api/videos/mode_emploi?v=${version}`
  export async function chansonDAvance(version) {
    if (garde?.version === version) return
    if (garde?.url) URL.revokeObjectURL(garde.url)
    const ici = (garde = { version, url: null })
    try {
      const r = await fetch(adresse(version), { credentials: 'same-origin' })
      if (!r.ok) throw new Error(String(r.status))
      const b = await r.blob()
      if (garde === ici) ici.url = URL.createObjectURL(b)
    } catch { /* lue en direct du NAS */ }
  }
</script>
<script>
  // 1.71 : le mode d'emploi en chanson (vidéo déposée dans Réglages › Ouverture). `debut` (ms) : où elle en est si l'écran vient d'être rouvert.
  // Finie, sa dernière image reste ; elle ne se lit pas ou se fige : `onpanne`, l'ancien mode d'emploi prend la suite.
  import { onMount } from 'svelte'
  let { version, debut = 0, onfin = () => {}, onpanne = () => {} } = $props()
  let v = $state(null), finie = $state(false), tarde = $state(false)
  const src = (() => (garde?.version === version && garde.url) || adresse(version))()
  onMount(() => {
    let dit = false, minuterie, avant = -1, fige = 0
    const panne = () => { if (dit) return; dit = true; clearInterval(minuterie); onpanne() }
    const fin = () => { if (dit) return; dit = true; clearInterval(minuterie); finie = true; onfin(); minuterie = setTimeout(() => (tarde = true), 4000) }
    v.onerror = panne
    v.onended = fin
    v.onloadedmetadata = () => { if (debut > 6000) v.currentTime = Math.min(debut / 1000, v.duration - 0.5) }
    v.play().catch(() => { v.muted = true; v.play().catch(panne) })          // son refusé : les sous-titres restent
    minuterie = setInterval(() => {
      if (v.currentTime !== avant) { avant = v.currentTime; fige = 0 } else if (++fige >= 10) panne()
    }, 1000)
    return () => { dit = true; clearInterval(minuterie); clearTimeout(minuterie); v?.pause(); v?.removeAttribute('src') }
  })
</script>

<div class="chanson" data-chanson={finie ? 'finie' : 'joue'}>
  <!-- svelte-ignore a11y_media_has_caption : les sous-titres sont dans l'image -->
  <video bind:this={v} {src} playsinline preload="auto"></video>
  {#if tarde}<p>Le générique arrive…</p>{/if}
</div>

<style>
  .chanson { position: fixed; inset: 0; z-index: 55; background: #000; }
  video { width: 100%; height: 100%; object-fit: contain; }
  p { position: absolute; inset: auto 0 9vh; text-align: center; font-size: clamp(1.5rem, 2.4vw, 3rem); opacity: 0.75; }
</style>
