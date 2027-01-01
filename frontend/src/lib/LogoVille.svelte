<script>
  // 1.82 (demande du propriétaire du 01/01/2027) : le « 12 » de la ville, à côté du titre de la soirée, dès qu'on la choisit. S'il manque, celui de la
  // capitale est montré, et l'onglet Habillage dit comment faire le sien. À sa gauche, le logo officiel de l'édition (importé par l'hôte).
  import { api } from './api.js'
  import { srcDouze } from './douze.svelte.js'
  let { ville = '', pays = '', concours = '', annee = 0 } = $props()
  let r = $state.raw(null)
  $effect(() => {
    const q = new URLSearchParams({ ville: ville.trim(), pays_hote: pays, concours, annee: String(Number(annee) || 0) })
    if (!ville.trim() && !pays && !(concours && Number(annee))) { r = null; return }
    let vivant = true
    const attente = setTimeout(() => api.get(`/api/douze?${q}`).then((x) => { if (vivant) r = x }).catch(() => {}), 250)
    return () => { vivant = false; clearTimeout(attente) }
  })
</script>

<div class="flex flex-wrap items-center gap-x-6 gap-y-3">
{#if r?.logo}
  <div class="flex min-h-24 items-center gap-3" data-logo-officiel={r.logo.version ? r.logo.cle : ''}>
    {#if r.logo.version}
      {#key r.logo.cle + r.logo.version}<span class="plaque"><img src={`/api/logos-editions/${r.logo.cle}?v=${r.logo.version}`} alt="Logo officiel de l'édition" class="max-h-16 max-w-28 object-contain" /></span>{/key}
    {:else}<span class="grid h-20 w-32 shrink-0 place-items-center rounded-lg border border-dashed px-2 text-center text-petit text-muted-foreground">Logo officiel</span>
      <p class="max-w-44 text-petit text-muted-foreground">Le logo officiel de {annee} n'est pas encore là. Il se dépose dans Habillage.</p>{/if}
  </div>
{/if}
<div class="flex min-h-24 flex-1 basis-60 items-center gap-3" data-logo-ville={r?.douze?.id ?? ''} data-logo-manque={r?.manque?.cle ?? ''} aria-live="polite">
  {#if r?.douze}
    {#key r.douze.id}<img src={srcDouze(r.douze.id, true)} alt={`Le 12 de ${r.douze.de || r.douze.ville}`} width="300" height="181" class="h-auto w-32 shrink-0" />{/key}
  {:else}<span class="grid h-20 w-32 shrink-0 place-items-center rounded-lg border border-dashed text-grand font-light text-muted-foreground" aria-hidden="true">12</span>{/if}
  <p class="min-w-0 text-petit">
    {#if r?.manque}<span class="block text-secondaire font-medium">{r.manque.ville}</span><span class="block text-relancer">{r.manque.de ? `Son 12 manque : ${r.manque.de} prête le sien.` : 'Son 12 manque : celui de l\'appli le remplace.'}</span><span class="block text-muted-foreground">Il t'attend dans Habillage, avec le texte pour ChatGPT.</span>
    {:else if r?.douze}<span class="block text-secondaire font-medium">{r.douze.ville}</span><span class="block text-muted-foreground">Le 12 de la ville</span>
    {:else}<span class="text-muted-foreground">Le 12 de la ville apparaît ici.</span>{/if}
  </p>
</div>
</div>

<style>
  /* logos sombres ou clairs : un fond moyen les montre tous */
  .plaque { display: grid; width: 8rem; height: 5rem; flex: none; place-items: center; border-radius: 0.6rem; background: #f4f1f6; padding: 0.5rem; }
</style>
