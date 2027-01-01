<script>
  // 1.51, à part depuis la 1.82 (Habillage › Les décors › Ajouter avec une IA) : un texte à copier dans une IA qui cherche les vidéos sur
  // YouTube, sa réponse à coller ici. Le serveur la contrôle ; rien n'est envoyé dehors.
  // 1.52 : « Essayer dans une soirée test » : l'habillage reste « à l'essai » jusqu'à ce qu'on le garde (EssaiHabillage.svelte).
  import { tick } from 'svelte'
  import { api } from '../api.js'
  import { copier as copierTexte, lireFichier } from '../copier.js'
  import VisiteHabillage from '../VisiteHabillage.svelte'
  import { Button } from '../components/ui/button/index.js'
  let { tous = [], ongarde = async () => {} } = $props()

  let erreur = $state(''), demande = $state(''), depart = $state(''), texte = $state(''), occupe = $state(false)
  let resultat = $state.raw(null)           // { ok, erreurs, donnees, correction }
  const colle = $derived(resultat?.ok ? { id: 'apercu', nom: resultat.donnees.nom, donnees: resultat.donnees } : null)
  let dit = $state(''), zone = $state(null), aCopier = $state('')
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
    texte = ''; resultat = null; dit = `« ${r.nom} » est gardé : choisis-le dans une soirée.`; await ongarde(r.id)
  })
</script>

<section class="rounded-2xl border bg-card p-5" aria-label="Ajouter un habillage avec une IA" data-habillages>
  <h2 class="text-intertitre font-semibold">Ajouter un habillage avec une IA</h2>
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
