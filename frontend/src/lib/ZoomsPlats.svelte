<script>
  // 1.21 : les zooms et la convergence sur la carte embarquée, quand le fond de carte en ligne manque (pas d'Internet,
  // pas de WebGL, tuiles absentes au bout de 5 s, ou DOUZE_POINTS_TUILES vide) : la carte se rapproche de chaque lieu,
  // ses photos s'allument, puis toutes filent vers chez nous. Même calendrier que ZoomInvites.
  // 1.21.1 : puis plongée rapide sur chez nous et fondu (le 12 arrive ensuite en zoom fondu).
  // 1.24 : d'abord la vue de la France (VUE_FRANCE), les adresses s'y allument une à une, comme sur la carte en ligne.
  import { onMount, onDestroy } from 'svelte'
  import PhotoGroupe from './PhotoGroupe.svelte'
  import { cadre, projeter, interpoler, doux, dureeZoom, invitesDu, allumagePoints, eclatPoint, VUE_FRANCE } from './ouverture.js'
  import { regler, terres, onde, trace, pointAdresse } from './dessinCarte.js'

  let { donnees, monde, cadreFrance, maison, onetape = () => {}, onfin = () => {}, minute = null } = $props()

  let canvas = $state()
  let L = $state(1920), H = $state(1080)
  let c = $state(cadreFrance)
  let montres = $state([])                 // index des groupes dont les photos sont allumées
  let enVol = $state(0)                    // 0 → 1 pendant la convergence
  let phase = $state('zooms')
  let raf = 0, fini = false, t0 = 0, debutPlongee = 0
  let fondu = $state(false)
  const PLONGER = 1500

  const groupes = donnees.groupes
  const sans = donnees.sans_lieu.map((id) => donnees.invites.find((g) => g.id === id)).filter(Boolean)
  const duree = minute?.zoom || dureeZoom(groupes.length)     // 1.26 : minute pile (sans tour : pas de 3D ici)
  const CONVERGENCE = 3200
  const notre = donnees.notre_pays
  const cadres = groupes.map((gr) => cadre([[gr.lieu.lon, gr.lieu.lat]], { largeurMin: gr.lieu.precision === 'maison' ? 0.35 : 1.1, marge: 0 }))
  const cadreTous = cadre([maison, ...groupes.map((gr) => [gr.lieu.lon, gr.lieu.lat])], { largeurMin: 3 })

  // le calendrier : la vue de la France, puis pour chaque lieu, 55 % de vol puis 45 % de pause photos ; puis le recul
  // et la convergence
  const vueFrance = groupes.length ? VUE_FRANCE : 0
  const allumages = allumagePoints(groupes.length)
  let debutConvergence = vueFrance + groupes.length * duree
  function cadreA(ms) {
    if (phase === 'plongee') {
      const t = Math.min(1, (ms - debutPlongee) / PLONGER)
      return interpoler(cadreTous, cadre([maison], { largeurMin: 0.05, marge: 0 }), doux(t))
    }
    if (phase === 'convergence' || ms >= debutConvergence) {
      const t = Math.min(1, (ms - debutConvergence) / 1200)
      const depart = cadres.at(-1) ?? cadreFrance
      return interpoler(depart, cadreTous, doux(t))
    }
    if (ms < vueFrance) return cadreFrance
    const z = ms - vueFrance
    const i = Math.floor(z / duree), dans = (z % duree) / duree
    const depart = i === 0 ? cadreFrance : cadres[i - 1]
    return interpoler(depart, cadres[i], doux(Math.min(1, dans / 0.55)))
  }

  function image(maintenant) {
    if (fini) return
    if (!t0) t0 = maintenant
    const ms = maintenant - t0
    const r = regler(canvas)
    L = r.L; H = r.H
    c = cadreA(ms)
    terres(r.g, monde, c, L, H, { notre })
    if (phase === 'zooms') {
      // 1.24 : les points des adresses (allumés sur la France, éteints au départ du premier zoom)
      groupes.forEach((gr, k) => pointAdresse(r.g, projeter(c, gr.lieu.lon, gr.lieu.lat, L, H),
        eclatPoint(ms, allumages[k], vueFrance), ms - allumages[k], { k: L / 1920 }))
      const z = Math.max(0, ms - vueFrance)
      const i = ms < vueFrance ? -1 : Math.min(groupes.length - 1, Math.floor(z / duree))
      const visibles = []
      for (let k = 0; k <= i; k++) if (k < i || (z % duree) / duree >= 0.5) visibles.push(k)
      if (visibles.length !== montres.length) montres = visibles
      if (ms >= debutConvergence) { phase = 'convergence'; montres = groupes.map((_, k) => k); onetape('convergence') }
    }
    const m = projeter(c, maison[0], maison[1], L, H)
    if (phase === 'convergence') {
      const tc = Math.max(0, (ms - debutConvergence - 1200) / CONVERGENCE)
      enVol = doux(Math.min(1, tc))
      for (const gr of groupes) trace(r.g, projeter(c, gr.lieu.lon, gr.lieu.lat, L, H), m, enVol * 1.05)
      onde(r.g, m, Math.min(0.999, Math.max(0.001, (tc - 0.7) / 0.6)), { rayon: 140 })
      if (tc >= 1.35) { phase = 'plongee'; debutPlongee = ms }
    }
    if (phase === 'plongee') {
      const t = (ms - debutPlongee) / PLONGER
      if (t > 0.6) fondu = true
      if (t >= 1) { finir(); return }
    }
    raf = requestAnimationFrame(image)
  }

  function finir() {
    if (fini) return
    fini = true
    cancelAnimationFrame(raf)
    onfin()
  }

  /** Télécommande « Passer l'étape » : des zooms à la convergence, de la convergence au « 12 ». */
  export function passer() {
    if (phase === 'zooms') {
      const ms = performance.now() - t0
      t0 -= Math.max(0, debutConvergence - ms)
    } else if (phase === 'convergence') {
      phase = 'plongee'
      debutPlongee = performance.now() - t0
    } else finir()
  }

  onMount(() => {
    if (!groupes.length) { phase = 'convergence'; debutConvergence = 0; onetape('convergence') }
    raf = requestAnimationFrame(image)
  })
  onDestroy(() => { fini = true; cancelAnimationFrame(raf) })

  function position(lieu) {
    const p = projeter(c, lieu[0], lieu[1], L, H)
    if (phase === 'zooms' || enVol <= 0) return p
    const m = projeter(c, maison[0], maison[1], L, H)
    return [p[0] + (m[0] - p[0]) * enVol, p[1] + (m[1] - p[1]) * enVol]
  }
</script>

<div class="plats fixed inset-0" class:fondu data-zooms="plats" data-phase={phase}>
  <canvas bind:this={canvas} class="absolute inset-0 h-full w-full"></canvas>
  {#if phase === 'convergence' || phase === 'plongee'}
    {@const m = projeter(c, maison[0], maison[1], L, H)}
    <div class="repere" style="left: {m[0]}px; top: {m[1]}px"><PhotoGroupe maison taille={70} /></div>
    {#if sans.length}
      <div class="repere" style="left: {m[0]}px; top: {m[1] + 70}px" data-sans-lieu><PhotoGroupe invites={sans} taille={64} /></div>
    {/if}
  {/if}
  {#each montres as k (k)}
    {@const p = position([groupes[k].lieu.lon, groupes[k].lieu.lat])}
    <div class="repere" style="left: {p[0]}px; top: {p[1]}px" data-lieu={k}>
      <PhotoGroupe invites={invitesDu(groupes[k], donnees)} taille={phase !== 'zooms' ? 64 - 20 * enVol : 110} noms={phase === 'zooms'} />
    </div>
  {/each}
</div>

<style>
  .repere { position: absolute; transform: translate(-50%, -50%); will-change: left, top; }
  .plats { transition: opacity 600ms ease-in, transform 600ms ease-in, filter 600ms ease-in; }
  .plats.fondu { opacity: 0; transform: scale(1.35); filter: brightness(2.2) blur(6px); }
</style>
