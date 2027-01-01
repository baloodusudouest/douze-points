<script>
  // 1.82.1 (demande du propriétaire du 01/01/2027) : le « 12 » des écrans, dans tous les décors : celui de la ville, du pays ou du décor.
  // Sans choix, le premier qui existe, dans cet ordre (`douze_de`, app/main.py).
  import { api } from './api.js'
  import { srcDouze } from './douze.svelte.js'
  import { Button } from './components/ui/button/index.js'
  // `soiree` : son numéro ; `version` : change : relire (le décor, l'image déposée) ; `onchange` : un autre est choisi
  let { soiree, version = '', onchange = async () => {} } = $props()
  const NOMS = { ville: 'De la ville', pays: 'Du pays', decor: 'Du décor' }
  let r = $state.raw(null), occupe = $state(false), souci = $state('')
  $effect(() => {
    void version
    let vivant = true
    api.get(`/api/soirees/${soiree}/douze`).then((x) => { if (vivant) r = x }).catch((x) => { if (vivant) souci = x.message })
    return () => { vivant = false }
  })
  async function prendre(choix) {
    if (choix === r.choix) return
    occupe = true; souci = ''
    try { r = await api.put(`/api/soirees/${soiree}/douze`, { choix }); await onchange() } catch (x) { souci = x.message } finally { occupe = false }
  }
</script>

{#if r}
  <div class="basis-full" role="group" aria-label="Le 12 des écrans" data-choix-douze={r.choix}>
    <p class="text-petit text-muted-foreground">Le 12 des écrans</p>
    <ul class="mt-2 grid grid-cols-3 gap-2 sm:max-w-lg">
      {#each r.options as o (o.cle)}{@const absent = !o.id && o.cle !== 'decor'}
        <li><Button variant="ghost" class="h-full w-full flex-col items-center justify-start gap-1 rounded-xl border-2 p-2 font-normal whitespace-normal {r.choix === o.cle ? 'border-primary! bg-primary/22!' : 'border-border!'} text-foreground!"
            aria-pressed={r.choix === o.cle} disabled={occupe || absent || !r.modifiable} onclick={() => prendre(o.cle)} data-douze-choix={o.cle}>
          {#if o.id}<img src={srcDouze(o.id, true)} alt="" width="300" height="181" class="h-auto w-full max-w-28" />{:else}<span class="grid h-14 place-items-center text-grand font-light text-muted-foreground" aria-hidden="true">{absent ? '–' : '12'}</span>{/if}
          <span class="text-petit font-medium">{NOMS[o.cle]}</span>
          <span class="text-petit text-muted-foreground">{o.ville || (absent ? 'Pas encore là' : "Celui de l'appli")}</span>
        </Button></li>
      {/each}
    </ul>
  </div>
{/if}
{#if souci}<p class="basis-full text-secondaire text-destructive" role="alert">{souci}</p>{/if}
