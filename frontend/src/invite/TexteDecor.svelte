<script>
  // 1.58 : l'explication d'un décor (textes : app/clins.json) : dans la feuille de l'icône, et dans l'onglet « Le décor ».
  import { srcDouze } from '$lib/douze.svelte.js'
  let { d, titre = true } = $props()
</script>

{#if titre}
  <p class="text-petit text-muted-foreground">Le décor de la télé ce soir</p>
  <h2 class="text-titre font-light">{d.ville ? `${d.ville} ${d.annee}` : d.nom}</h2>
{/if}
{#if d.hote}<p class="text-justify hyphens-auto mt-3">{d.hote}</p>{/if}
{#if d.douze}
  <!-- 1.62 : le « 12 » de la ville, et pourquoi il est fait ainsi -->
  <div class="mt-4 flex items-center gap-4 rounded-xl border bg-background p-4" data-pourquoi-douze>
    <img src={srcDouze(d.douze.id, true)} alt="" class="w-28 shrink-0" />
    <div class="min-w-0"><h3 class="font-semibold">Pourquoi ce 12 ?</h3><p class="mt-0.5 text-secondaire">{d.douze.pourquoi}</p></div>
  </div>
{/if}
{#if d.lien}
<h3 class="mt-5 font-semibold">{d.ville || d.id ? "D'où vient l'idée" : 'Pourquoi des cœurs'}</h3>
<p class="text-justify hyphens-auto mt-1">{d.lien}</p>
{/if}
{#if d.clins.length}
<h3 class="mt-5 font-semibold">Les clins d'œil à repérer</h3>
<dl class="mt-2 grid gap-3">
  {#each d.clins as c (c.quand)}
    <div class="rounded-xl border bg-background px-4 py-3"><dt class="font-medium">{c.quand}</dt><dd class="mt-0.5 text-secondaire text-muted-foreground">{c.quoi}</dd></div>
  {/each}
</dl>
{/if}
{#if d.suite}<p class="mt-3 text-secondaire text-muted-foreground" data-suite>La suite s'écrira ici après le dévoilement.</p>{/if}
