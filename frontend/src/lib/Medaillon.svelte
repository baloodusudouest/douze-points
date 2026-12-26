<script>
  // 1.51 : ce qui entoure le nombre du dernier pays (Remontee.svelte) et, pour deux éditions, la photo d'un invité (PhotoCoeur.svelte).
  // Un dessin original par édition, dans une case de 100 × 100 ; il en déborde.
  import Rinceau from './Rinceau.svelte'
  let { genre, n = 22, r = 49, graine = 3, pousse = false } = $props()
  const uid = $props.id()
  const T = 2 * Math.PI, f1 = (x) => x.toFixed(1)
  const tour = (nb, R, dec = 0) => Array.from({ length: nb }, (_, i) => { const a = (i / nb) * T + dec; return [50 + Math.cos(a) * R, 50 + Math.sin(a) * R, (a * 180) / Math.PI] })
  const rosace = (R, lobes, creux, ph) => 'M' + Array.from({ length: 97 }, (_, q) => { const b = (q / 96) * T, d = R * (1 + creux * Math.sin(lobes * b + ph)); return `${f1(50 + Math.cos(b) * d)} ${f1(50 + Math.sin(b) * d)}` }).join('L') + 'Z'
  const LAMES = ['#ffffff', '#0b55c4', '#ffffff', '#e01b3c', '#ffd800', '#0b2a8a', '#ffffff', '#12a14b', '#f7f2e4', '#e01b3c', '#0b55c4', '#ffd800']
</script>

{#if genre === 'courbe'}<Rinceau {n} {r} {graine} {pousse} />
{:else}
<svg viewBox="0 0 100 100" aria-hidden="true" class={genre} class:pousse>
  {#if genre === 'collier'}
    <circle cx="50" cy="50" {r} fill="none" stroke="#8a7dff" stroke-width="1" />
    <g class="tourne">{#each tour(n, r) as [x, y, a], i (i)}{@const R = (r * 3.1) / n * (i % 2 ? 0.8 : 1)}
      <g transform="translate({f1(x)} {f1(y)}) rotate({f1(a)})"><circle r={R} fill={i % 2 ? '#0a0616' : '#ff3a30'} stroke="#0a0616" stroke-width=".5" />{#if i % 3 === 0}<path d="M{-R * 0.7} 0H{R * 0.7}M0 {-R * 0.7}V{R * 0.7}" stroke={i % 2 ? '#ff3a30' : '#0a0616'} stroke-width={R * 0.3} />{:else if i % 3 === 1}<circle r={R * 0.48} fill={i % 2 ? '#ff3a30' : '#0a0616'} />{:else}<path d="M{-R * 0.8} {-R * 0.35}H{R * 0.8}M{-R * 0.8} {R * 0.35}H{R * 0.8}" stroke={i % 2 ? '#ff3a30' : '#0a0616'} stroke-width={R * 0.28} />{/if}<circle cx={-R * 0.3} cy={-R * 0.36} r={R * 0.24} fill="#fff" opacity=".5" /></g>{/each}</g>
  {:else if genre === 'meduses'}
    <defs><radialGradient id="{uid}-b"><stop offset="0" stop-color="#0a3a68" stop-opacity=".75" /><stop offset=".78" stop-color="#0f5a8e" stop-opacity=".7" /><stop offset=".94" stop-color="#4fbbe0" stop-opacity=".6" /><stop offset="1" stop-color="#eaffff" /></radialGradient></defs>
    <circle cx="50" cy="50" r="50" fill="url(#{uid}-b)" /><path d="M14 38A38 38 0 0 1 34 14" fill="none" stroke="#fff" stroke-width="1.6" stroke-linecap="round" opacity=".9" />
    {#each [[8, 92, 4], [97, 84, 3], [92, 96, 1.8], [1, 78, 1.8]] as [x, y, R] (x)}<circle cx={x} cy={y} r={R} fill="none" stroke="#bff4ff" stroke-width=".6" />{/each}
  {:else if genre === 'pyramide'}
    <g fill="none" stroke-linejoin="round"><path d="M50 -10L112 100H-12Z" fill="#07112e" fill-opacity=".85" stroke="#cfe0ff" stroke-opacity=".2" stroke-width="4" /><path d="M50 -10L112 100H-12Z" stroke="#fff" stroke-width=".9" /><path d="M50 -1L104 95.500H-4Z" stroke="#e9a94c" stroke-width=".5" /></g>
  {:else if genre === 'eventail'}
    <g class="tourne">{#each tour(36, 0) as [, , a], i (i)}<path d="M50 50L{f1(50 + 58 * Math.cos((a * Math.PI) / 180))} {f1(50 + 58 * Math.sin((a * Math.PI) / 180))}L{f1(50 + 58 * Math.cos((a * Math.PI) / 180 + T / 36 + 0.004))} {f1(50 + 58 * Math.sin((a * Math.PI) / 180 + T / 36 + 0.004))}Z" fill={LAMES[i % 12]} />{/each}</g><circle cx="50" cy="50" r="49" fill="#060a40" />
  {:else if genre === 'pistes'}
    <rect x="0" y="0" width="100" height="100" fill="#0d0730" stroke="#fff" stroke-width="1" />{#each ['#0b55c4', '#ffd800', '#e01b3c'] as c, i (c)}<path d="M-14 {-5 - i * 1.6}H114M-14 {105 + i * 1.6}H114" stroke={c} stroke-width="1.6" />{/each}
  {:else if genre === 'onde'}
    <rect x="-3" y="2" width="106" height="96" fill="#fff" stroke="#0a0550" stroke-width="2" /><circle cx="2" cy="50" r=".9" fill="#0a0550" /><circle cx="98" cy="50" r=".9" fill="#0a0550" />
  {:else if genre === 'spirale'}
    <g fill="none" class="tourne">{#each { length: 11 } as _, i (i)}<path d={rosace(r * (0.94 + i * 0.022), 9, 0.055 + i * 0.006, i * 0.32)} stroke={['#f0382c', '#ff8b4d', '#9fe8bd'][i % 3]} stroke-width=".35" />{/each}</g>
  {:else if genre === 'houle'}
    {#each [['#12a07a', 1.17], ['#84ee70', 1.12], ['#7a167c', 1.07], ['#ff2268', 1.02], ['#0a0c46', 0.965]] as [c, z], i (c)}<path d={rosace(r * z, 5, 0.022, i * 0.5)} fill={c} />{/each}
  {:else if genre === 'cadres'}
    <rect width="100" height="100" fill="#0a0a0a" />{#each ['#ff7a14', '#f0141e', '#12cfd0', '#ff4fa0'] as c, i (c)}<rect x={-1 - i * 2.6} y={-1 - i * 2.6} width={102 + i * 5.2} height={102 + i * 5.2} fill="none" stroke={c} stroke-width="1.5" stroke-dasharray={i % 2 ? '1.5 1.5' : 'none'} />{/each}
  {/if}
</svg>
{/if}

<style>
  svg { pointer-events: none; position: absolute; inset: 0; width: 100%; height: 100%; overflow: visible; }
  .tourne { transform-origin: 50px 50px; animation: tourner 60s linear infinite; }
  .pousse { animation: grandir 0.7s cubic-bezier(0.2, 0.9, 0.2, 1.1) both; }
  @keyframes tourner { to { transform: rotate(360deg); } }
  @keyframes grandir { from { opacity: 0; transform: scale(0.7); } }
  @media (prefers-reduced-motion: reduce) { .tourne, .pousse { animation: none; } }
</style>
