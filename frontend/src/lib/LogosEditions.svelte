<script>
  // 1.81 (demande du propriétaire du 01/01/2027) : les logos des éditions, importés en un zip. Ils restent sur le NAS ; dans une soirée,
  // « Logo de l'édition » (pages/Images.svelte) pose celui de son concours et de son année.
  import { onMount } from 'svelte'
  import { api } from './api.js'
  import BoutonMaintenu from './components/BoutonMaintenu.svelte'
  import Repliable from './components/Repliable.svelte'
  let editions = $state([]), envoi = $state(false), message = $state(''), erreur = $state('')
  const NOMS = { esc: 'Eurovision', junior: 'Eurovision Junior', asia: 'Eurovision Asia', intervision: 'Intervision' }
  const groupes = $derived(Object.entries(NOMS).map(([cle, nom]) => ({ nom, annees: editions.filter((e) => e.startsWith(`${cle}-`)).map((e) => e.slice(-4)) })).filter((g) => g.annees.length))
  onMount(async () => { try { editions = (await api.get('/api/logos-editions')).editions } catch { /* la section reste vide */ } })
  async function importer(e) {
    const f = e.currentTarget.files[0]
    e.currentTarget.value = ''
    if (!f) return
    envoi = true; message = erreur = ''
    try {
      const r = await fetch('/api/logos-editions', { method: 'PUT', body: f, credentials: 'same-origin' }), d = await r.json().catch(() => null)
      if (!r.ok) throw new Error(d?.detail || `Le serveur a répondu ${r.status}.`)
      editions = d.editions
      message = `${d.recus} logo${d.recus > 1 ? 's' : ''} importé${d.recus > 1 ? 's' : ''}${d.ignores ? `, ${d.ignores} fichier${d.ignores > 1 ? 's' : ''} laissé${d.ignores > 1 ? 's' : ''} de côté` : ''}.`
    } catch (x) { erreur = x.message } finally { envoi = false }
  }
  async function vider() {
    message = erreur = ''
    try { await api.delete('/api/logos-editions'); editions = []; message = 'Les logos des éditions sont supprimés. Ceux déjà posés dans une soirée y restent.' } catch (x) { erreur = x.message }
  }
</script>

<p class="mt-1 text-secondaire text-muted-foreground">Un fichier zip d'images, une par édition : esc-1985.png, junior-2012.jpg, asia-2026.png, intervision-2025.png. Elles restent sur le NAS et partent avec « Exporter la configuration ». Dans une soirée, le bouton « Logo de l'édition » pose la bonne.</p>
<div class="mt-3 flex flex-wrap items-center gap-2">
  <label class="depot" class:attente={envoi}>{envoi ? 'Envoi…' : 'Importer des logos'}
    <input type="file" accept=".zip,application/zip" class="sr-only" aria-label="Importer des logos d'éditions" disabled={envoi} onchange={importer} data-importer-logos /></label>
  {#if editions.length}<BoutonMaintenu forme="bouton" nom="Supprimer les logos des éditions" onconfirme={vider} />{/if}
</div>
{#if message}<p class="mt-2 text-secondaire text-muted-foreground" role="status" data-logos-message>{message}</p>{/if}
{#if erreur}<p class="mt-2 text-secondaire text-destructive" role="alert">{erreur}</p>{/if}
{#if editions.length}
  <Repliable class="mt-3" titre="Éditions qui ont leur logo" nombre={editions.length}>
    <ul class="grid gap-2 p-2 text-secondaire">{#each groupes as g (g.nom)}<li><span class="font-medium">{g.nom}</span> <span class="text-muted-foreground">{g.annees.join(', ')}</span></li>{/each}</ul>
  </Repliable>
{/if}

<style>
  .depot { display: inline-flex; min-height: 2.25rem; cursor: pointer; align-items: center; border-radius: 0.6rem; border: 1px solid var(--border); padding: 0 0.9rem; font-weight: 500; }
  .depot:focus-within { border-color: var(--ring); }
  .attente { opacity: 0.6; cursor: default; }
</style>
