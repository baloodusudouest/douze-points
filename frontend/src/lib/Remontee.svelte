<script>
  // 1.51 (choix du propriétaire du 26/12/2026) : la remontée du dernier pays, propre à une édition, à la place du drapeau qui grandit.
  // Mêmes temps et mêmes repères que DernierVote.svelte, qui calcule tout : ici, on dessine seulement.
  //   courbe (2026)  : les drapeaux attendent sur une grande courbe de lumière ; le dernier pays la remonte ;
  //   colonne (2024) : une colonne par pays, du premier au dernier ; celle du dernier pays, plus large, grandit vers la ligne du premier.
  // `points` : le total affiché, avec ses décimales. Les places glissent : un pays dépassé recule d'un cran, sans saut.
  import { cubicOut } from 'svelte/easing'
  import { prefersReducedMotion, Tween } from 'svelte/motion'
  import { urlDrapeau } from './drapeaux.js'
  import { codePays } from './pays.js'
  import Rinceau from './Rinceau.svelte'
  let { genre, rangs, parId, totaux, dernier, tete, entree, pasEntree = 0, anime = true, points = 0, manque = 0 } = $props()

  const W = 1920, H = 1080, LARGE = 620, LIGNE = 236
  const drapeau = (id) => urlDrapeau(codePays(parId[id].pays, parId[id].code_pays))
  const doux = (x) => { x = Math.min(1, Math.max(0, x)); return x * x * (3 - 2 * x) }
  const ouvre = new Tween(0, { easing: cubicOut })                     // la place du dernier pays s'ouvre quand il est appelé
  $effect(() => { ouvre.set(entree ? 0 : 1, { duration: anime && !prefersReducedMotion.current ? 450 : 0 }) })
  const n = $derived(rangs.length)
  /** De 0 (devant le dernier pays) à 1 (dépassé). */
  const passe = $derived(rangs.map((id) => doux((points - totaux[id] + 1.5) / 1.5)))
  const devant = $derived(passe.reduce((s, x) => s + 1 - x, 0))
  const affiche = $derived(Math.round(points))
  const prochain = $derived(entree ? null : rangs.filter((id) => totaux[id] > affiche).at(-1) ?? null)
  const nom = (id) => parId[id].pays
  const tient = (mot, max, corps) => Math.min(corps, max / (Math.max(4, mot.length) * 0.56))       // un nom long rétrécit, jamais coupé
  const retard = (k) => (n - 1 - k) * pasEntree                          // du dernier au premier

  // ---- la courbe (2026)
  const C = (t) => { const a = Math.PI * (0.35 + 1.72 * t), rx = 470 - 90 * t, ry = 190 - 40 * t; return [600 + Math.cos(a) * rx, 836 - 620 * t + Math.sin(a) * ry] }
  const pts = Array.from({ length: 401 }, (_, q) => C(q / 400)), cumul = [0]
  pts.forEach((p, q) => { if (q) cumul.push(cumul[q - 1] + Math.hypot(p[0] - pts[q - 1][0], p[1] - pts[q - 1][1])) })
  const trace = 'M' + pts.filter((_, q) => q % 5 === 0).map((p) => p.map((x) => x.toFixed(1)).join(' ')).join('L')
  /** Le point à une part `t` de la longueur (0 : en bas, 1 : au sommet). */
  function sur(t) {
    const but = Math.min(1, Math.max(0, t)) * cumul[400]
    let a = 0, b = 400
    while (b - a > 1) { const m = (a + b) >> 1; if (cumul[m] <= but) a = m; else b = m }
    const k = (but - cumul[a]) / (cumul[b] - cumul[a] || 1)
    return [pts[a][0] + (pts[b][0] - pts[a][0]) * k, pts[a][1] + (pts[b][1] - pts[a][1]) * k]
  }
  const rayon = $derived(Math.min(38, (cumul[400] / Math.max(1, n)) * 0.4))
  const place = (p) => sur(1 - p / Math.max(1, n - 1 + ouvre.current))

  // ---- les colonnes (2024)
  const haut = $derived(Math.max(10, tete === null ? 0 : totaux[tete], points))
  const h = (v) => ((H - LIGNE) * v) / haut
  const large = $derived(LARGE * ouvre.current)
  const l = $derived((W - large) / Math.max(1, n))
  const chiffres = $derived(Math.min(50, l * 0.58)), petit = $derived(Math.min(64, l * 0.78))
  const PALETTES = ['froid', 'froid', 'froid', 'rose']
</script>

{#snippet rond(id, x, y, r, dernierPays)}
  <g transform="translate({x} {y})">
    {#if dernierPays}<circle r={r * 2.1} fill="url(#lueur-or)" />{/if}
    <g clip-path="url(#rond)" transform="scale({r / 100})"><image href={drapeau(id)} x="-134" y="-100" width="268" height="201" preserveAspectRatio="xMidYMid slice" /></g>
    <circle {r} fill="none" stroke={dernierPays ? 'var(--e-or)' : id === prochain ? '#ffffff' : 'var(--e-texte)'} stroke-width={dernierPays || id === prochain ? 6 : 3.5} />
  </g>
{/snippet}

{#if genre === 'courbe'}
<div class="cadre" role="group" aria-label="Le dernier vote du public" data-remontee="courbe">
  <svg viewBox="0 0 {W} {H}" aria-hidden="true">
    <defs><clipPath id="rond"><circle r="100" /></clipPath>
      <radialGradient id="lueur-or"><stop offset="0" stop-color="#ffc45a" stop-opacity=".85" /><stop offset="1" stop-color="#ffc45a" stop-opacity="0" /></radialGradient></defs>
    <g class="lumiere" class:trace={anime && entree} fill="none" stroke-linecap="round" style="--duree: {Math.max(400, n * pasEntree)}ms">
      <path d={trace} pathLength="1" stroke="#9fd4ff" stroke-opacity=".1" stroke-width="46" /><path d={trace} pathLength="1" stroke="#9fd4ff" stroke-opacity=".22" stroke-width="22" /><path d={trace} pathLength="1" stroke="#fff" stroke-width="8" />
    </g>
    {#each rangs as id, k (id)}{@const [x, y] = place(k + passe[k] * ouvre.current)}
      <g class:entre={anime} style="animation-delay: {retard(k)}ms; transform-origin: {x}px {y}px">{@render rond(id, x, y, rayon, false)}</g>
    {/each}
    {#if !entree}{@const [x, y] = place(devant)}<g opacity={ouvre.current}>{@render rond(dernier, x, y, Math.min(62, rayon * 1.65), true)}</g>{/if}
  </svg>
  <div class="place" data-trou="droit"></div>
  <div class="couronne" data-trou><span class="feuillage"><Rinceau n={22} r={49} graine={3} pousse={anime && entree} /></span>
    {#if entree}<p class="titre-tele" style="font-size: 9.6vh">Les pays<br />en lice</p>
    {:else}
      <img class="drap" src={drapeau(dernier)} alt="" />
      <p class="titre-tele nom" style="font-size: {tient(nom(dernier), 480, 128) / 10.8}vh">{nom(dernier)}</p>
      <p class="titre-tele nombre points">{affiche}</p>
    {/if}
  </div>
  <div class="dessous" data-trou>
    {#if entree}<p class="suite">Il reste un pays à appeler.</p>
    {:else}
      <p class="suite titre-tele">{#if manque > 0}encore <span class="or-tele manque">{manque}</span> {manque > 1 ? 'points' : 'point'} pour gagner{:else}<span class="or-tele">en tête !</span>{/if}</p>
      <p class="reperes"><span>{#if prochain !== null && prochain !== tete}à dépasser : {nom(prochain)}, {totaux[prochain]}{:else}&nbsp;{/if}</span>{#if tete !== null}<span class="or-tele">en tête : {nom(tete)}, {totaux[tete]}</span>{/if}</p>
    {/if}
  </div>
</div>
{:else}
<div class="cadre colonnes" role="group" aria-label="Le dernier vote du public" data-remontee="colonne">
  <div class="plan">
    {#each rangs as id, k (id)}
      <div class="col" class:entre={anime} style="left: {((k * l + passe[k] * large) / W) * 100}%; width: {(l / W) * 100 + 0.03}%; height: {(Math.max(h(totaux[id]), petit * 0.75 + 26) / H) * 100}%; animation-delay: {retard(k)}ms">
        <i class={PALETTES[Math.min(3, k)]} style="animation-delay: {-k * 0.7}s"></i>
        <b class="valeur" class:suivant={id === prochain} style="font-size: {chiffres / 10.8}vh">{totaux[id]}</b>
        <img src={drapeau(id)} alt="" style="width: {petit / 10.8}vh; bottom: 1.3vh" />
      </div>
    {/each}
    {#if tete !== null}<div class="ligne" style="bottom: {(h(totaux[tete]) / H) * 100}%"></div>{/if}
    {#if !entree}
      {@const c = nom(dernier)}
      <div class="grand" style="left: {((devant * l) / W) * 100}%; width: {(large / W) * 100}%">
        <!-- le nom et le nombre, clairs au-dessus de la colonne, sombres sur elle -->
        {#snippet dedans()}<div class="dedans"><img src={drapeau(dernier)} alt="" /><p class="titre-tele" style="font-size: {tient(c, 560, 220) / 10.8}vh">{c}</p><p class="titre-tele nombre">{affiche}</p></div>{/snippet}
        <div class="dehors" aria-hidden="true">{@render dedans()}</div>
        <div class="pleine" style="clip-path: inset({100 - (h(points) / H) * 100}% 0 0 0)">
          {#each { length: 10 } as _, k (k)}<span class="lame" style="left: {k * 10}%"><i class="chaud" style="animation-delay: {-k * 0.6}s"></i></span>{/each}
          {@render dedans()}
        </div>
      </div>
    {/if}
  </div>
  <div class="bandeau">
    {#if entree}<p class="titre-tele tetiere">Les pays en lice</p><p class="plaque">Il reste un pays à appeler.</p>
    {:else}
      <p class="tetiere petite">{#if tete !== null}<span class="or-tele">En tête : {nom(tete)}, {totaux[tete]}</span>{/if}{#if prochain !== null && prochain !== tete}<span>À dépasser : {nom(prochain)}, {totaux[prochain]}</span>{/if}</p>
      <p class="plaque">{#if manque > 0}encore <b class="manque">{manque}</b> pour gagner{:else}en tête !{/if}</p>
    {/if}
  </div>
</div>
{/if}

<style>
  .cadre { position: absolute; inset: 0; color: var(--e-texte); }
  p { margin: 0; }
  svg { position: absolute; inset: 0; width: 100%; height: 100%; }
  .entre { animation: poser 0.45s cubic-bezier(0.2, 0.9, 0.2, 1.2) both; }
  @keyframes poser { from { opacity: 0; transform: scale(0.3); } }
  .trace path { stroke-dasharray: 1; animation: tracer var(--duree) ease-out both; }
  @keyframes tracer { from { stroke-dashoffset: 1; } to { stroke-dashoffset: 0; } }
  .couronne { position: absolute; left: 60.6vw; top: 46.3%; margin-top: -29.4vh; margin-left: 0; display: flex; width: calc(33vw); height: 58.8vh; flex-direction: column; align-items: center; justify-content: center; text-align: center; }
  .feuillage { position: absolute; left: 50%; top: 0; width: 58.8vh; height: 58.8vh; transform: translateX(-50%); }
  .place { position: absolute; left: 4vw; top: 8vh; width: 50vw; height: 88vh; }
  .drap { width: 13.6vh; aspect-ratio: 4 / 3; object-fit: cover; border: 0.4vh solid var(--e-texte); }
  .nom { white-space: nowrap; }
  .nombre { font-variant-numeric: tabular-nums; line-height: 1; }
  .couronne .nombre { color: var(--e-accent); font-size: 23vh; }
  .dessous { position: absolute; left: 57vw; right: 2.5vw; top: 79.5vh; text-align: center; }
  .suite { font-size: 5.4vh; white-space: nowrap; }
  .reperes { display: grid; justify-items: center; margin-top: 1.2vh; font-size: 3.4vh; white-space: nowrap; color: var(--e-doux); }
  .manque { font-variant-numeric: tabular-nums; }

  .colonnes { overflow: hidden; background: var(--e-nuit); }
  .plan { position: absolute; inset: 0; }
  .col { position: absolute; bottom: 0; transform-origin: 50% 100%; }
  .col.entre { animation: monter 0.5s cubic-bezier(0.2, 0.9, 0.2, 1) both; }
  @keyframes monter { from { transform: translateY(100%); } }
  .col::before { content: ''; position: absolute; inset: 0; background: #5a1cc0; }
  .col { contain: layout; } .col i, .lame { overflow: hidden; }
  .col i, .lame i { position: absolute; inset: 0; background-size: 100% 200vh; animation: glisser 9s linear infinite; }
  .lame { position: absolute; top: 0; bottom: 0; width: 10.1%; }
  @keyframes glisser { to { background-position-y: 200vh; } }
  .froid { background-image: linear-gradient(#5a1cc0, #5a62e0, #4cc5ec, #8fd8a8, #f7e61c, #58a8e6, #5a1cc0); }
  .rose { background-image: linear-gradient(#ff4be0, #a05cf0, #4cc5ec, #58a8e6, #8a4be8, #d94be6, #ff4be0); }
  .chaud { background-image: linear-gradient(#ff7b17, #ff5a5a, #ff4be0, #ffa04a, #f7e61c, #ff9a3c, #ff7b17); }
  .valeur { position: absolute; bottom: calc(100% + 0.6vh); left: 50%; transform: translateX(-50%); font-family: var(--e-police); font-weight: 700; line-height: 1; font-variant-numeric: tabular-nums; }
  .valeur.suivant { color: var(--e-or); }
  .col img { position: absolute; left: 50%; transform: translateX(-50%); aspect-ratio: 4 / 3; object-fit: cover; outline: 2px solid #0c0612; }
  .ligne { z-index: 2; position: absolute; left: 0; right: 0; border-top: 0.55vh dashed var(--e-or); }
  .grand { position: absolute; top: 0; bottom: 0; overflow: hidden; }
  .grand > div { position: absolute; inset: 0; }
  .dedans { position: absolute; left: 2.2vh; bottom: 1vh; width: 560px; white-space: nowrap; }
  .dedans img { width: 17.6vh; aspect-ratio: 4 / 3; object-fit: cover; outline: 0.3vh solid #0c0612; }
  .dedans .nombre { font-size: 35vh; line-height: 0.92; }
  .dehors { background: var(--e-nuit); }
  .pleine { --e-texte: #0c0612; }
  .bandeau { position: absolute; left: 0; right: 0; top: 0; display: flex; height: 13.4vh; align-items: stretch; justify-content: space-between; }
  .tetiere { padding: 0 0 0 3.2vw; align-self: center; font-size: 8vh; white-space: nowrap; }
  .tetiere.petite { display: grid; font-size: 4.2vh; font-weight: 600; line-height: 1.25; font-family: var(--e-police); }
  .plaque { display: flex; align-items: center; gap: 0.28em; padding: 0 2.4vw; background: var(--e-or); color: #0c0612; font-family: var(--e-police); font-weight: 600; font-size: 7vh; white-space: nowrap; }
  .plaque .manque { min-width: 1.2em; text-align: center; font-size: 1.35em; font-weight: 700; }
  @media (prefers-reduced-motion: reduce) { .entre, .col.entre, .trace path, .col i, .lame i { animation: none; } }
</style>
