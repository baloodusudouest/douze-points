<script>
  // 1.83 (maquette « Fusion » validée par le propriétaire le 02/01/2027) : la bande des notes. L'aiguille est fixe, la bande glisse ; chaque
  // chanson déjà notée est un drapeau planté sur sa note : à gauche de l'aiguille elle est battue, à droite elle bat. En dessous (`apercu`),
  // toute l'échelle de 0 à 20 : on y va d'un coup. Le vrai champ est le curseur invisible (`.curseur`) : clavier, lecteur d'écran, films.
  import { onDestroy, untrack } from 'svelte'
  import Drapeau from '$lib/Drapeau.svelte'
  import { note } from '$lib/pays.js'
  import { devant } from '$lib/rang.js'
  // `ici` : la chanson à sa place (lib/rang.js), `valeur` nulle tant qu'elle n'est pas notée. `permis()` : faux si le vote est parti
  let { ici, autres, cran = 0.25, apercu = true, permis = () => true, onregler, onvoir } = $props()

  const PAS = 20, LIGNES = 4, HAUT = 21, DEPART = 10          // PAS : pixels pour un quart de point
  const calme = matchMedia('(prefers-reduced-motion: reduce)').matches
  const borne = (q) => Math.max(0, Math.min(80, q)), arrondi = (q) => borne(Math.round(q / (cran * 4)) * cran * 4)
  let largeur = $state(358), appel = $state(false)
  let pos = $state(untrack(() => (ici.valeur ?? DEPART) * 4))          // en quarts de point, avec les fractions pendant un geste
  let image = 0, tenu = false, geste = null, minuterie
  onDestroy(() => { cancelAnimationFrame(image); clearTimeout(minuterie) })

  const toile = document.createElement('canvas').getContext('2d')
  function large(texte) { toile.font = '650 13px "Inter Variable", system-ui, sans-serif'; return toile.measureText(texte).width + 31 }

  // Les drapeaux : ceux qui se toucheraient montent d'un étage ; au-delà de quatre étages, « + 2 autres »
  let poses = $derived.by(() => {
    const moi = { ...ici, valeur: ici.valeur ?? DEPART }
    const l = autres.map((x) => ({ x, gauche: devant(moi, x) < 0, px: x.valeur * 4 * PAS, l: large(x.pays), etage: 0, cache: false, groupe: [] }))
    for (const cote of [true, false]) {
      const s = cote ? -1 : 1, mis = []
      for (const o of l.filter((y) => y.gauche === cote).sort((a, b) => s * (a.px - b.px) || s * devant(b.x, a.x))) {
        let etage = 0, sur = null
        for (const p of mis) if (s * o.px < s * p.px + p.l + 5 && p.etage + 1 > etage) { etage = p.etage + 1; sur = p }
        if (etage >= LIGNES) { o.cache = true; sur.groupe.push(o.x) } else { o.etage = etage; mis.push(o) }
      }
    }
    for (const o of l) if (o.groupe.length) { o.dit = `+ ${o.groupe.length} autre${o.groupe.length > 1 ? 's' : ''}`; o.l = large(o.dit) }
    return l
  })
  let points = $derived.by(() => {
    const vus = {}
    return autres.map((x) => { const k = (vus[x.valeur] = (vus[x.valeur] ?? 0) + 1); return { id: x.id, v: x.valeur, dy: k === 1 ? 0 : (k % 2 ? 1 : -1) * Math.min(12, Math.floor(k / 2) * 7) } })
  })
  let decalage = $derived(largeur / 2 - pos * PAS)
  const auBord = (o) => { const x = decalage + o.px; return o.gauche ? x - o.l < 4 : x + o.l > largeur - 4 }
  const surVue = (q) => `calc(18px + (100% - 36px) * ${q / 80})`

  function regler(q) {
    const v = arrondi(q) / 4
    if (v === ici.valeur) return
    try { navigator.vibrate?.(autres.some((x) => x.valeur === v) ? 18 : 4) } catch { /* pas de vibreur */ }
    onregler(v)
  }
  function glisser(q) {
    cancelAnimationFrame(image)
    const de = pos, t0 = performance.now(), duree = calme ? 1 : Math.min(420, 140 + Math.abs(q - de) * 9)
    const suite = (t) => { const k = Math.min(1, Math.max(0, (t - t0) / duree)); pos = k < 1 ? de + (q - de) * (1 - (1 - k) ** 3) : q; if (k < 1) image = requestAnimationFrame(suite) }
    image = requestAnimationFrame(suite)
  }
  function aller(q) { q = arrondi(q); regler(q); glisser(q) }
  // la note a changé ailleurs (les boutons, le curseur) : la bande suit
  $effect(() => { const q = (ici.valeur ?? DEPART) * 4; if (!tenu && Math.abs(untrack(() => pos) - q) > 0.01) glisser(q) })
  /** « Suivante » sans note : la bande se montre. */
  export function montrer() { appel = false; clearTimeout(minuterie); requestAnimationFrame(() => { appel = true; minuterie = setTimeout(() => (appel = false), 900) }) }

  function prendre(ev) {
    if (ev.button || !ev.isPrimary) return
    cancelAnimationFrame(image)
    geste = { x: ev.clientX, pos, drapeau: ev.target.closest('[data-station]')?.dataset.station, bouge: false, trace: [[ev.timeStamp, ev.clientX]] }
    ev.currentTarget.setPointerCapture(ev.pointerId)
  }
  function tirer(ev) {
    if (!geste) return
    const dx = ev.clientX - geste.x
    if (!geste.bouge) {
      if (Math.abs(dx) < 6) return
      if (!permis()) { geste = null; return }
      geste.bouge = tenu = true; geste.x += Math.sign(dx) * 6
    }
    geste.trace = [...geste.trace, [ev.timeStamp, ev.clientX]].slice(-7)
    pos = borne(geste.pos - (ev.clientX - geste.x) / PAS)
    regler(pos)
  }
  function lacher(ev, annule = false) {
    if (!geste) return
    const g = geste, boite = ev.currentTarget.getBoundingClientRect()
    geste = null; tenu = false
    if (g.bouge) {          // un geste vif emmène la bande un peu plus loin
      const [t, x] = g.trace[0], dt = ev.timeStamp - t, arrete = ev.timeStamp - g.trace.at(-1)[0] > 70, v = dt > 0 && !arrete ? (ev.clientX - x) / dt : 0
      aller(pos - (Math.abs(v) > 0.35 ? v * 110 / PAS : 0))
    } else if (annule) glisser((ici.valeur ?? DEPART) * 4)
    else if (g.drapeau) { const o = poses.find((y) => y.x.id === +g.drapeau); if (o) onvoir?.([o.x.id, ...o.groupe.map((y) => y.id)]) }
    else if (permis()) aller(pos + (ev.clientX - boite.left - boite.width / 2) / PAS)
  }
  // l'échelle entière
  let suivi = false
  const lieu = (ev) => { const b = ev.currentTarget.getBoundingClientRect(); return (ev.clientX - b.left - 18) / (b.width - 36) * 80 }
  function viser(ev) { if (ev.button || !permis()) return; suivi = true; ev.currentTarget.setPointerCapture(ev.pointerId); aller(lieu(ev)) }
  function suivre(ev) { if (!suivi) return; cancelAnimationFrame(image); pos = arrondi(lieu(ev)); regler(pos) }
  function saisir(ev) { const v = +ev.currentTarget.value; if (permis()) onregler(v); else ev.currentTarget.value = ici.valeur ?? DEPART }
</script>

<div class="bande" class:allumee={ici.valeur !== null} class:appel data-bande>
  <!-- au clavier et au lecteur d'écran : le curseur plus bas, et les boutons − et + -->
  <div class="fenetre" bind:clientWidth={largeur} aria-hidden="true" onpointerdown={prendre} onpointermove={tirer} onpointerup={lacher} onpointercancel={(ev) => lacher(ev, true)}>
    <div class="piste" style="transform: translateX({decalage}px)">
      <svg width={80 * PAS} height="38">
        {#each { length: 81 } as _, i (i)}
          <path d="M{i * PAS} 0v{i % 4 ? (i % 2 ? 7 : 11) : 17}" class:entier={i % 4 === 0} />
          {#if i % 4 === 0}<text x={i * PAS} y="33">{i / 4}</text>{/if}
        {/each}
      </svg>
      {#each poses as o (o.x.id)}
        {@const haut = o.cache ? 88 : 7 + o.etage * HAUT}
        <div class="mat" style="left: {o.px}px; top: {haut}px; height: {100 - haut}px"></div>
        {#if !o.cache}
          <div class="station" class:gauche={o.gauche} class:egale={ici.valeur !== null && o.x.valeur === ici.valeur} class:bord={auBord(o)} data-station={o.x.id} style="width: {o.l}px; transform: translate({o.gauche ? o.px - o.l : o.px}px, {o.etage * HAUT}px)">
            <Drapeau pays={o.x.pays} code={o.x.code} seul /><span>{o.dit ?? o.x.pays}</span></div>
        {/if}
      {/each}
    </div>
  </div>
  {#if apercu}
    <!-- svelte-ignore a11y_no_static_element_interactions -->
    <div class="apercu" onpointerdown={viser} onpointermove={suivre} onpointerup={() => (suivi = false)} onpointercancel={() => (suivi = false)}>
      <div class="rail"></div><i class="milieu"></i>
      <div class="vue" style="left: {surVue(pos)}; width: calc((100% - 36px) * {largeur / PAS / 80})"></div>
      {#each points as p (p.id)}<div class="point" style="left: {surVue(p.v * 4)}; top: {15 + p.dy}px"></div>{/each}
      <div class="ici" style="left: {surVue(pos)}"></div>
      <span style="left: 6px">0</span><span style="left: 50%; translate: -50%">10</span><span style="right: 5px">20</span>
      <input type="range" class="curseur" min="0" max="20" step={cran} value={ici.valeur ?? DEPART} oninput={saisir} aria-label="Note sur 20" aria-valuetext={ici.valeur === null ? 'pas encore notée' : `${note(ici.valeur)} sur 20`} />
    </div>
  {/if}
  <div class="aiguille"></div>
</div>

<style>
  .bande { position: relative; flex: none; overflow: hidden; border-radius: 0.9rem; background: #26201a; box-shadow: inset 0 0 0 1px #37312b; user-select: none; -webkit-user-select: none; }
  .bande::before { content: ''; position: absolute; inset: 0; opacity: 0; transition: opacity 0.5s; background: radial-gradient(75% 110% at 50% 62%, #f2b65c3d, #f2b65c12 55%, transparent 80%); }
  .bande.allumee::before { opacity: 1; }
  .bande:has(:focus-visible) { box-shadow: inset 0 0 0 2px var(--foreground); }
  .bande.appel { animation: appel 0.22s 2; box-shadow: inset 0 0 0 2px var(--primary); }
  @keyframes appel { 30% { transform: translateX(-9px); } 70% { transform: translateX(9px); } }
  .fenetre { position: relative; height: 132px; overflow: hidden; touch-action: none; cursor: grab;
    -webkit-mask: linear-gradient(90deg, transparent, #000 26px calc(100% - 26px), transparent); mask: linear-gradient(90deg, transparent, #000 26px calc(100% - 26px), transparent); }
  .fenetre:active { cursor: grabbing; }
  .piste { position: absolute; left: 0; top: 0; height: 100%; will-change: transform; }
  .piste svg { position: absolute; top: 94px; overflow: visible; }
  .piste path { stroke: var(--muted-foreground); stroke-width: 1.5; } .piste path.entier { stroke: var(--foreground); stroke-width: 2; }
  .piste text { fill: var(--muted-foreground); font-size: 13px; font-weight: 600; text-anchor: middle; } .allumee .piste text { fill: #e9d2ab; }
  .station { position: absolute; left: 0; top: 7px; display: flex; height: 20px; align-items: center; gap: 5px; padding: 0 3px; font-size: 13px; font-weight: 650; white-space: nowrap; color: var(--ambre); transition: transform 0.2s cubic-bezier(0.3, 0.9, 0.4, 1); cursor: pointer; }
  .station.gauche { flex-direction: row-reverse; } .station.egale { color: #fff; }
  .station span { transition: opacity 0.15s; } .station.bord span { opacity: 0; }
  .station :global(img) { width: 19px; height: 13px; flex: none; }
  .mat { position: absolute; width: 2px; margin-left: -1px; background: var(--ambre); transition: top 0.2s, height 0.2s; }
  .aiguille { position: absolute; left: 50%; top: 0; width: 3px; height: 112px; margin-left: -1.5px; border-radius: 2px; background: var(--muted-foreground); pointer-events: none; transition: background 0.3s; }
  .allumee .aiguille { background: var(--primary); box-shadow: 0 0 14px color-mix(in srgb, var(--primary) 70%, transparent); }
  .apercu { position: relative; height: 44px; border-top: 1px solid #37312b; touch-action: none; cursor: pointer; }
  .apercu > * { pointer-events: none; }
  .apercu span { position: absolute; bottom: 1px; font-size: 12px; line-height: 14px; color: var(--muted-foreground); }
  .rail { position: absolute; inset-inline: 18px; top: 14px; height: 2px; background: #5a5046; }
  .milieu { position: absolute; left: 50%; top: 10px; width: 1px; height: 11px; background: #8a7c6b; }
  .vue { position: absolute; top: 3px; height: 24px; translate: -50%; border: 1px solid #8a7c6b; border-radius: 6px; background: #ffffff0a; }
  .point { position: absolute; width: 6px; height: 6px; margin: -3px; border-radius: 50%; background: var(--ambre); }
  .ici { position: absolute; top: 3px; width: 3px; height: 24px; margin-left: -1.5px; border-radius: 2px; background: var(--muted-foreground); } .allumee .ici { background: var(--primary); }
  /* son bouton fait 2,25 rem, soit les 18 px de chaque côté de l'échelle : lib/filmInvite.js y pose le doigt */
  .curseur { position: absolute; left: 0; top: 0; width: 100%; height: 30px; margin: 0; opacity: 0; touch-action: none; }
  @media (prefers-reduced-motion: reduce) { .bande.appel { animation: none; } .station, .mat { transition: none; } }
</style>
