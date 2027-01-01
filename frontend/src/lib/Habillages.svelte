<script>
  // 1.51 (demande du propriétaire du 26/12/2026) : Réglages › Habillages de la télé. Voir les habillages, et en fabriquer : un texte à
  // copier dans une IA qui cherche les vidéos sur YouTube, sa réponse à coller ici. Le serveur la contrôle ; rien n'est envoyé dehors.
  // L'habillage d'une soirée se choisit dans la soirée (ChoixHabillage.svelte).
  // 1.52 : « Essayer dans une soirée test » : l'habillage reste « à l'essai » jusqu'à ce qu'on le garde (EssaiHabillage.svelte).
  import { pave } from '$lib/pave.svelte.js'
  import { onMount, tick } from 'svelte'
  import { api } from './api.js'
  import { copier as copierTexte, lireFichier } from './copier.js'
  import ApercuHabillage from './ApercuHabillage.svelte'
  import ModesHabillage from './ModesHabillage.svelte'
  import VisiteHabillage from './VisiteHabillage.svelte'
  import BoutonMaintenu from './components/BoutonMaintenu.svelte'
  import Repliable from './components/Repliable.svelte'
  import { Button } from './components/ui/button/index.js'
  let { onchange = () => {} } = $props()

  const GROUPES = [['themes', 'Thèmes personnels'], ['perso', 'Les tiens']], du = (h) => (h.groupe === 'coeurs' ? 'themes' : h.groupe)
  let tous = $state.raw([]), lieux = $state.raw([]), pret = $state(false), erreur = $state('')
  let vu = $state.raw(null)                 // l'habillage montré en grand
  let demande = $state(''), depart = $state(''), texte = $state(''), occupe = $state(false)
  let resultat = $state.raw(null)           // { ok, erreurs, donnees, correction }
  const montrer = (h) => { vu = h; document.querySelector('[data-habillages]')?.scrollIntoView({ block: 'start' }) }
  const colle = $derived(resultat?.ok ? { id: 'apercu', nom: resultat.donnees.nom, donnees: resultat.donnees } : null)
  let dit = $state(''), zone = $state(null), aCopier = $state('')

  async function lire() {
    try { const r = await api.get('/api/habillages?donnees=1'); tous = r.habillages; lieux = r.lieux; pret = true } catch (x) { erreur = x.message }
  }
  onMount(lire)
  const essayer = () => faire(async () => { const r = await api.post('/api/habillages/essayer', { texte }); location.hash = `#/soiree/${r.soiree}` })
  const fichier = (e) => faire(async () => { const t = await lireFichier(e); if (t !== null) { texte = t; resultat = null } })

  async function copier(contenu) { aCopier = ''; dit = await copierTexte(contenu, async (t) => { aCopier = t; await tick(); return zone }) }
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
  const ouvert = pave()
</script>

<section {@attach ouvert} class="mt-4 rounded-2xl border bg-card p-5" aria-label="Habillages de la télé" data-habillages>
  <h2 class="text-intertitre font-semibold">Habillages de la télé</h2>
  <p class="mt-1 text-secondaire text-muted-foreground">L'allure de tous les écrans de la télé. Elle se choisit pour chaque soirée, au-dessus des images de l'évènement. Ici, « Voir animé » joue tous les écrans d'un habillage, et tu en ajoutes.</p>

  {#if vu}
    <div class="mt-3 grid gap-2 rounded-xl border p-3" data-habillage-vu>
      <VisiteHabillage habillage={vu} />
      <div class="flex flex-wrap items-center gap-2">
        <p class="mr-auto min-w-0 text-secondaire"><span class="font-medium">{vu.nom}</span> <span class="text-muted-foreground">{vu.description}{vu.ia ? ` Fait par ${vu.ia}.` : ''}</span></p>
        <Button variant="outline" size="sm" onclick={() => (vu = null)}>Fermer</Button>
      </div>
    </div>
  {/if}

  <Repliable class="mt-3" titre="Voir les habillages" nombre={tous.length} {pret}>
    {#each GROUPES as [cle, titre] (cle)}{@const ceux = tous.filter((h) => du(h) === cle)}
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
              {#if h.ia}<p class="text-petit text-muted-foreground" data-ia>Fait par {h.ia}.</p>{/if}
              {#if h.essai}<p class="text-petit text-muted-foreground">À l'essai.</p>{/if}
              {#if h.prise && cle === 'perso'}<p class="text-petit text-muted-foreground">Une soirée à venir s'en sert.</p>{/if}
              <Button variant="outline" size="sm" onclick={() => montrer(h)} aria-label={`Voir « ${h.nom} » animé`}>Voir animé</Button>
            </li>
          {/each}
        </ul>
      {/if}
    {/each}
    <div class="px-2"><ModesHabillage {lieux} {tous} nom={(h) => `Voir « ${h.nom} » animé`} onprendre={montrer} /></div>
  </Repliable>

  <h3 class="mt-5 font-medium">Ajouter un habillage avec une IA</h3>
  <ol class="mt-2 grid gap-4">
    <li class="grid gap-2">
      <p class="text-secondaire">1. Dis ce que tu veux, puis copie le texte dans une IA qui cherche sur le web. Elle trouve les vidéos sur YouTube et rend l'habillage.</p>
      <p class="text-petit text-muted-foreground" data-quelle-ia>Prends une IA qui cherche sur le web et peut ouvrir les vidéos : les couleurs viennent de ce qu'elle voit. Si elle dit qu'elle n'a pas vu d'image, donne-lui quatre ou cinq captures d'écran dans la conversation. Sans recherche web, elle s'arrête : c'est voulu.</p>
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
      <div class="flex flex-wrap items-center gap-2"><Button variant={resultat?.ok ? 'outline' : 'default'} disabled={occupe || !texte.trim()} onclick={verifier} data-verifier>Vérifier</Button>
        <label class="choix">Choisir un fichier<input type="file" class="sr-only" accept=".json,.txt,.md,application/json,text/plain" onchange={fichier} data-fichier-habillage /></label></div>
      {#if resultat?.ok}
        <div class="grid gap-2 rounded-xl border p-3" data-controle="bon">
          <VisiteHabillage habillage={colle} />
          <p class="text-secondaire"><span class="font-medium">{resultat.donnees.nom}</span> <span class="text-muted-foreground">{resultat.donnees.description}</span></p>
          <p class="text-petit text-muted-foreground" data-ia>{resultat.ia ? `Fait par ${resultat.ia}.` : "L'IA n'a pas écrit son nom dans le fichier."}</p>
          {#if resultat.donnees.sources.length}<p class="text-petit text-muted-foreground">Vidéos données par l'IA, à vérifier : {#each resultat.donnees.sources as l, i (i)}<a class="mr-2 underline" href={l} target="_blank" rel="noopener noreferrer">vidéo {i + 1}</a>{/each}</p>{/if}
          <div class="flex flex-wrap gap-2"><Button disabled={occupe} onclick={essayer} data-essayer>Essayer dans une soirée test</Button><Button variant="outline" disabled={occupe} onclick={garder} data-garder>Garder sans essayer</Button></div>
          <p class="text-petit text-muted-foreground">La soirée test copie ta dernière soirée. À la fin, tu gardes l'habillage ou tu demandes des changements.</p>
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

<style>
  .choix { display: inline-flex; min-height: 2.75rem; cursor: pointer; align-items: center; border: 1px solid var(--primary); border-radius: 0.5rem; padding: 0 1rem; }
  .choix:focus-within { outline: 2px solid var(--ring); outline-offset: 2px; }
</style>
