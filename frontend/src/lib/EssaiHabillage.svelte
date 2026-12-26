<script>
  // 1.52 (demande du propriétaire du 26/12/2026) : dans une soirée test qui porte un habillage à l'essai. À la fin : le garder, ou écrire ce
  // qu'il faut changer, écran par écran ; l'appli rend le texte à coller à la suite de la conversation avec l'IA, puis relance un essai.
  import { api } from './api.js'
  import { copier, lireFichier } from './copier.js'
  import { Button } from './components/ui/button/index.js'
  import { tick } from 'svelte'
  let { soiree, fini = false, onnouvelle = () => {} } = $props()
  const id = $derived(soiree.habillage?.id ?? '')
  let essai = $state(null), bilan = $state({}), changer = $state(false), texte = $state(''), occupe = $state(false), erreur = $state(''), dit = $state('')
  let suite = $state(''), zone = $state(null), refus = $state.raw(null), garde = $state(false)
  $effect(() => {
    const cle = id; essai = null
    if (cle.startsWith('perso-')) api.get(`/api/habillages/${cle}/essai`).then((r) => { if (cle === id) { essai = r; bilan = { ...r.bilan }; changer = Object.keys(r.bilan).length > 0 } }).catch(() => {})
  })
  async function faire(f) { erreur = ''; dit = ''; occupe = true; try { await f() } catch (x) { erreur = x.message } finally { occupe = false } }
  const montrer = async () => { await tick(); return zone }
  const valider = () => faire(async () => { await api.post(`/api/habillages/${id}/valider`, {}); garde = true })
  const demander = () => faire(async () => { suite = (await api.post(`/api/habillages/${id}/bilan`, { bilan })).prompt; dit = await copier(suite, montrer) })
  const corriger = () => faire(async () => { dit = await copier(refus.correction, async (t) => { suite = t; return montrer() }) })
  const relancer = () => faire(async () => {
    const r = await api.post('/api/habillages/controle', { texte })
    if (!r.ok) { refus = r; return }
    const n = await api.post('/api/habillages/essayer', { texte, remplace: id })
    texte = ''; suite = ''; onnouvelle(n.soiree)
  })
  const fichier = (e) => faire(async () => { const t = await lireFichier(e); if (t !== null) { texte = t; refus = null } })
</script>

{#if garde}
  <section class="mt-4 rounded-2xl border border-primary/50 bg-card p-5" role="status" data-essai-garde><p><strong>« {essai?.nom} » est gardé.</strong> <span class="text-secondaire text-muted-foreground">Tu peux le choisir dans tes soirées.</span></p></section>
{:else if essai?.essai}
  <section class="mt-4 rounded-2xl border border-primary/50 bg-card p-5" aria-label="Habillage à l'essai" data-essai-habillage={fini ? 'fini' : 'en-cours'}>
    <h2 class="text-intertitre font-semibold">{fini ? `« ${essai.nom} » te plaît ?` : `Habillage à l'essai : « ${essai.nom} »`}</h2>
    <p class="mt-1 text-secondaire text-muted-foreground">{fini ? 'Garde-le, ou dis ce qu\'il faut changer : l\'IA refait le fichier, et tu l\'essaies de nouveau.' : 'Joue la soirée test. À la fin, tu le gardes ou tu demandes des changements ; tu peux déjà noter ce que tu vois.'}</p>
    <div class="mt-3 flex flex-wrap gap-2">
      <Button variant={fini && !changer ? 'default' : 'outline'} disabled={occupe} onclick={valider} data-valider-habillage>Garder cet habillage</Button>
      <Button variant="outline" onclick={() => (changer = !changer)} aria-expanded={changer} data-changements>{changer ? 'Fermer les changements' : 'Demander des changements'}</Button>
    </div>
    {#if changer}
      <ol class="mt-4 grid gap-4">
        <li>
          <p class="text-secondaire">1. Écris seulement là où tu veux un changement.</p>
          <div class="mt-2 grid gap-3 sm:grid-cols-2">
            {#each essai.sections as x (x.cle)}<label class="grid gap-1 text-secondaire">{x.nom}<textarea class="saisie" rows="2" maxlength="600" bind:value={bilan[x.cle]} data-remarque={x.cle}></textarea></label>{/each}
          </div>
          <div class="mt-3"><Button variant={texte.trim() ? 'outline' : 'default'} disabled={occupe || !Object.values(bilan).some((v) => v?.trim())} onclick={demander} data-copier-suite>Copier la demande pour l'IA</Button></div>
          {#if suite}<textarea bind:this={zone} class="saisie mt-2 w-full" rows="5" readonly value={suite} aria-label="Demande à coller dans la conversation"></textarea><p class="mt-1 text-petit text-muted-foreground">Colle ce texte à la suite de ta conversation avec l'IA.</p>{/if}
        </li>
        <li class="grid gap-2">
          <label class="grid gap-1 text-secondaire">2. Colle ici sa nouvelle réponse, ou choisis son fichier
            <textarea class="saisie" rows="4" bind:value={texte} oninput={() => (refus = null)} spellcheck="false" data-coller-suite></textarea>
          </label>
          <div class="flex flex-wrap items-center gap-2">
            <Button variant={texte.trim() ? 'default' : 'outline'} disabled={occupe || !texte.trim()} onclick={relancer} data-relancer>Essayer cette version</Button>
            <label class="choix">Choisir un fichier<input type="file" class="sr-only" accept=".json,.txt,.md,application/json,text/plain" onchange={fichier} /></label>
          </div>
          {#if refus}
            <div class="rounded-xl border border-destructive/60 p-3" role="alert" data-refus>
              <p class="text-secondaire font-medium">Pas encore bon. L'IA peut le corriger.</p>
              <ul class="mt-1 list-disc pl-5 text-secondaire">{#each refus.erreurs.slice(0, 12) as x, i (i)}<li class="break-words">{x}</li>{/each}</ul>
              <div class="mt-2"><Button variant="outline" onclick={corriger}>Copier la correction pour l'IA</Button></div>
            </div>
          {/if}
        </li>
      </ol>
    {/if}
    {#if dit}<p class="mt-2 text-secondaire text-muted-foreground" role="status">{dit}</p>{/if}
    {#if erreur}<p class="mt-2 text-secondaire" role="alert">{erreur}</p>{/if}
  </section>
{/if}

<style>
  .choix { display: inline-flex; min-height: 2.75rem; cursor: pointer; align-items: center; border: 1px solid var(--primary); border-radius: 0.5rem; padding: 0 1rem; }
  .choix:focus-within { outline: 2px solid var(--ring); outline-offset: 2px; }
</style>
