<script module>
  // la chanson, lue d'avance pendant les arrivées : { cle, url } ; 1.75 : une par émission (`nom`)
  let garde = null
  const adresse = (nom, version) => `/api/videos/${nom}?v=${version}`
  export async function chansonDAvance(nom, version) {
    const cle = adresse(nom, version)
    if (garde?.cle === cle) return
    if (garde?.url) URL.revokeObjectURL(garde.url)
    const ici = (garde = { cle, url: null })
    try {
      const r = await fetch(cle, { credentials: 'same-origin' })
      if (!r.ok) throw new Error(String(r.status))
      const b = await r.blob()
      if (garde === ici) ici.url = URL.createObjectURL(b)
    } catch { /* lue en direct du NAS */ }
  }
</script>
<script>
  // 1.71 : le mode d'emploi en chanson (vidéo déposée dans Réglages › Ouverture). `debut` (ms) : où elle en est ; négatif : le temps
  // qui reste avant elle, « Regardez la télé » et son décompte.
  // Finie, sa dernière image reste ; elle ne se lit pas ou se fige : `onpanne`, l'ancien mode d'emploi prend la suite.
  import { onMount } from 'svelte'
  import Trame from './Trame.svelte'
  let { nom = 'mode_emploi', version, debut = 0, onfin = () => {}, onpanne = () => {} } = $props()
  let v = $state(null), finie = $state(false), tarde = $state(false)
  let avantElle = $state((() => Math.max(0, Math.ceil(-debut / 1000)))())
  const src = (() => (garde?.cle === adresse(nom, version) && garde.url) || adresse(nom, version))()
  onMount(() => {
    let dit = false, minuterie, avant = -1, fige = 0
    const panne = () => { if (dit) return; dit = true; clearInterval(minuterie); onpanne() }
    const fin = () => { if (dit) return; dit = true; clearInterval(minuterie); finie = true; onfin(); minuterie = setTimeout(() => (tarde = true), 4000) }
    v.onerror = panne
    v.onended = fin
    v.onloadedmetadata = () => { if (debut > 6000) v.currentTime = Math.min(debut / 1000, v.duration - 0.5) }
    const jouer = () => {
    v.play().catch(() => { v.muted = true; v.play().catch(panne) })          // son refusé : les sous-titres restent
    minuterie = setInterval(() => {
      if (v.currentTime !== avant) { avant = v.currentTime; fige = 0 } else if (++fige >= 10) panne()
    }, 1000)
    }
    const depart = performance.now() - debut
    const compter = () => {
      const reste = depart - performance.now()
      if (reste <= 0) { avantElle = 0; clearInterval(minuterie); jouer() } else avantElle = Math.ceil(reste / 1000)
    }
    if (avantElle) minuterie = setInterval(compter, 100); else jouer()
    return () => { dit = true; clearInterval(minuterie); clearTimeout(minuterie); v?.pause(); v?.removeAttribute('src') }
  })
</script>

<div class="chanson" data-chanson={avantElle ? 'avant' : finie ? 'finie' : 'joue'}>
  <!-- svelte-ignore a11y_media_has_caption : les sous-titres sont dans l'image -->
  <video bind:this={v} {src} playsinline preload="auto"></video>
  {#if avantElle}
    <div class="avant">
      <Trame dessin={() => ({ vif: true })} cle="mode-emploi" nom="mode-emploi" />
      <div class="bloc" data-trou>
        <h1 class="titre-tele">Regardez la télé !</h1>
        <p class="nombre rose-tele" aria-live="off">{avantElle}</p>
        <p class="aide">Le mode d'emploi va commencer</p>
      </div>
    </div>
  {/if}
  {#if tarde}<p class="tarde">Le générique arrive…</p>{/if}
</div>

<style>
  .chanson { position: fixed; inset: 0; z-index: 55; background: #000; }
  video { width: 100%; height: 100%; object-fit: contain; }
  .avant { position: absolute; inset: 0; display: grid; place-items: center; background: var(--e-nuit, #0b0a09); }
  .bloc { position: relative; text-align: center; padding: 4vh 5vw; }
  h1 { font-size: 9vw; line-height: 1.05; }
  .nombre { font-size: 14vw; line-height: 1.1; font-weight: 700; font-variant-numeric: tabular-nums; }
  .aide { font-size: 3vw; }
  .tarde { position: absolute; inset: auto 0 9vh; text-align: center; font-size: clamp(1.5rem, 2.4vw, 3rem); opacity: 0.75; }
</style>
