<script>
  // 1.51 (choix du propriétaire du 26/12/2026) : la remontée du dernier pays, propre à une édition, à la place du drapeau qui grandit.
  // Mêmes temps et mêmes repères que DernierVote.svelte, qui calcule tout : ici, on dessine seulement.
  //   un chemin, où les drapeaux attendent dans l'ordre et que le dernier pays remonte : la courbe de lumière (2026), le collier (2017), la
  //   pyramide (2019), l'éventail (2020), la spirale (2022), les cadres (2025), la houle (2027) ;
  //   un niveau par pays, d'après ses points : les méduses et la surface (2018), les pistes et l'arrivée (2021), l'onde sonore (2023) ;
  //   pyramide (2019)… et le rayon qui rebondit dans la pierre (2014), le pont, qui finit au sommet d'une arche (2015) ;
  //   le pissenlit (2016) : une graine par pays autour du cœur, sa tige grandit avec ses points, jusqu'au cercle du premier ;
  //   le cœur de lumière, en spirale (2011) ; les papillons (2013), les flammes (2012), les piles de perles (2010) ;
  //   colonne (2024) : une colonne par pays, du premier au dernier ; celle du dernier pays, plus large, grandit vers la ligne du premier.
  // 1.86 : `film` (0 à 1) : la place déjà ouverte au dernier pays, donnée par la vidéo du dévoilement (filmRemontee.js), qui lit ce dessin-ci.
  // `points` : le total affiché, avec ses décimales. Les places glissent : un pays dépassé recule d'un cran, sans saut.
  import { untrack } from 'svelte'
  import { cubicOut } from 'svelte/easing'
  import { prefersReducedMotion, Tween } from 'svelte/motion'
  import { urlDrapeau } from './drapeaux.js'
  import { codePays } from './pays.js'
  import { depasse } from './dernier.js'
  import { E, nuance } from './habillage.js'
  import Medaillon from './Medaillon.svelte'
  let { genre, rangs, parId, totaux, dernier, tete, entree, pasEntree = 0, anime = true, points = 0, manque = 0, film = null } = $props()

  const W = 1920, H = 1080, LARGE = 620, LIGNE = 236
  const drapeau = (id) => urlDrapeau(codePays(parId[id].pays, parId[id].code_pays))
  const ouvre = new Tween(0, { easing: cubicOut })                     // la place du dernier pays s'ouvre quand il est appelé
  const ouvert = $derived(film ?? ouvre.current)
  $effect(() => { ouvre.set(entree ? 0 : 1, { duration: anime && !prefersReducedMotion.current ? 450 : 0 }) })
  const n = $derived(rangs.length)
  /** De 0 (devant le dernier pays) à 1 (dépassé). */
  const passe = $derived(rangs.map((id) => depasse(points, totaux[id])))
  const devant = $derived(passe.reduce((s, x) => s + 1 - x, 0))
  const affiche = $derived(Math.round(points))
  const prochain = $derived(entree ? null : rangs.filter((id) => totaux[id] > affiche).at(-1) ?? null)
  const nom = (id) => parId[id].pays
  const regle = document.createElement('canvas').getContext('2d')
  /** Un nom long rétrécit, jamais coupé : mesuré dans la police de l'édition. */
  const tient = (mot, max, corps) => { regle.font = `${E.textes.police.graisse} 100px "${E.textes.police.famille}", sans-serif`; return Math.min(corps, (max / Math.max(1, regle.measureText(mot).width)) * 100) }
  const retard = (k) => (n - 1 - k) * pasEntree                          // du dernier au premier

  // ---- les chemins : un point pour t de 0 (en bas) à 1 (au sommet)
  const { PI, sin, cos, floor } = Math
  const droites = (P) => { const L = P.slice(1).map((p, i) => Math.hypot(p[0] - P[i][0], p[1] - P[i][1])), tout = L.reduce((a, b) => a + b, 0); return (t) => { let d = t * tout, i = 0; while (i < L.length - 1 && d > L[i]) d -= L[i++]; const k = Math.min(1, d / L[i]); return [P[i][0] + (P[i + 1][0] - P[i][0]) * k, P[i][1] + (P[i + 1][1] - P[i][1]) * k] } }
  const CHEMINS = {
    courbe: (t) => { const a = PI * (0.35 + 1.72 * t), rx = 470 - 90 * t, ry = 190 - 40 * t; return [600 + cos(a) * rx, 836 - 620 * t + sin(a) * ry] },
    collier: (t) => { const x = Math.min(2.999, t * 3), k = floor(x), u = x - k, v = u < 0.9 ? u / 0.9 : 1, w = u < 0.9 ? 0 : (u - 0.9) / 0.1, X = 100 + 940 * (k % 2 ? 1 - v : v); return [X + (k < 2 ? sin(PI * w) * (k % 2 ? -34 : 34) : 0), 800 - 285 * k + 4 * 105 * v * (1 - v) - (k < 2 ? 285 * w : 0)] },
    pyramide: droites([[1060, 960], [90, 960], [575, 110]]),
    eventail: (t) => { const a = PI * (1 + t); return [575 + cos(a) * 480, 820 + sin(a) * 640] },
    houle: (t) => [80 + 990 * t, 900 - 740 * t + 135 * sin(t * 2 * PI * 2.25)],
    spirale: (t) => { const a = PI * 0.6 + 2 * PI * 2.1 * t, d = 455 - 380 * t; return [575 + cos(a) * d, 540 + sin(a) * d] },
    // la lumière entre par la pointe de la pierre et rebondit d'une facette à l'autre jusqu'à la table
    diamant: droites([[575, 985], [708, 838], [352, 700], [905, 560], [150, 425], [1035, 300], [235, 185], [575, 96]]),
    pont: (t) => { const x = t * 2.5, k = Math.min(2, floor(x)), u = x - k; return [75 + 990 * t, 930 - 560 * t - 235 * sin(PI * u)] },
    // un cœur qui se resserre : de sa pointe jusqu'au creux du petit, au milieu
    battement: (t) => { const u = PI + t * 3 * PI, s = 1 - 0.7 * t; return [575 + ((16 * sin(u) ** 3) / 16) * 500 * s, 505 + 105 * t - ((13 * cos(u) - 5 * cos(2 * u) - 2 * cos(3 * u) - cos(4 * u) + 2.4) / 14.6) * 455 * s] },
    cadres: droites([[1050, 980], [1050, 110], [95, 110], [95, 980], [900, 980], [900, 260], [245, 260], [245, 830], [750, 830], [750, 410], [395, 410], [395, 620], [575, 620]]),
  }
  const C = untrack(() => CHEMINS[genre] ?? CHEMINS.courbe), chemin = $derived(genre in CHEMINS)
  const pts = Array.from({ length: 401 }, (_, q) => C(q / 400)), cumul = [0]
  pts.forEach((p, q) => { if (q) cumul.push(cumul[q - 1] + Math.hypot(p[0] - pts[q - 1][0], p[1] - pts[q - 1][1])) })
  const trace = 'M' + pts.filter((_, q) => q % 2 === 0).map((p) => p.map((x) => x.toFixed(1)).join(' ')).join('L')
  /** Le point à une part `t` de la longueur (0 : en bas, 1 : au sommet). */
  function sur(t) {
    const but = Math.min(1, Math.max(0, t)) * cumul[400]
    let a = 0, b = 400
    while (b - a > 1) { const m = (a + b) >> 1; if (cumul[m] <= but) a = m; else b = m }
    const k = (but - cumul[a]) / (cumul[b] - cumul[a] || 1)
    return [pts[a][0] + (pts[b][0] - pts[a][0]) * k, pts[a][1] + (pts[b][1] - pts[a][1]) * k]
  }
  const rayon = $derived(Math.min(38, (cumul[400] / Math.max(1, n)) * 0.4))
  const place = (p) => sur(1 - p / Math.max(1, n - 1 + ouvert))

  const LAMES = [nuance('#ffffff'), nuance('#0b55c4'), nuance('#e01b3c'), nuance('#ffd800'), nuance('#0b2a8a'), nuance('#12a14b')]
  const ARC = ['#5c46e8', '#b04ce6', '#ff48b0', '#ff3452', '#ff8228', '#ffd436', '#78dc50', '#28c8e2'].map((c) => nuance(c))
  const forme = $derived({ pyramide: 'M0 -108L104 72H-104Z', cadres: 'M-92 -92H92V92H-92Z', diamant: 'M-48 -96H48L100 -30L0 104L-100 -30Z' }[genre] ?? 'M100 0A100 100 0 1 1 -100 0A100 100 0 1 1 100 0Z')

  // ---- un niveau par pays : sa place dans la rangée, et sa hauteur d'après ses points
  const part = $derived(1020 / (n + 1.4 * ouvert)), gros = $derived(part * 1.4 * ouvert)
  const X = (k) => 60 + k * part + passe[k] * gros + part / 2                 // les autres
  const moi = $derived(60 + devant * part + gros / 2)                        // le dernier pays
  const f1 = (x) => x.toFixed(1)
  const filets = (x, y, R, i) => Array.from({ length: 5 }, (_, q) => { const x0 = x + (q / 4 - 0.5) * 1.3 * R; return `M${f1(x0)} ${f1(y)}q${f1(R * 0.5)} ${f1(R * 0.7)} 0 ${f1(R * 1.4)}t0 ${f1(R * (1 + ((q + i) % 3) * 0.4))}` }).join('')
  const dome = (x, y, R) => `M${f1(x - R)} ${f1(y)}C${f1(x - R)} ${f1(y - R * 1.5)} ${f1(x + R)} ${f1(y - R * 1.5)} ${f1(x + R)} ${f1(y)}Z`

  /** Une flamme (2012) : son pied, sa pointe, sa largeur. */
  const feu = (x, bas, h, l, s = 1) => `M${f1(x)} ${f1(bas)}C${f1(x - l * 1.25)} ${f1(bas - h * 0.12)} ${f1(x - l * 0.62)} ${f1(bas - h * 0.6)} ${f1(x + s * l * 0.35)} ${f1(bas - h)}C${f1(x + s * l * 0.1)} ${f1(bas - h * 0.66)} ${f1(x + l * 1.3)} ${f1(bas - h * 0.34)} ${f1(x)} ${f1(bas)}Z`
  // un papillon (2013) : ses deux ailes d'un côté, dans un carré de 100
  const AILES = 'M4 0C14 -30 48 -74 84 -78C102 -80 104 -58 94 -38C84 -16 56 0 30 5C58 8 62 14 68 26C76 42 66 62 56 80C50 88 44 82 38 70C28 50 12 24 4 3Z'

  // ---- le pissenlit (2016) : la place autour du cœur (le premier en haut, puis dans le sens des aiguilles) et la longueur de la tige
  const tourP = $derived(2 * PI / Math.max(1, n + 1.5 * ouvert))
  const angle = (p, g = 0) => -PI / 2 + (p + 0.5 + g) * tourP
  const tige = (v) => 172 + (290 * v) / haut
  const RP = $derived(Math.min(34, 172 * tourP * 0.62))
  const soies = Array.from({ length: 22 }, (_, q) => { const a = (q / 22) * 2 * PI, d = q % 2 ? 1 : 0.8; return `M0 0L${(cos(a) * d).toFixed(3)} ${(sin(a) * d).toFixed(3)}` }).join('')

  // ---- les colonnes (2024)
  const haut = $derived(Math.max(10, tete === null ? 0 : totaux[tete], points))
  const h = (v) => ((H - LIGNE) * v) / haut
  const large = $derived(LARGE * ouvert)
  const l = $derived((W - large) / Math.max(1, n))
  const chiffres = $derived(Math.min(50, l * 0.58)), petit = $derived(Math.min(64, l * 0.78))
  /** Trois chiffres tiennent aussi dans la colonne (1.86 : 107 était coupé). */
  const grandNombre = $derived(tient('8'.repeat(String(totaux[dernier]).length), 560, 378))
  const PALETTES = ['froid', 'froid', 'froid', 'rose']
</script>

{#snippet rond(id, x, y, r, dernierPays)}
  <g transform="translate({x} {y})">
    {#if dernierPays}<circle r={r * 2.1} fill="url(#lueur-or)" />{/if}
    <g clip-path="url(#rond)" transform="scale({r / 100})"><image href={drapeau(id)} x="-134" y="-100" width="268" height="201" preserveAspectRatio="xMidYMid slice" /></g>
    <path d={forme} transform="scale({r / 100})" vector-effect="non-scaling-stroke" fill="none" stroke={dernierPays ? 'var(--e-or)' : id === prochain ? nuance('#ffffff') : 'var(--e-texte)'} stroke-width={dernierPays || id === prochain ? 6 : 3.5} />
  </g>
{/snippet}

{#if genre !== 'colonne'}
<div class="cadre {genre}" role="group" aria-label="Le dernier vote du public" data-remontee={genre}>
  <svg viewBox="0 0 {W} {H}" aria-hidden="true">
    <defs><clipPath id="rond"><path d={forme} /></clipPath>
      <radialGradient id="lueur-or"><stop offset="0" stop-color={nuance('#ffc45a')} stop-opacity=".85" /><stop offset="1" stop-color={nuance('#ffc45a')} stop-opacity="0" /></radialGradient></defs>
    {#if chemin}
      {#if genre === 'diamant'}
        <!-- la pierre, de profil : sa couronne et sa culasse, en facettes -->
        <g stroke={nuance('#5fe4fa')} stroke-opacity=".5" stroke-width="2.5" stroke-linejoin="round">
          <path d="M262 62H888L1092 292L575 1036L58 292Z" fill={nuance('#0c1260')} fill-opacity=".62" />
          <path d="M58 292H1092M262 62L340 292L575 62L810 292L888 62M340 292L575 1036L810 292" fill="none" stroke-opacity=".28" />
          <path d="M340 292H575V1036Z" fill={nuance('#163ce2')} fill-opacity=".2" stroke="none" /><path d="M810 292H1092L575 1036Z" fill={nuance('#f024d0')} fill-opacity=".13" stroke="none" /></g>
      {:else if genre === 'pont'}
        <!-- les arches : des files de boules pendues au ruban, arc-en-ciel -->
        {#each { length: 61 } as _, i (i)}{@const [x, y] = C(i / 60)}{@const base = 965 - 520 * (i / 60)}{#each { length: Math.max(1, floor((base - y) / 26)) } as _, j (j)}<circle cx={x} cy={y + j * 26} r={Math.max(2.5, 9 - j * 0.45)} fill={ARC[floor((i / 61) * 8)]} fill-opacity={Math.max(0.22, 0.95 - j * 0.06)} />{/each}{/each}
      {/if}
      <g class:trace={anime && entree} fill="none" stroke-linecap="round" stroke-linejoin="round" style="--duree: {Math.max(400, n * pasEntree)}ms">
        {#if genre === 'courbe' || genre === 'pyramide'}<path d={trace} pathLength="1" stroke={nuance('#9fd4ff')} stroke-opacity=".1" stroke-width="46" /><path d={trace} pathLength="1" stroke={nuance('#9fd4ff')} stroke-opacity=".22" stroke-width="22" /><path d={trace} pathLength="1" stroke={nuance('#fff')} stroke-width="8" />
        {:else if genre === 'houle'}{#each [[nuance('#12a07a'), 118], [nuance('#84ee70'), 88], [nuance('#7a167c'), 58], [nuance('#ff2268'), 30]] as [c, e] (e)}<path d={trace} pathLength="1" stroke={c} stroke-width={e} />{/each}
        {:else if genre === 'diamant'}{#each [[nuance('#f024d0'), 34, 0.22], [nuance('#163ce2'), 20, 0.6], [nuance('#3bdcf5'), 9, 1], [nuance('#ffffff'), 3, 1]] as [c, e, o] (e)}<path d={trace} pathLength="1" stroke={c} stroke-width={e} stroke-opacity={o} stroke-linejoin="miter" />{/each}
        {:else if genre === 'battement'}{#each [[nuance('#7a30dc'), 46, 0.2], [nuance('#ff2852'), 26, 0.4], [nuance('#ff7a28'), 13, 0.8], [nuance('#ffffff'), 5, 1]] as [c, e, o] (e)}<path d={trace} pathLength="1" stroke={c} stroke-width={e} stroke-opacity={o} />{/each}
        {:else if genre === 'pont'}<path d={trace} pathLength="1" stroke={nuance('#ffffff')} stroke-opacity=".25" stroke-width="3" />
        {:else if genre === 'collier'}<path d={trace} pathLength="1" stroke={nuance('#8a7dff')} stroke-width="7" />
        {:else if genre === 'spirale'}{#each { length: 7 } as _, i (i)}<path d={trace} pathLength="1" transform="rotate({(i - 3) * 2.2} 575 540)" stroke={[nuance('#f0382c'), nuance('#ff8b4d'), nuance('#9fe8bd')][i % 3]} stroke-width="2" />{/each}
        {:else if genre === 'cadres'}<path d={trace} pathLength="1" stroke={nuance('#ff7a14')} stroke-width="40" stroke-linecap="butt" stroke-linejoin="miter" /><path d={trace} pathLength="1" stroke={nuance('#0a0a0a')} stroke-width="24" stroke-linecap="butt" stroke-linejoin="miter" />{/if}
      </g>
      {#if genre === 'eventail'}
        {#each rangs as id, k (id)}{@const [x, y] = place(k + passe[k] * ouvert)}<path class:entre={anime} style="animation-delay: {retard(k)}ms; transform-origin: 575px 980px" d="M575 980L{x} {y}" stroke={LAMES[k % 6]} stroke-width={Math.max(8, rayon * 0.8)} />{/each}
        {#if !entree}{@const [x, y] = place(devant)}<path d="M575 980L{x} {y}" stroke="var(--e-or)" stroke-width={rayon * 1.5 * ouvert} />{/if}<circle cx="575" cy="980" r="46" fill="var(--e-nuit)" stroke={nuance('#fff')} stroke-width="8" />
      {/if}
      {#each rangs as id, k (id)}{@const [x, y] = place(k + passe[k] * ouvert)}
        <g class:entre={anime} style="animation-delay: {retard(k)}ms; transform-origin: {x}px {y}px">{#if genre === 'collier'}<circle cx={x} cy={y} r={rayon * 1.2} fill={k % 2 ? nuance('#ff3a30') : nuance('#0a0616')} stroke={k % 2 ? nuance('#0a0616') : nuance('#ff3a30')} stroke-width={rayon * 0.28} stroke-dasharray="{rayon * 0.3} {rayon * 0.3}" />{/if}{@render rond(id, x, y, rayon, false)}</g>
      {/each}
      {#if !entree}{@const [x, y] = place(devant)}<g opacity={ouvert}>{@render rond(dernier, x, y, Math.min(62, rayon * 1.65), true)}</g>{/if}
    {:else if genre === 'pissenlit'}
      {@const LIM = tige(totaux[tete] ?? haut)}
      <circle cx="575" cy="540" r={LIM} fill="none" stroke="var(--e-or)" stroke-width="3" stroke-dasharray="3 13" stroke-linecap="round" />
      {#each rangs as id, k (id)}{@const a = angle(k + passe[k] * 1.5 * ouvert)}{@const R = tige(totaux[id])}{@const x = 575 + cos(a) * R}{@const y = 540 + sin(a) * R}{@const c = [nuance('#14c8d8'), nuance('#c23af0'), nuance('#3a5cff'), nuance('#ff3fae')][k % 4]}
        <g class:entre={anime} style="animation-delay: {retard(k)}ms; transform-origin: 575px 540px"><path d="M{575 + cos(a) * 60} {540 + sin(a) * 60}L{x} {y}" stroke={id === prochain ? nuance('#ffffff') : c} stroke-width={id === prochain ? 5 : 3} /><path d={soies} transform="translate({x} {y}) scale({RP * 1.75})" vector-effect="non-scaling-stroke" stroke={id === prochain ? nuance('#ffffff') : c} stroke-width="1.8" stroke-linecap="round" />{@render rond(id, x, y, RP * 0.86, false)}</g>
      {/each}
      {#if !entree}{@const a = angle(devant, 0.25)}{@const R = tige(points)}{@const x = 575 + cos(a) * R}{@const y = 540 + sin(a) * R}{@const G = Math.max(44, RP * 1.7)}
        <g opacity={ouvert}><path d="M{575 + cos(a) * 60} {540 + sin(a) * 60}L{x} {y}" stroke="var(--e-or)" stroke-width="8" stroke-linecap="round" /><path d={soies} transform="translate({x} {y}) scale({G * 1.7})" vector-effect="non-scaling-stroke" stroke="var(--e-or)" stroke-width="2.6" stroke-linecap="round" />{@render rond(dernier, x, y, G * 0.9, true)}</g>
      {/if}
      <circle cx="575" cy="540" r="60" fill={nuance('#1a1460')} stroke={nuance('#ffffff')} stroke-width="3" />
    {:else if genre === 'vol' || genre === 'brasier' || genre === 'bulles'}
      <!-- un niveau par pays : son papillon vole, sa flamme monte ou sa pile de perles grandit avec ses points, jusqu'à la ligne du premier -->
      {@const Y = (v) => 860 - (690 * v) / haut}{@const R = Math.min(34, part * 0.45)}{@const BAS = 1000}
      {#if tete !== null}<path d="M40 {Y(totaux[tete]) - R * 1.6}H1100" stroke="var(--e-or)" stroke-width="4" stroke-dasharray="4 15" stroke-linecap="round" />{/if}
      {#snippet un(id, x, v, z, or)}{@const y = Y(v)}
        {#if genre === 'brasier'}
          {#each [[1, 1, or ? 'var(--e-or)' : nuance('#ce161e')], [0.76, 0.66, or ? nuance('#fff4c0') : nuance('#ff760e')], [0.5, 0.36, or ? nuance('#ffffff') : nuance('#ffd23c')]] as [q, e, c] (q)}<path d={feu(x, BAS + 30, (BAS + 30 - y + z * 0.4) * q, z * 1.8 * e, or ? -1 : 1)} fill={c} />{/each}
        {:else if genre === 'bulles'}
          {@const p = z * 0.62}{#each { length: Math.max(0, floor((BAS + 40 - y - z * 0.6) / (p * 1.7))) } as _, j (j)}<circle cx={x} cy={y + z * 0.9 + p + j * p * 1.7} r={p} fill="url(#perle{or ? 3 : (j * 2 + (id % 3)) % 3})" />{/each}
        {:else}
          <path d="M{x} {y + z}q{z * 0.7} {(BAS - y) * 0.3} 0 {(BAS + 60 - y) * 0.5}t0 {(BAS + 60 - y) * 0.5}" fill="none" stroke={or ? 'var(--e-or)' : [nuance('#16c8de'), nuance('#ff3468'), nuance('#b02ab2')][id % 3]} stroke-width={or ? 6 : 2.5} stroke-dasharray="2 10" stroke-linecap="round" />
          {#each [1, -1] as d (d)}<g class="aile" style="transform-origin: {x}px {y}px; animation-delay: {-(id % 7) * 0.13}s"><path d={AILES} transform="translate({x} {y}) scale({(d * z * 1.95) / 100} {(z * 1.95) / 100})" fill={or ? 'var(--e-or)' : [nuance('#16c8de'), nuance('#ff3468'), nuance('#b02ab2'), nuance('#68f6c4')][id % 4]} stroke={nuance('#081626')} stroke-width="4" /></g>{/each}
        {/if}
        {#if genre === 'brasier'}{@render rond(id, x, BAS - 4, Math.min(z, 50), or)}{:else}{@render rond(id, x, y, z * (genre === 'vol' ? 0.72 : 1), or)}{/if}
      {/snippet}
      {#if genre === 'bulles'}<defs>{#each [[nuance('#ffffff'), nuance('#eceaf0'), nuance('#6e6a78')], [nuance('#ffc4e6'), nuance('#e82098'), nuance('#5e0a3c')], [nuance('#fff0c0'), nuance('#c9a040'), nuance('#54400e')], [nuance('#fff0c0'), 'var(--e-or)', nuance('#8a5c10')]] as c, i (i)}<radialGradient id="perle{i}" cx=".36" cy=".32" r=".72"><stop offset="0" stop-color={c[0]} /><stop offset=".5" stop-color={c[1]} /><stop offset="1" stop-color={c[2]} /></radialGradient>{/each}</defs>{/if}
      {#each rangs as id, k (id)}{@const x = X(k)}<g class:entre={anime} style="animation-delay: {retard(k)}ms; transform-origin: {x}px {BAS}px">{@render un(id, x, totaux[id], R, false)}</g>{/each}
      {#if !entree}<g opacity={ouvert}>{@render un(dernier, moi, points, Math.max(R * 1.6, 50), true)}</g>{/if}
    {:else if genre === 'meduses'}
      <!-- la surface : le premier y est déjà ; chacun nage à la hauteur de ses points -->
      {@const Y = (v) => 900 - (740 * v) / haut}{@const R = Math.min(46, part * 0.47)}
      <path d="M40 {Y(totaux[tete] ?? haut) - R * 1.5}q65 -22 130 0t130 0t130 0t130 0t130 0t130 0t130 0t130 0" fill="none" stroke={nuance('#d8fbff')} stroke-width="6" stroke-linecap="round" />
      {#each rangs as id, k (id)}{@const x = X(k)}{@const y = Y(totaux[id])}
        <g class:entre={anime} style="animation-delay: {retard(k)}ms; transform-origin: {x}px {y}px"><path d={filets(x, y, R, k)} fill="none" stroke={id === prochain ? nuance('#ffffff') : [nuance('#5fc8ff'), nuance('#4fe0c8'), nuance('#a99bff')][k % 3]} stroke-width="2.6" stroke-linecap="round" /><clipPath id="d{k}"><path d={dome(x, y, R)} /></clipPath><image href={drapeau(id)} clip-path="url(#d{k})" x={x - R * 1.1} y={y - R * 1.35} width={R * 2.2} height={R * 1.65} preserveAspectRatio="none" /><path d={dome(x, y, R)} fill="none" stroke={nuance('#d8fbff')} stroke-width={id === prochain ? 5 : 2.5} /></g>
      {/each}
      {#if !entree}{@const y = Y(points)}{@const G = Math.max(R * 1.5, 44)}
        <g opacity={ouvert}><circle cx={moi} cy={y - G * 0.5} r={G * 2.3} fill="url(#lueur-or)" /><path d={filets(moi, y, G, 1)} fill="none" stroke="var(--e-or)" stroke-width="4.5" stroke-linecap="round" /><clipPath id="moi"><path d={dome(moi, y, G)} /></clipPath><image href={drapeau(dernier)} clip-path="url(#moi)" x={moi - G * 1.1} y={y - G * 1.35} width={G * 2.2} height={G * 1.65} preserveAspectRatio="none" /><path d={dome(moi, y, G)} fill="none" stroke="var(--e-or)" stroke-width="6" /></g>{/if}
    {:else if genre === 'onde'}
      <!-- une seule onde : la barre de chacun, de part et d'autre du milieu -->
      {@const Y = (v) => 14 + (400 * v) / haut}{@const m = 520}
      {#if tete !== null}{#each [-1, 1] as c, i (i)}<path d="M50 {m + c * Y(totaux[tete])}H1090" stroke="var(--e-or)" stroke-width="5" stroke-dasharray="18 14" />{/each}{/if}
      {#each rangs as id, k (id)}{@const x = X(k)}{@const v = Y(totaux[id])}
        <g class:entre={anime} style="animation-delay: {retard(k)}ms; transform-origin: {x}px {m}px"><rect x={x - part * 0.34} y={m - v} width={part * 0.68} height={2 * v} fill={id === prochain ? nuance('#ffffff') : [nuance('#ff0a7d'), nuance('#1f55ff'), nuance('#8a4aff')][k % 3]} /><image href={drapeau(id)} x={x - part * 0.44} y={m - part * 0.33} width={part * 0.88} height={part * 0.66} /></g>
      {/each}
      {#if !entree}{@const v = Y(points)}{#each { length: 5 } as _, q (q)}{@const e = v * (0.72 + 0.28 * Math.sin(((q + 0.5) / 5) * PI))}<rect x={moi - gros / 2 + (q * gros) / 5 + gros * 0.02} y={m - e} width={gros * 0.16} height={2 * e} fill="var(--e-or)" />{/each}<image href={drapeau(dernier)} opacity={ouvert} x={moi - 48} y={m - 36} width="96" height="72" />{/if}
    {:else}
      <!-- des pistes : le ruban de chacun s'allonge vers la ligne d'arrivée -->
      {@const L = (v) => 60 + (860 * v) / haut}{@const e = 880 / 1020}{@const Y = (x) => 100 + (x - 60) * e}{@const b = part * e}
      {#if tete !== null}{@const x = L(totaux[tete]) + b * 0.7 + 12}<path d="M{x} 70V1000" stroke={nuance('#fff')} stroke-width="7" /><path d="M{x} 40l22 22l-22 22l-22 -22Z" fill={nuance('#fff')} />{/if}
      {#each rangs as id, k (id)}{@const y = Y(X(k))}{@const x = L(totaux[id])}
        <g class:entre={anime} style="animation-delay: {retard(k)}ms; transform-origin: 60px {y}px">{#each [0, 1, 2] as q (q)}<path d="M40 {y + (q - 1) * b * 0.2}H{x}" stroke={[['#0b55c4', '#ffd800', '#0b55c4'], ['#12a14b', '#ffffff', '#e01b3c'], ['#ffffff', '#0b55c4', '#ffffff'], ['#e01b3c', '#ffffff', '#e01b3c']][k % 4][q]} stroke-width={b * 0.2 + 0.6} />{/each}<image href={drapeau(id)} x={x - b * 0.62} y={y - b * 0.46} width={b * 1.24} height={b * 0.93} />{#if id === prochain}<rect x={x - b * 0.62} y={y - b * 0.46} width={b * 1.24} height={b * 0.93} fill="none" stroke={nuance('#fff')} stroke-width="5" />{/if}</g>
      {/each}
      {#if !entree}{@const y = Y(moi)}{@const x = L(points)}{@const g = gros * e}{#each [0, 1, 2] as q (q)}<path d="M40 {y + (q - 1) * g * 0.27}H{x}" stroke={['var(--e-or)', nuance('#ffffff'), 'var(--e-or)'][q]} stroke-width={g * 0.27 + 0.6} />{/each}<image href={drapeau(dernier)} opacity={ouvert} x={x - 60} y={y - 45} width="120" height="90" /><rect opacity={ouvert} x={x - 60} y={y - 45} width="120" height="90" fill="none" stroke="var(--e-or)" stroke-width="7" />{/if}
    {/if}
  </svg>
  <div class="place" data-trou="voile"></div>
  <div class="couronne" data-trou><span class="feuillage"><Medaillon {genre} pousse={anime && entree} /></span>
    {#if entree}<p class="titre-tele" style="font-size: {tient('Les pays', 430, 104) / 10.8}vh">Les pays<br />en lice</p>
    {:else}
      <img class="drap" src={drapeau(dernier)} alt="" />
      <p class="titre-tele nom" style="font-size: {tient(nom(dernier), genre === 'pyramide' ? 330 : genre === 'diamant' ? 390 : 440, 118) / 10.8}vh">{nom(dernier)}</p>
      <p class="titre-tele nombre points">{affiche}</p>
    {/if}
  </div>
  <div class="dessous" data-trou>
    {#if entree}<p class="suite">Il reste un pays à appeler.</p>
    {:else}
      <p class="suite titre-tele" style="font-size: {tient(`encore ${manque} points pour gagner`, 740, 58) / 10.8}vh">{#if manque > 0}encore <span class="or-tele manque">{manque}</span> {manque > 1 ? 'points' : 'point'} pour gagner{:else}<span class="or-tele">en tête !</span>{/if}</p>
      <p class="reperes"><span>{#if prochain !== null && prochain !== tete}à dépasser : {nom(prochain)}, {totaux[prochain]}{:else}&nbsp;{/if}</span>{#if tete !== null && manque > 0}<span class="or-tele">en tête : {nom(tete)}, {totaux[tete]}</span>{/if}</p>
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
        {#snippet dedans()}<div class="dedans"><img src={drapeau(dernier)} alt="" /><p class="titre-tele" style="font-size: {tient(c, 560, 220) / 10.8}vh">{c}</p><p class="titre-tele nombre" style="font-size: {grandNombre / 10.8}vh">{affiche}</p></div>{/snippet}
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
      <p class="tetiere petite">{#if tete !== null && manque > 0}<span class="or-tele">En tête : {nom(tete)}, {totaux[tete]}</span>{/if}{#if prochain !== null && prochain !== tete}<span>À dépasser : {nom(prochain)}, {totaux[prochain]}</span>{/if}</p>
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
  .aile { animation: voler 0.9s ease-in-out infinite alternate; }
  @keyframes voler { from { transform: scaleX(1); } to { transform: scaleX(0.45); } }
  .trace path { stroke-dasharray: 1; animation: tracer var(--duree) ease-out both; }
  @keyframes tracer { from { stroke-dashoffset: 1; } to { stroke-dashoffset: 0; } }
  .couronne { position: absolute; left: 60.6vw; top: 46.3%; margin-top: -29.4vh; margin-left: 0; display: flex; width: calc(33vw); height: 58.8vh; flex-direction: column; align-items: center; justify-content: center; text-align: center; }
  .couronne > :not(.feuillage) { position: relative; z-index: 1; }
  .feuillage { position: absolute; left: 50%; top: 0; width: 58.8vh; height: 58.8vh; transform: translateX(-50%); }
  .place { position: absolute; left: 4vw; top: 8vh; width: 50vw; height: 88vh; }
  .cadres .feuillage, .houle .feuillage, .pistes .feuillage, .eventail .feuillage, .onde .feuillage, .diamant .feuillage, .pont .feuillage, .vol .feuillage, .brasier .feuillage, .bulles .feuillage, .battement .feuillage { scale: 0.9; } .cadres .dessous, .houle .dessous, .pistes .dessous, .eventail .dessous, .spirale .dessous, .diamant .dessous, .pont .dessous, .vol .dessous, .brasier .dessous, .bulles .dessous, .battement .dessous { top: 81.5vh; }
  .drap { width: 13.6vh; aspect-ratio: 4 / 3; object-fit: cover; border: 0.4vh solid var(--e-texte); }
  .onde .couronne { --e-texte: #0a0550; --e-accent: #ff0a7d; } .pyramide .couronne { padding-top: 19vh; } .pyramide .drap { width: 10vh; } .pyramide .couronne .nombre { font-size: 19vh; }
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
  .ligne { z-index: 2; min-height: 0; border-radius: 0; position: absolute; left: 0; right: 0; border-top: 0.55vh dashed var(--e-or); }
  .grand { position: absolute; top: 0; bottom: 0; overflow: hidden; }
  .grand > div { position: absolute; inset: 0; }
  .dedans { position: absolute; left: 2.2vh; bottom: 1vh; width: 560px; white-space: nowrap; }
  .dedans img { width: 17.6vh; aspect-ratio: 4 / 3; object-fit: cover; outline: 0.3vh solid #0c0612; }
  .dedans .nombre { line-height: 0.92; }
  .dehors { background: var(--e-nuit); }
  .pleine { --e-texte: #0c0612; }
  .bandeau { position: absolute; left: 0; right: 0; top: 0; display: flex; height: 13.4vh; align-items: stretch; justify-content: space-between; }
  .tetiere { padding: 0 0 0 3.2vw; align-self: center; font-size: 8vh; white-space: nowrap; }
  .tetiere.petite { display: grid; font-size: 4.2vh; font-weight: 600; line-height: 1.25; font-family: var(--e-police); }
  .plaque { display: flex; align-items: center; gap: 0.28em; padding: 0 2.4vw; background: var(--e-or); color: #0c0612; font-family: var(--e-police); font-weight: 600; font-size: 7vh; white-space: nowrap; }
  .plaque .manque { min-width: 1.2em; text-align: center; font-size: 1.35em; font-weight: 700; }
  @media (prefers-reduced-motion: reduce) { .entre, .col.entre, .trace path, .col i, .lame i, .aile { animation: none; } }
</style>
