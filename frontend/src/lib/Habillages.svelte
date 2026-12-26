<script>
  // 1.51 (demande du propriétaire du 26/12/2026) : Réglages › Habillages de la télé. Voir les habillages, et en fabriquer : un texte à
  // copier dans une IA qui cherche les vidéos sur YouTube, sa réponse à coller ici. Le serveur la contrôle ; rien n'est envoyé dehors.
  // L'habillage d'une soirée se choisit dans la soirée (ModifierSoiree.svelte).
  import { onMount } from 'svelte'
  import { api } from './api.js'
  import ApercuHabillage from './ApercuHabillage.svelte'
  import BoutonMaintenu from './components/BoutonMaintenu.svelte'
  import Repliable from './components/Repliable.svelte'
  import { Button } from './components/ui/button/index.js'
  let { onchange = () => {} } = $props()

  const GROUPES = [['perso', 'Les tiens'], ['coeurs', "L'allure de départ"], ['editions', 'Éditions du concours'], ['styles', 'Styles']]
  let tous = $state.raw([]), pret = $state(false), erreur = $state('')
  let vu = $state.raw(null)                 // l'habillage montré en grand
  let demande = $state(''), depart = $state(''), texte = $state(''), occupe = $state(false)
  let resultat = $state.raw(null)           // { ok, erreurs, donnees, correction }
  let dit = $state(''), zone = $state(null), aCopier = $state('')

  async function lire() {
    try { tous = (await api.get('/api/habillages?donnees=1')).habillages; pret = true } catch (x) { erreur = x.message }
  }
  onMount(lire)

  // En http sur le Wi-Fi, pas de presse-papiers moderne : le texte s'affiche, sélectionné
  async function copier(contenu) {
    dit = ''; aCopier = ''
    try {
      if (!window.isSecureContext || !navigator.clipboard) throw new Error('pas de presse-papiers moderne')
      await navigator.clipboard.writeText(contenu)
      dit = 'Copié.'
    } catch {
      aCopier = contenu
      await new Promise((r) => setTimeout(r))
      zone?.select()
      try { dit = document.execCommand('copy') ? 'Copié.' : 'Sélectionné : copie-le à la main.' } catch { dit = 'Sélectionné : copie-le à la main.' }
    }
  }
  async function faire(f) {
    erreur = ''; dit = ''; occupe = true
    try { await f() } catch (x) { erreur = x.message } finally { occupe = false }
  }
  const prompt = () => faire(async () => copier((await api.post('/api/habillages/prompt', { demande, depart })).prompt))
  const verifier = () => faire(async () => { resultat = await api.post('/api/habillages/controle', { texte }) })
  const garder = () => faire(async () => {
    const r = await api.post('/api/habillages', { texte })
    texte = ''; resultat = null; await lire(); vu = tous.find((h) => h.id === r.id) ?? null; dit = `« ${r.nom} » est gardé : choisis-le dans une soirée.`; onchange()
  })
  const supprimer = (h) => faire(async () => { await api.del(`/api/habillages/${h.id}`); if (vu?.id === h.id) vu = null; await lire(); onchange() })
</script>

<section class="mt-4 rounded-2xl border bg-card p-5" aria-label="Habillages de la télé" data-habillages>
  <h2 class="text-intertitre font-semibold">Habillages de la télé</h2>
  <p class="mt-1 text-secondaire text-muted-foreground">L'allure de tous les écrans de la télé. Elle se choisit pour chaque soirée, dans « Modifier ». Ici, tu les regardes et tu en ajoutes.</p>

  {#if vu}
    <div class="mt-3 grid gap-2 rounded-xl border p-3" data-habillage-vu>
      <ApercuHabillage habillage={vu} anime />
      <div class="flex flex-wrap items-center gap-2">
        <p class="mr-auto min-w-0 text-secondaire"><span class="font-medium">{vu.nom}</span> <span class="text-muted-foreground">{vu.description}</span></p>
        <Button variant="outline" size="sm" onclick={() => (vu = null)}>Fermer</Button>
      </div>
    </div>
  {/if}

  <Repliable class="mt-3" titre="Voir les habillages" nombre={tous.length} {pret}>
    {#each GROUPES as [cle, titre] (cle)}{@const ceux = tous.filter((h) => h.groupe === cle)}
      {#if ceux.length}
        <h3 class="mt-3 px-2 text-secondaire font-medium first:mt-1">{titre}</h3>
        <ul class="mt-2 grid gap-3 px-2 sm:grid-cols-2" aria-label={titre}>
          {#each ceux as h (h.id)}
            <li class="grid content-start gap-2 rounded-xl border p-2">
              <ApercuHabillage habillage={h} />
              <div class="flex items-start gap-2">
                <p class="mr-auto min-w-0"><span class="block text-secondaire font-medium">{h.nom}</span><span class="block text-petit text-muted-foreground">{h.description}</span></p>
                {#if cle === 'perso'}<BoutonMaintenu nom="Supprimer" disabled={occupe || h.prise} onconfirme={() => supprimer(h)} />{/if}
              </div>
              {#if h.prise && cle === 'perso'}<p class="text-petit text-muted-foreground">Une soirée à venir s'en sert.</p>{/if}
              <Button variant="outline" size="sm" onclick={() => { vu = h; document.querySelector('[data-habillages]')?.scrollIntoView({ block: 'start' }) }} aria-label={`Voir « ${h.nom} » animé`}>Voir animé</Button>
            </li>
          {/each}
        </ul>
      {/if}
    {/each}
  </Repliable>

  <h3 class="mt-5 font-medium">Ajouter un habillage avec une IA</h3>
  <ol class="mt-2 grid gap-4">
    <li class="grid gap-2">
      <p class="text-secondaire">1. Dis ce que tu veux, puis copie le texte dans une IA qui cherche sur le web. Elle trouve les vidéos sur YouTube et rend l'habillage.</p>
      <label class="grid gap-1 text-secondaire">Une édition ou un style
        <input class="saisie" bind:value={demande} maxlength="400" placeholder="Eurovision 2016 à Stockholm" data-demande />
      </label>
      <label class="grid gap-1 text-secondaire">Partir d'un habillage (facultatif)
        <select class="saisie" bind:value={depart}>
          <option value="">De zéro</option>
          {#each tous.filter((h) => h.id) as h (h.id)}<option value={h.id}>{h.nom}</option>{/each}
        </select>
      </label>
      <div><Button variant="outline" disabled={occupe} onclick={prompt} data-copier-prompt>Copier le texte pour l'IA</Button></div>
    </li>
    <li class="grid gap-2">
      <label class="grid gap-1 text-secondaire">2. Colle ici toute sa réponse
        <textarea class="saisie" rows="5" bind:value={texte} oninput={() => (resultat = null)} spellcheck="false" data-coller></textarea>
      </label>
      <div><Button variant={resultat?.ok ? 'outline' : 'default'} disabled={occupe || !texte.trim()} onclick={verifier} data-verifier>Vérifier</Button></div>
      {#if resultat?.ok}
        <div class="grid gap-2 rounded-xl border p-3" data-controle="bon">
          <ApercuHabillage habillage={{ id: 'apercu', nom: resultat.donnees.nom, donnees: resultat.donnees }} anime />
          <p class="text-secondaire"><span class="font-medium">{resultat.donnees.nom}</span> <span class="text-muted-foreground">{resultat.donnees.description}</span></p>
          {#if resultat.donnees.sources.length}<p class="text-petit text-muted-foreground">Vidéos données par l'IA, à vérifier : {#each resultat.donnees.sources as l, i (i)}<a class="mr-2 underline" href={l} target="_blank" rel="noopener noreferrer">vidéo {i + 1}</a>{/each}</p>{/if}
          <div><Button disabled={occupe} onclick={garder} data-garder>Garder cet habillage</Button></div>
        </div>
      {:else if resultat}
        <div class="grid gap-2 rounded-xl border border-destructive/60 p-3" role="alert" data-controle="mauvais">
          <p class="text-secondaire font-medium">Pas encore bon. L'IA peut le corriger.</p>
          <ul class="list-disc pl-5 text-secondaire">{#each resultat.erreurs.slice(0, 12) as x, i (i)}<li class="break-words">{x}</li>{/each}</ul>
          <div><Button variant="outline" onclick={() => copier(resultat.correction)} data-copier-correction>Copier la correction pour l'IA</Button></div>
        </div>
      {/if}
    </li>
  </ol>
  {#if aCopier}<textarea bind:this={zone} class="saisie mt-2 w-full" rows="6" readonly value={aCopier} aria-label="Texte à copier"></textarea>{/if}
  {#if dit}<p class="mt-2 text-secondaire text-muted-foreground" role="status">{dit}</p>{/if}
  {#if erreur}<p class="mt-2 text-secondaire" role="alert">{erreur}</p>{/if}
</section>
