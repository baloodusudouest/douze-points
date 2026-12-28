<script>
  // 1.58 : l'explication d'un décor (textes : app/clins.json) : dans la feuille de l'icône, et dans l'onglet « Le décor ».
  let { d, titre = true } = $props()
</script>

{#if titre}
  <p class="text-petit text-muted-foreground">Le décor de la télé ce soir</p>
  <h2 class="text-titre font-light">{d.ville ? `${d.ville} ${d.annee}` : d.nom}</h2>
{/if}
<p class="mt-3">{d.hote}</p>
<h3 class="mt-5 font-semibold">{d.ville ? "D'où vient l'idée" : 'Pourquoi des cœurs'}</h3>
<p class="mt-1">{d.lien}</p>
<h3 class="mt-5 font-semibold">Les clins d'œil à repérer</h3>
<dl class="mt-2 grid gap-3">
  {#each d.clins as c (c.quand)}
    <div class="rounded-xl border bg-background px-4 py-3"><dt class="font-medium">{c.quand}</dt><dd class="mt-0.5 text-secondaire text-muted-foreground">{c.quoi}</dd></div>
  {/each}
</dl>
{#if d.suite}<p class="mt-3 text-secondaire text-muted-foreground" data-suite>La suite s'écrira ici après le dévoilement.</p>{/if}
