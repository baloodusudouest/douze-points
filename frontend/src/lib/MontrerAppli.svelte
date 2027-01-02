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
  function rendre(tv) {
    generique.arreter()
    if (tv) { window.__DOUZE_POINTS_CONTEXTE = null; return }          // le contexte est celui de l'écran télé : il reste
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
  import { entier as toutEntier, extraits, programme } from './visite.js'
  import * as sons from './sons.js'
  import { ETAPES } from './demoInvite.js'
  import { Button } from './components/ui/button/index.js'
  // `court` : « Essayer cette émission » (Réglages › Habillage des émissions) : les extraits, puis c'est fini ; `tv` : sur l'écran télé, sans bouton
  let { habillage = null, emission = 'finale', court = false, entier = false, tv = false, depart = '', onferme } = $props()          // `habillage` : { id, donnees }, celui de la soirée ; vide : Cœurs
  // 1.77 : `entier` : « Essayer sur cet appareil » : chaque musique jusqu'au bout, puis le film des écrans des invités (lib/filmInvite.js)
  const L = 1280, H = 720, TEL = { l: 390, h: 700 }
  // le côté invité : la vraie page du téléphone, qu'on touche pour de vrai (pages/DemoInvite.svelte) ; la télé se tait pendant ce temps
  let tel = $state(false), j = $state(0), essai = $state(0)
  let liste = $state.raw([]), k = $state(0), erreur = $state(''), tenu = $state(false), boutons = $state(true), sonBloque = $state(false)
  let contexteLa = $state(false)          // le cadre n'arrive qu'après : il prend le contexte en s'ouvrant
  let cadreTel = $state(null)
  let cadre = $state(null), boite = $state(null), large = $state(0), haut = $state(0)
  let fois = 0, pret = false, garde, cache, extrait, lance = false, verrou = null
  // 1.84.2 : le téléphone montre le même « 12 » que la télé
  const soiree = $derived(`&emission=${emission}${habillage?.id ? `&habillage=${encodeURIComponent(habillage.id)}` : ''}`)
  const echelle = $derived(Math.min(large / L, haut / H) || 0)
  const ici = $derived(liste[k])
  const echelleTel = $derived(Math.min((haut * 0.94) / TEL.h, (large * 0.46) / TEL.l) || 0)
  const envoyer = (m) => cadre?.contentWindow?.postMessage({ visite: m }, location.origin)
  function donner() {
    if (!pret || !liste.length) return
    // 1.82.1 : le lecteur s'ouvre sur une vidéo ou un film : le cadre se prépare sans rien montrer (l'accueil y lançait sa musique d'attente)
    envoyer({ ecran: ici.n ?? 0, rien: enAttente >= 0, fois, emission, entier, habillage: habillage?.donnees ? { id: habillage.id, donnees: $state.snapshot(habillage.donnees) } : null })
  }
  /** 1.82 : `depart` : le moment où le lecteur s'ouvre (Habillage › Le déroulé) : ses écrans, une vidéo ou le film d'un téléphone. */
  function partir() {
    const d = depart ? liste.findIndex((x) => x.cle === depart) : 0
    k = Math.max(0, d)
    if (ici.video || ici.film) enAttente = k
    donner()
  }
  let enAttente = -1          // une vidéo demandée au départ : elle part dès que le cadre est prêt
  function recevoir(e) {
    const m = e.data?.visite
    if (e.origin !== location.origin) return
    if (e.data?.filmFini && ici?.film && e.source === cadreTel?.contentWindow) { aller(tenu ? k : k + 1); return }
    if (e.source !== cadre?.contentWindow || !m) return
    if (m.pret) { pret = true; donner() }
    if (m.prepare) { enAttente = -1; aller(k); return }
    if (court && Number.isInteger(m.ecran) && !lance) { lance = true; envoyer({ tenir: true }); aller(k) }          // la visite est prête : le premier extrait part ; c'est lui qui mène, l'écran ne passe pas seul au suivant
    if (!Number.isInteger(m.ecran) || m.fois !== fois || !ici || ici.video || ici.film || tel || court || m.ecran === ici.n) return
    if (liste[k + 1]?.video || liste[k + 1]?.film) aller(k + 1); else k = Math.max(k, liste.findIndex((x) => x.n === m.ecran))          // il est passé tout seul au suivant
  }
  function cote(versTel) {
    if (tel === versTel) return
    tel = versTel
    if (tel) { clearTimeout(garde); generique.arreter(); envoyer({ repos: true }); essai++ } else aller(k)
  }
  const etape = (x) => { j = Math.max(0, Math.min(ETAPES.length - 1, x)); essai++ }
  function aller(x) {
    if (court && x >= liste.length) { onferme(); return }
    clearTimeout(extrait)
    k = Math.max(0, Math.min(liste.length - 1, x))
    clearTimeout(garde); generique.arreter(); sonBloque = false
    montrerBoutons()
    if (court) { const moi = k; extrait = setTimeout(() => { if (k === moi) aller(k + 1) }, liste[k].s * 1000) }
    if (liste[k].film) { essai++; envoyer({ repos: true }) } else if (liste[k].video) { envoyer({ repos: true }); jouer(liste[k].video) } else envoyer({ aller: liste[k].n, fois: ++fois })
  }
  async function jouer({ nom, version }) {
    const v = generique.prendre(`/api/videos/${nom}?v=${version}`), moi = k, suite = () => { if (k === moi && !tel) aller(tenu ? k : k + 1) }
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
    if (tel && e.key !== 'Escape') { if (e.key === 'ArrowRight') etape(j + 1); else if (e.key === 'ArrowLeft') etape(j - 1); return }
    if (e.key === 'ArrowRight') aller(k + 1); else if (e.key === 'ArrowLeft') aller(k - 1); else if (e.key === 'Escape') onferme()
  }
  onMount(async () => {
    if (tv) window.__DOUZE_POINTS_CONTEXTE = sons.contexte()
    contexteLa = true
    montrerBoutons()
    navigator.wakeLock?.request('screen').then((v) => (verrou = v)).catch(() => {})
    try { const son = (await api.get(`/api/visite?emission=${emission}${entier ? '&entier=true' : ''}${habillage?.id ? `&habillage=${encodeURIComponent(habillage.id)}` : ''}`)).son, { videos } = son; liste = entier ? toutEntier(son) : court ? extraits(videos) : programme(videos); partir() } catch (x) { erreur = x.message }
  })
  onDestroy(() => { clearTimeout(garde); clearTimeout(cache); clearTimeout(extrait); verrou?.release().catch(() => {}); rendre(tv) })
</script>

<svelte:window onmessage={recevoir} onkeydown={clavier} />

<div class="montrer" class:boutons class:tel class:tv role="dialog" aria-modal="true" aria-label="Montrer l'application" data-montrer={ici?.cle ?? 'chargement'}>
  {#if !tv}<header>
    {#if court || entier}<p class="min-w-0 flex-1 truncate font-medium">{ici?.nom ?? 'Chargement…'}</p>{:else}<div class="cotes" role="group" aria-label="Ce qu'on montre">
      <Button variant={tel ? 'ghost' : 'secondary'} aria-pressed={!tel} onclick={() => cote(false)} data-montrer-cote="tele">La télé</Button>
      <Button variant={tel ? 'secondary' : 'ghost'} aria-pressed={tel} onclick={() => cote(true)} data-montrer-cote="invite">Un invité</Button>
    </div>{/if}
    <Button variant="outline" onclick={onferme}>Fermer</Button>
  </header>{/if}
  <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions : le toucher ne fait que montrer les boutons, tous au clavier -->
  <div class="scene" bind:clientWidth={large} bind:clientHeight={haut} onclick={toucher}>
    {#if contexteLa}<iframe bind:this={cadre} src="/#/tele?visite=1&son=1" title="Les écrans de la télé, avec une soirée inventée" tabindex="-1" allow="autoplay"
            style="width: {L}px; height: {H}px; transform: translate(-50%, -50%) scale({echelle})"></iframe>{/if}
    <div class="video" class:joue={!!ici?.video} bind:this={boite}></div>
    {#if ici?.film}
      <div class="film" data-film={ici.film.cle}>
        <p class="dit">{ici.film.dit}</p>
        <div class="appareil" style="width: {TEL.l * echelleTel}px; height: {TEL.h * echelleTel}px">
          {#key essai}<iframe bind:this={cadreTel} src="/#/tele?invite={ici.film.etape}&film={ici.film.cle}{soiree}" title={ici.nom} tabindex="-1" style="width: {TEL.l}px; height: {TEL.h}px; top: 0; left: 0; transform-origin: 0 0; transform: scale({echelleTel})"></iframe>{/key}
        </div>
      </div>
    {/if}
    {#if erreur}<p class="erreur" role="alert">{erreur}</p>{/if}
    {#if sonBloque && ici?.video}<div class="erreur"><Button onclick={(e) => { e.stopPropagation(); activerSon() }}>Toucher pour le son</Button></div>{/if}
  </div>
  {#if tel}
    {#key essai}<iframe class="telephone" src="/#/tele?invite={ETAPES[j].cle}{soiree}" title="Le téléphone d'un invité, avec une soirée inventée" data-demo-invite={ETAPES[j].cle}></iframe>{/key}
    <footer>
      <div class="trois">
        <Button variant="outline" disabled={j === 0} onclick={() => etape(j - 1)} data-invite-avant>Précédent</Button>
        <label class="min-w-0"><span class="sr-only">Étape montrée</span>
          <select class="saisie w-full" value={j} onchange={(e) => etape(+e.currentTarget.value)} data-invite-etape>
            {#each ETAPES as x, i (x.cle)}<option value={i}>{x.nom}</option>{/each}
          </select></label>
        {#if j < ETAPES.length - 1}<Button onclick={() => etape(j + 1)} data-invite-apres>Suivant</Button>{:else}<Button onclick={() => etape(0)}>Recommencer</Button>{/if}
      </div>
    </footer>
  {:else if !tv}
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
    {#if !court}<Button variant="outline" aria-pressed={tenu} onclick={tenir} data-montrer-rester>{tenu ? 'Reprendre l\'enchaînement' : 'Rester sur cet écran'}</Button>{/if}
    <p class="aide">Les écrans s'enchaînent seuls. Couche le téléphone pour les voir en grand. Invités et votes inventés.</p>
  </footer>
  {/if}
</div>

<style>
  .montrer { position: fixed; inset: 0; z-index: 70; display: flex; flex-direction: column; gap: 0.75rem; background: #0b0a09;
    padding: calc(0.75rem + env(safe-area-inset-top)) max(1rem, env(safe-area-inset-right)) calc(1rem + env(safe-area-inset-bottom)) max(1rem, env(safe-area-inset-left)); }
  header { display: flex; align-items: center; justify-content: space-between; gap: 0.75rem; }
  .cotes { display: flex; gap: 0.25rem; border: 1px solid var(--border); border-radius: 0.75rem; padding: 0.2rem; }
  /* le téléphone d'un invité : le cadre prend la place ; la télé reste montée, cachée et muette */
  .tel .scene { position: absolute; visibility: hidden; }
  .telephone { position: static; flex: 1; align-self: center; width: 100%; max-width: 27rem; min-height: 0; max-height: 54rem; pointer-events: auto; border: 1px solid var(--border); border-radius: 1rem; background: var(--background); }
  .tel { gap: 0.6rem; }
  .montrer.tv { z-index: 58; padding: 0; background: #000; }
  .montrer.tv .scene { position: absolute; inset: 0; width: 100%; max-width: none; height: 100%; aspect-ratio: auto; border-radius: 0; cursor: none; }
  .trois { display: grid; grid-template-columns: auto minmax(0, 1fr) auto; gap: 0.5rem; }
  .scene { container-type: inline-size; position: relative; overflow: hidden; width: 100%; max-width: calc((100dvh - 17rem) * 16 / 9); margin: auto; aspect-ratio: 16 / 9; flex: none; border-radius: 0.75rem; background: #000; }
  .scene iframe { position: absolute; top: 50%; left: 50%; border: 0; pointer-events: none; }
  .video { position: absolute; inset: 0; display: none; background: #000; }
  .video.joue { display: block; }
  .video :global(video) { width: 100%; height: 100%; object-fit: contain; }
  .film { position: absolute; inset: 0; display: grid; grid-template-columns: 1fr auto; align-items: center; gap: 4%; padding: 0 8%; background: radial-gradient(ellipse at 30% 40%, #3a0f2b, #0b0a09 75%); }
  .film .dit { font-family: Gloock, Georgia, serif; font-size: clamp(0.95rem, 3.4cqw, 2.6rem); line-height: 1.2; text-wrap: balance; }
  .film .appareil { position: relative; overflow: hidden; border-radius: 1.2rem; box-shadow: 0 0 0 3px #3b322e, 0 18px 50px rgb(0 0 0 / 0.6); }
  .erreur { position: absolute; inset: 0; display: grid; place-items: center; padding: 1rem; text-align: center; }
  footer { display: grid; width: 100%; max-width: 32rem; gap: 0.6rem; margin: 0 auto; }
  .deux { display: grid; grid-template-columns: 1fr 1fr; gap: 0.6rem; }
  .aide { font-size: 0.85rem; color: var(--muted-foreground); }
  /* téléphone couché : l'écran seul, les boutons par-dessus quand on touche */
  @media (orientation: landscape) and (max-height: 31rem) {
    .montrer:not(.tel) { padding: 0; }
    .montrer:not(.tel) .scene { position: absolute; inset: 0; width: 100%; max-width: none; height: 100%; aspect-ratio: auto; border-radius: 0; }
    .montrer:not(.tel) header, .montrer:not(.tel) footer { position: absolute; z-index: 1; right: 0; left: 0; max-width: none; background: rgb(11 10 9 / 0.82); opacity: 0; pointer-events: none; transition: opacity 0.2s; }
    .montrer:not(.tel) header { top: 0; padding: 0.5rem max(1rem, env(safe-area-inset-right)) 0.5rem max(1rem, env(safe-area-inset-left)); }
    .montrer:not(.tel) footer { bottom: 0; grid-template-columns: 1.2fr 1fr auto; align-items: center; padding: 0.5rem max(1rem, env(safe-area-inset-right)) calc(0.5rem + env(safe-area-inset-bottom)) max(1rem, env(safe-area-inset-left)); }
    .montrer.boutons header, .montrer.boutons footer, .montrer header:has(:focus-visible), .montrer footer:has(:focus-visible) { opacity: 1; pointer-events: auto; }
    .aide { display: none; }
  }
</style>
