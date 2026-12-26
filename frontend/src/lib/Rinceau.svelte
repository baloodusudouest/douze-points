<script>
  // 1.51 : un feuillage d'or en couronne autour d'un rond (photo d'un invité, nombre du dernier pays). Dessin original, en SVG ; il
  // déborde de la case qui le contient. `n` : feuilles de chaque côté ; `pousse` : les feuilles sortent l'une après l'autre.
  import { nuance } from './habillage.js'
  let { n = 9, r = 56, graine = 1, pousse = false } = $props()
  const uid = $props.id()
  const hasard = (g) => () => { g = (g * 16807) % 2147483647; return g / 2147483647 }
  const cote = (a0, a1, g) => {
    const q = hasard(g * 7919 + 13), P = (u) => { const a = a0 + (a1 - a0) * u; return [50 + Math.cos(a) * r, 50 + Math.sin(a) * r, a] }
    return { tige: Array.from({ length: 25 }, (_, j) => (j ? 'L' : 'M') + P(j / 24).slice(0, 2).map((x) => x.toFixed(1)).join(' ')).join(''),
      feuilles: Array.from({ length: n }, (_, j) => { const [x, y, a] = P((j + 0.5) / n), z = r * (0.2 + q() * 0.08)
        return { t: `translate(${x.toFixed(1)} ${y.toFixed(1)}) rotate(${((a * 180) / Math.PI + (a1 > a0 ? 90 : -90) + (j % 2 ? 48 : -48)).toFixed(0)}) scale(${(z / 100).toFixed(3)})`, d: j * 45 } }) }
  }
  const cotes = $derived([cote(1.75, 4.5, graine), cote(1.39, -1.36, graine + 5)])
</script>

<svg viewBox="0 0 100 100" aria-hidden="true" class:pousse>
  <defs><linearGradient id="{uid}-or" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color={nuance('#fff3cf')} /><stop offset=".45" stop-color={nuance('#f0b65a')} /><stop offset="1" stop-color={nuance('#8a4a1c')} /></linearGradient></defs>
  {#each cotes as c, k (k)}
    <path d={c.tige} fill="none" stroke={nuance('#f0b65a')} stroke-width="1.1" stroke-linecap="round" />
    {#each c.feuilles as f, j (j)}<g transform={f.t}><path class="feuille" style="animation-delay: {f.d}ms" d="M0 0C14 -34 52 -44 100 0C52 26 18 24 0 0Z" fill="url(#{uid}-or)" /></g>{/each}
  {/each}
</svg>

<style>
  svg { pointer-events: none; position: absolute; inset: 0; width: 100%; height: 100%; overflow: visible; }
  .pousse .feuille { animation: sortir 0.5s cubic-bezier(0.2, 0.9, 0.2, 1.3) both; }
  @keyframes sortir { from { transform: scale(0); } }
  @media (prefers-reduced-motion: reduce) { .pousse .feuille { animation: none; } }
</style>
