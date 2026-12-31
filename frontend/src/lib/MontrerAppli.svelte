<script module>
  // 1.75 : l'iPhone n'autorise le son que dans un geste : le contexte audio (prêté au cadre, lib/sons.js `emprunter`) et la vidéo s'amorcent
  // au toucher de « Montrer l'application »
  import * as generique from './generique.js'
  export function amorcer() {
    try { if (navigator.audioSession) navigator.audioSession.type = 'playback' } catch { /* iPhone ancien : le bouton silencieux coupe le son */ }
    const Classe = window.AudioContext || window.webkitAudioContext
    try { window.__DOUZE_POINTS_CONTEXTE = Classe ? new Classe() : null; window.__DOUZE_POINTS_CONTEXTE?.resume().catch(() => {}) } catch { window.__DOUZE_POINTS_CONTEXTE = null }
    generique.amorcer()
  }
  function rendre() {
    generique.arreter()
    window.__DOUZE_POINTS_CONTEXTE?.close().catch(() => {})
    window.__DOUZE_POINTS_CONTEXTE = null
    try { if (navigator.audioSession) navigator.audioSession.type = 'auto' } catch { /* rien */ }
  }
</script>
<script>
  // 1.75 (demande du propriétaire du 31/12/2026) : montrer l'appli à quelqu'un, sur le téléphone : tous les écrans de la télé et leurs sons,
  // qui s'enchaînent seuls, et qu'on change comme avec la télécommande. Les vrais écrans, avec la soirée inventée de « Voir animé »
  // (lib/visite.js, pages/Visite.svelte) : aucun vrai invité, rien d'écrit, la télé ne bouge pas. Les vidéos déposées (mode d'emploi en chanson,
  // générique) se jouent ici, par-dessus le cadre. Téléphone couché : l'écran seul ; un toucher montre les boutons.
  import { onMount, onDestroy } from 'svelte'
  import { api } from './api.js'
  import { programme } from './visite.js'
  import { Button } from './components/ui/button/index.js'
  let { habillage = null, emission = 'finale', onferme } = $props()          // `habillage` : { id, donnees }, celui de la soirée ; vide : Cœurs
  const L = 1280, H = 720
  let liste = $state.raw([]), k = $state(0), erreur = $state(''), tenu = $state(false), boutons = $state(true), sonBloque = $state(false)
  let cadre = $state(null), boite = $state(null), large = $state(0), haut = $state(0)
  let fois = 0, pret = false, garde, cache, verrou = null
  const echelle = $derived(Math.min(large / L, haut / H) || 0)
  const ici = $derived(liste[k])
  const envoyer = (m) => cadre?.contentWindow?.postMessage({ visite: m }, location.origin)
  function donner() {
    if (!pret || !liste.length) return
    envoyer({ ecran: ici.n ?? 0, fois, emission, habillage: habillage?.donnees ? { id: habillage.id, donnees: $state.snapshot(habillage.donnees) } : null })
  }
  function recevoir(e) {
    const m = e.data?.visite
    if (e.origin !== location.origin || e.source !== cadre?.contentWindow || !m) return
    if (m.pret) { pret = true; donner() }
    if (!Number.isInteger(m.ecran) || m.fois !== fois || !ici || ici.video || m.ecran === ici.n) return
    if (liste[k + 1]?.video) aller(k + 1); else k = Math.max(k, liste.findIndex((x) => x.n === m.ecran))          // il est passé tout seul au suivant
  }
  function aller(x) {
    k = Math.max(0, Math.min(liste.length - 1, x))
    clearTimeout(garde); generique.arreter(); sonBloque = false
    montrerBoutons()
    if (liste[k].video) { envoyer({ repos: true }); jouer(liste[k].video) } else envoyer({ aller: liste[k].n, fois: ++fois })
  }
  async function jouer({ nom, version }) {
    const v = generique.prendre(`/api/videos/${nom}?v=${version}`), moi = k, suite = () => { if (k === moi) aller(tenu ? k : k + 1) }
    v.onended = suite; v.onerror = suite; v.ontimeupdate = null; v.onloadedmetadata = () => clearTimeout(garde)
    garde = setTimeout(() => { if (v.readyState < 1) suite() }, 15000)          // rien ne vient : on continue
    boite?.appendChild(v)
    sonBloque = !(await generique.lire(v))
  }
  async function activerSon() { const v = generique.courant(); try { v.muted = false; await v.play(); sonBloque = false } catch { /* toujours refusé */ } }
  const tenir = () => { tenu = !tenu; envoyer({ tenir: tenu }) }
  function montrerBoutons() { boutons = true; clearTimeout(cache); cache = setTimeout(() => (boutons = false), 4000) }
  const toucher = () => { if (boutons) { clearTimeout(cache); boutons = false } else montrerBoutons() }
  function clavier(e) {
    if (e.target.matches?.('select, input')) return
    if (e.key === 'ArrowRight') aller(k + 1); else if (e.key === 'ArrowLeft') aller(k - 1); else if (e.key === 'Escape') onferme()
  }
  onMount(async () => {
    montrerBoutons()
    navigator.wakeLock?.request('screen').then((v) => (verrou = v)).catch(() => {})
    try { liste = programme((await api.get(`/api/visite?emission=${emission}`)).son.videos); donner() } catch (x) { erreur = x.message }
  })
  onDestroy(() => { clearTimeout(garde); clearTimeout(cache); verrou?.release().catch(() => {}); rendre() })
</script>

<svelte:window onmessage={recevoir} onkeydown={clavier} />

<div class="montrer" class:boutons role="dialog" aria-modal="true" aria-label="Montrer l'application" data-montrer={ici?.cle ?? 'chargement'}>
  <header>
    <p class="min-w-0 flex-1 truncate font-medium" data-montrer-nom>{ici?.nom ?? 'Chargement…'}</p>
    <Button variant="outline" onclick={onferme}>Fermer</Button>
  </header>
  <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions : le toucher ne fait que montrer les boutons, tous au clavier -->
  <div class="scene" bind:clientWidth={large} bind:clientHeight={haut} onclick={toucher}>
    <iframe bind:this={cadre} src="/#/tele?visite=1&son=1" title="Les écrans de la télé, avec une soirée inventée" tabindex="-1" allow="autoplay"
            style="width: {L}px; height: {H}px; transform: translate(-50%, -50%) scale({echelle})"></iframe>
    <div class="video" class:joue={!!ici?.video} bind:this={boite}></div>
    {#if erreur}<p class="erreur" role="alert">{erreur}</p>{/if}
    {#if sonBloque && ici?.video}<div class="erreur"><Button onclick={(e) => { e.stopPropagation(); activerSon() }}>Toucher pour le son</Button></div>{/if}
  </div>
  <footer>
    <div class="deux">
      <Button size="lg" variant="outline" disabled={k === 0 || !ici} onclick={() => aller(k - 1)} data-montrer-avant>Précédent</Button>
      {#if k < liste.length - 1}<Button size="lg" onclick={() => aller(k + 1)} data-montrer-apres>Suivant</Button>
      {:else}<Button size="lg" disabled={!ici} onclick={() => aller(0)} data-montrer-debut>Recommencer</Button>{/if}
    </div>
    <label class="min-w-0"><span class="sr-only">Écran montré</span>
      <select class="saisie w-full" value={k} onchange={(e) => aller(+e.currentTarget.value)} data-montrer-ecran>
        {#each liste as x, i (x.cle)}<option value={i}>{i + 1}/{liste.length} · {x.nom}</option>{/each}
      </select></label>
    <Button variant="outline" aria-pressed={tenu} onclick={tenir} data-montrer-rester>{tenu ? 'Reprendre l\'enchaînement' : 'Rester sur cet écran'}</Button>
    <p class="aide">Les écrans s'enchaînent seuls. Couche le téléphone pour les voir en grand. Invités et votes inventés.</p>
  </footer>
</div>

<style>
  .montrer { position: fixed; inset: 0; z-index: 70; display: flex; flex-direction: column; gap: 0.75rem; background: #0b0a09;
    padding: calc(0.75rem + env(safe-area-inset-top)) max(1rem, env(safe-area-inset-right)) calc(1rem + env(safe-area-inset-bottom)) max(1rem, env(safe-area-inset-left)); }
  header { display: flex; align-items: center; gap: 0.75rem; }
  .scene { position: relative; overflow: hidden; width: 100%; max-width: calc((100dvh - 17rem) * 16 / 9); margin: auto; aspect-ratio: 16 / 9; flex: none; border-radius: 0.75rem; background: #000; }
  iframe { position: absolute; top: 50%; left: 50%; border: 0; pointer-events: none; }
  .video { position: absolute; inset: 0; display: none; background: #000; }
  .video.joue { display: block; }
  .video :global(video) { width: 100%; height: 100%; object-fit: contain; }
  .erreur { position: absolute; inset: 0; display: grid; place-items: center; padding: 1rem; text-align: center; }
  footer { display: grid; width: 100%; max-width: 32rem; gap: 0.6rem; margin: 0 auto; }
  .deux { display: grid; grid-template-columns: 1fr 1fr; gap: 0.6rem; }
  .aide { font-size: 0.85rem; color: var(--muted-foreground); }
  /* téléphone couché : l'écran seul, les boutons par-dessus quand on touche */
  @media (orientation: landscape) and (max-height: 31rem) {
    .montrer { padding: 0; }
    .scene { position: absolute; inset: 0; width: 100%; max-width: none; height: 100%; aspect-ratio: auto; border-radius: 0; }
    header, footer { position: absolute; z-index: 1; right: 0; left: 0; max-width: none; background: rgb(11 10 9 / 0.82); opacity: 0; pointer-events: none; transition: opacity 0.2s; }
    header { top: 0; padding: 0.5rem max(1rem, env(safe-area-inset-right)) 0.5rem max(1rem, env(safe-area-inset-left)); }
    footer { bottom: 0; grid-template-columns: 1.2fr 1fr auto; align-items: center; padding: 0.5rem max(1rem, env(safe-area-inset-right)) calc(0.5rem + env(safe-area-inset-bottom)) max(1rem, env(safe-area-inset-left)); }
    .boutons header, .boutons footer, header:has(:focus-visible), footer:has(:focus-visible) { opacity: 1; pointer-events: auto; }
    .aide { display: none; }
  }
</style>
