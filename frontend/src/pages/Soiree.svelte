<script>
  import Repliable from '$lib/components/Repliable.svelte'
  // L'écran de travail de l'hôte : préparer la soirée, l'ouvrir, suivre qui a envoyé, dévoiler.
  // Aucune note ni aucun classement n'y apparaît avant le dévoilement : l'hôte note lui aussi.
  import { onMount, onDestroy } from 'svelte'
  import { api } from '$lib/api.js'
  import { drapeau, EMISSIONS, titreEvenement, normaliser } from '$lib/pays.js'
  import { Button } from '$lib/components/ui/button/index.js'
  import Accueil from './Accueil.svelte'
  import Devoilement from './Devoilement.svelte'
  import Images from './Images.svelte'
  import FilmOuverture from './FilmOuverture.svelte'
  import Fiche from './Fiche.svelte'
  import Grille from './Grille.svelte'
  import Pencil from '@lucide/svelte/icons/pencil'
  import PromptListe from './PromptListe.svelte'
  import ModifierSoiree from './ModifierSoiree.svelte'
  import Lancement from './Lancement.svelte'
  import AlerteDrapeaux from './AlerteDrapeaux.svelte'
  import Ouverture from '$lib/Ouverture.svelte'
  import Telecommande from './Telecommande.svelte'
  import Tv from '@lucide/svelte/icons/tv'
  let { ondeconnecte } = $props()

  let soirees = $state(null)      // toutes, la plus récente d'abord
  let s = $state(null)            // la soirée ouverte à l'écran (celle qu'on a choisie dans la liste)
  let choisie = $state(null)      // son numéro ; gardé le temps de la session pour y revenir après la notation
  let creation = $state(false)    // le formulaire « Nouvelle soirée » est déplié
  let premiere = true
  const CLE = 'douze-points:soiree'
  try { choisie = Number(sessionStorage.getItem(CLE)) || null } catch { /* stockage fermé */ }
  // 1.5 : adresse d'une soirée (« #/soiree/<id> », lien envoyé à carnet) : elle s'ouvre directement
  const demandee = Number((location.hash.match(/^#\/soiree\/(\d+)/) || [])[1]) || null
  if (demandee) choisie = demandee
  let invites = $state([])
  let concours = $state([])       // la liste réglée dans Réglages
  let erreur = $state('')
  let accueil = $state(false)
  let lancement = $state('')      // '' | 'eteint' (le 12 gris et le bouton) | 'projecteurs' (l'animation)
  let rejouer = $state(null)      // id d'une soirée dont on (re)joue le dévoilement
  let forcer = $state(null)       // aperçu de ce que « forcer » ferait
  let aPapier = $state(null)      // 1.17 : invité à passer en grille papier alors que son téléphone tient son prénom
  let modifier = $state(false)    // 1.18 : le panneau « Modifier la soirée » est ouvert
  let fiche = $state(null)        // id d'une soirée dont on lit la fiche
  let telecommande = $state(false) // 1.20 : la télécommande de l'écran télé est ouverte
  let aSupprimer = $state(null)   // soirée dont la suppression attend une confirmation
  let grille = $state(false)      // 1.3 : la grille papier à imprimer est à l'écran
  let aSaisir = $state(null)      // 1.3 : invité dont on va recopier la grille (confirmation si son téléphone le tient)
  let edition = $state(null)      // 1.3 : chanson dont on corrige le libellé, soirée ouverte
  const mode = 'auto'          // 1.0 : jury puis public s'il y a les deux, sinon tout le monde ensemble
  let collage = $state('')
  let prenom = $state('')
  let propositions = $state([])   // personnes de carnet qui correspondent à ce qui est tapé
  let attente

  // En tapant : carnet propose les personnes dont le prénom ou le nom commence ainsi (si carnet est relié).
  function taper() {
    clearTimeout(attente)
    const saisie = prenom.trim()
    if (saisie.length < 2) { propositions = []; return }
    attente = setTimeout(async () => {
      try {
        const r = await api.get('/api/carnet/personnes?q=' + encodeURIComponent(saisie))
        if (prenom.trim() === saisie) propositions = r.personnes
      } catch { propositions = [] }      // carnet muet : on ajoute à la main, sans message
    }, 200)
  }
  async function choisir(personne) {
    await essayer(async () => {
      const { id } = await api.post('/api/invites', { carnet_id: personne.carnet_id })
      await api.post(`/api/soirees/${s.id}/attendus/${id}`)       // 1.17 : ajoute, ne remplace jamais la liste
      prenom = ''; propositions = []
      await lire()
    })
  }
  let nouvelle = $state({ concours: 'Eurovision', annee: new Date().getFullYear(), emission: 'finale', ville: '' })
  // Le titre se fabrique tout seul (concours, ville, année, émission) tant que l'hôte n'écrit pas le sien.
  let titreEcrit = $state(null)
  let titre = $derived(titreEcrit ?? titreEvenement(nouvelle))
  let minuterie

  async function essayer(action) {
    erreur = ''
    try { return await action() } catch (e) {
      if (e.statut === 401) ondeconnecte()
      else erreur = e.message
    }
  }

  async function lire() {
    await essayer(async () => {
      soirees = await api.get('/api/soirees')
      const actives = soirees.filter((x) => x.etat !== 'archivee')
      if (choisie && !actives.some((x) => x.id === choisie)) choisie = null
      // À l'arrivée, s'il n'y a qu'une soirée en préparation ou en cours, on y va tout droit
      if (!choisie && premiere && actives.length === 1) choisie = actives[0].id
      premiere = false
      try { choisie ? sessionStorage.setItem(CLE, choisie) : sessionStorage.removeItem(CLE) } catch { /* stockage fermé */ }
      s = choisie ? await api.get('/api/soirees/' + choisie) : null
      if (s) s.chansons = s.chansons.map(normaliser)
      if (s?.etat === 'brouillon') invites = await api.get('/api/invites')
      if (!s) {
        concours = (await api.get('/api/concours')).filter((c) => c.actif).map((c) => c.nom)
        if (!concours.includes(nouvelle.concours)) nouvelle.concours = concours[0]
      }
    })
  }

  onMount(async () => {
    await lire()
    // Pendant la soirée : relire l'état toutes les 3 secondes (qui est arrivé, qui a envoyé)
    minuterie = setInterval(() => { if (s?.etat === 'ouverte' && !rejouer && !document.hidden) lire() }, 3000)
  })
  onDestroy(() => clearInterval(minuterie))

  const creer = (e) => { e.preventDefault(); essayer(async () => {
    choisie = (await api.post('/api/soirees', { ...nouvelle, nom: titre })).id      // créée, elle s'ouvre à l'écran
    titreEcrit = null; creation = false
    await lire()
  }) }
  const ouvrirSoiree = (id) => { choisie = id; erreur = ''; lire() }
  const toutes = () => { choisie = null; s = null; forcer = null; aSupprimer = null; modifier = false; lire() }
  const coller = () => essayer(async () => { await api.put(`/api/soirees/${s.id}/chansons`, { texte: collage }); collage = ''; await lire() })
  const attendus = () => new Set(s.participants.map((p) => p.prenom))
  // 1.13.1 : la pastille change tout de suite (avant : un aller-retour puis la relecture complète de la soirée, des
  // invités et de la liste des soirées à chaque toucher, très lent sur le NAS). Les envois partent l'un après l'autre,
  // dans l'ordre des touchers ; la réponse du serveur remplace la liste. En cas d'erreur, on relit tout.
  let fileAttendus = Promise.resolve()
  function basculer(invite) {
    const present = attendus().has(invite.prenom)
    s.participants = present
      ? s.participants.filter((p) => p.prenom !== invite.prenom)
      : [...s.participants, { id: -invite.id, prenom: invite.prenom, jury: invite.jury, etat: 'attendu', pris: false, notees: 0 }]
    const voulus = invites.filter((i) => i.actif && attendus().has(i.prenom)).map((i) => i.id)
    const soiree = s.id
    fileAttendus = fileAttendus.then(async () => {
      try {
        const r = await api.put(`/api/soirees/${soiree}/attendus`, { invites: voulus })
        if (s?.id === soiree && r?.participants) s.participants = r.participants
      } catch (e) {
        if (e.statut === 401) ondeconnecte()
        else { erreur = e.message; await lire() }
      }
    })
  }
  async function ajouter(e) {
    e.preventDefault()
    await essayer(async () => {
      const { id } = await api.post('/api/invites', { prenom })
      await api.post(`/api/soirees/${s.id}/attendus/${id}`)       // 1.17 : ajoute, ne remplace jamais la liste
      prenom = ''; propositions = []
      await lire()
    })
  }
  // 1.20 : quand un écran télé est allumé (PC recopié sur la télé), c'est lui qui joue l'écran : « Démarrer »,
  // « Écran d'accueil », « Dévoiler » et « Reprendre le dévoilement » l'envoient à la télé et ouvrent la télécommande
  // (choix de Julien, 06/12/2026 : pas de son en double entre le téléphone et le PC). Sans écran télé : comme avant.
  async function teleAllumee() {
    try { return (await api.get('/api/tele')).connecte } catch { return false }
  }
  const versLaTele = async (corps, sinon) => {
    if (!(await teleAllumee())) { sinon(); return }
    await essayer(async () => { await api.post('/api/tele', { soiree_id: s.id, ...corps }); telecommande = true })
  }
  const ouvrirLancement = () => versLaTele({ action: 'rejouer' }, () => (lancement = 'eteint'))
  const ouvrirAccueil = () => versLaTele({ action: 'afficher', ecran: 'accueil' }, () => (accueil = true))
  const reprendreDevoilement = () => versLaTele({ action: 'afficher', ecran: 'devoilement' }, () => (rejouer = s.id))

  // Démarrer la soirée : elle s'ouvre aux invités, les projecteurs s'allument, puis vient l'écran d'accueil.
  const demarrer = () => essayer(async () => {
    // rejoué depuis l'écran d'accueil d'une soirée déjà démarrée : seulement l'animation
    await fileAttendus          // 1.13.1 : les invités touchés juste avant sont bien enregistrés
    if (s.etat === 'brouillon') await api.post(`/api/soirees/${s.id}/ouvrir`)
    lancement = 'projecteurs'
    await lire()
  })
  const enCours = (id) => essayer(async () => { await api.post(`/api/soirees/${s.id}/chanson-en-cours`, { chanson_id: id }); await lire() })
  const liberer = (p) => essayer(async () => { await api.post(`/api/soirees/${s.id}/liberer`, { participation_id: p.id }); await lire() })
  // 1.3 : recopier la grille papier d'un invité. L'onglet s'ouvre tout de suite (sinon Safari le bloque après l'attente),
  // puis reçoit l'écran de notation au nom de l'invité.
  // 1.17 : grille papier. Marqué : son prénom n'est plus proposé aux téléphones, celui qui le tenait perd la main
  // (notes gardées) ; il compte comme arrivé sur l'écran du QR code ; l'hôte recopie sa grille avec « Saisir sa grille ».
  async function marquerPapier(p, oui = true) {
    aPapier = null
    await essayer(async () => { await api.post(`/api/soirees/${s.id}/papier`, { participation_id: p.id, papier: oui }) })
    await lire()
  }
  const papiersARecopier = $derived(s?.participants?.filter((p) => p.papier && p.etat !== 'envoye' && p.etat !== 'ecarte') ?? [])
  async function saisir(p) {
    aSaisir = null
    const onglet = window.open('', '_blank')
    const lien = await essayer(async () => (await api.post(`/api/soirees/${s.id}/saisie`, { participation_id: p.id })).lien)
    if (lien && onglet) onglet.location = lien
    else if (lien) location.href = lien
    else onglet?.close()
    await lire()
  }
  const corriger = (e) => { e.preventDefault(); essayer(async () => {
    await api.put(`/api/chansons/${edition.id}`, { pays: edition.pays, artiste: edition.artiste, titre: edition.titre })
    edition = null
    await lire()
  }) }
  const voirForcer = () => essayer(async () => { forcer = await api.get(`/api/soirees/${s.id}/forcer`) })
  const devoiler = (force) => essayer(async () => {
    if (await teleAllumee()) {                     // 1.20 : la télé prend le relais, le téléphone devient télécommande
      await api.post('/api/tele', { action: 'devoiler', soiree_id: s.id, forcer: force, mode })
      forcer = null
      telecommande = true
    } else {
      await api.post(`/api/soirees/${s.id}/devoiler`, { forcer: force, mode })
      forcer = null
      rejouer = s.id
    }
    await lire()
  })
  const supprimer = () => essayer(async () => {
    const r = await fetch('/api/soirees/' + aSupprimer.id, { method: 'DELETE', credentials: 'same-origin',
      headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ confirmation: true }) })
    if (!r.ok) throw new Error((await r.json().catch(() => null))?.detail || "La soirée n'a pas pu être supprimée.")
    if (aSupprimer.id === choisie) choisie = null
    aSupprimer = null
    await lire()
  })
  const archiver = () => essayer(async () => { await api.post(`/api/soirees/${s.id}/archiver`); choisie = null; await lire() })
  const ETATS = { brouillon: 'En préparation', ouverte: 'En cours', devoilement: 'Dévoilement en cours', devoilee: 'Dévoilée' }
  let actives = $derived((soirees || []).filter((x) => x.etat !== 'archivee'))

  const libelle = { attendu: 'Pas arrivé', en_cours: 'Note', envoye: 'Envoyé', ecarte: 'Écarté' }
  // « Jury puis public » n'est proposé que s'il y a au moins un membre du jury et un du public (Réglages › Invités)
  let avecJury = $derived(!!s && s.participants.some((p) => p.jury) && s.participants.some((p) => !p.jury))
  let envoyes = $derived(s ? s.participants.filter((p) => p.etat === 'envoye').length : 0)
  let passees = $derived((soirees || []).filter((x) => x.etat === 'archivee'))
</script>

<!-- formulaire d'ajout d'un invité (prénom tapé, ou personne de carnet) : avant la soirée et, depuis la 1.17, pendant -->
{#snippet formulaireAjout()}
  <form class="mt-2 flex gap-2" onsubmit={ajouter}>
    <input class="saisie flex-1" bind:value={prenom} oninput={taper} placeholder="Prénom ou nom" maxlength="40" aria-label="Prénom d'un nouvel invité" autocomplete="off" required />
    <Button type="submit" variant="outline">Ajouter</Button>
  </form>
  {#if propositions.length}
    <ul class="mt-2 grid gap-1" aria-label="Personnes de carnet">
      {#each propositions as p (p.carnet_id)}
        <li><button class="ligne border" onclick={() => choisir(p)}>{p.nom}</button></li>
      {/each}
    </ul>
  {/if}
{/snippet}

{#if telecommande && s}
  <Telecommande soiree={s} {mode} onferme={() => { telecommande = false; lire() }} />
{:else if rejouer}
  <Devoilement soiree={rejouer} onferme={() => { rejouer = null; lire() }} />
{:else if fiche}
  <Fiche soiree={fiche} onferme={() => (fiche = null)} />
{:else if grille && s}
  <Grille soiree={s} onferme={() => (grille = false)} />
{:else if lancement === 'eteint' && s}
  <Lancement soiree={s} ondemarre={demarrer} onferme={() => { lancement = ''; erreur = '' }} {erreur} />
{:else if lancement === 'projecteurs'}
  <Ouverture toujours onfin={() => { lancement = ''; accueil = true }} />
{:else if accueil && s}
  <Accueil soiree={s} onferme={() => (accueil = false)} onrejouer={() => { accueil = false; lancement = 'eteint' }} />
{:else}
  <header class="mb-5">
    {#if s}<button class="mb-1 text-sm text-muted-foreground underline" onclick={toutes}>Toutes les soirées</button>{/if}
    <div class="flex items-start gap-2">
      <h1 class="titre">{s ? s.nom : 'Soirées'}</h1>
      {#if s && s.etat !== 'archivee'}
        <!-- 1.18 : corriger un oubli sans recréer la soirée -->
        <button class="mt-1 grid size-9 shrink-0 place-items-center rounded-lg text-muted-foreground hover:text-foreground"
                aria-label="Modifier la soirée" aria-expanded={modifier} onclick={() => (modifier = !modifier)}><Pencil class="size-5" aria-hidden="true" /></button>
      {/if}
    </div>
    {#if s}<p class="mt-1 text-sm text-muted-foreground">{s.concours}{s.ville ? ` ${s.ville}` : ''} {s.annee}, {EMISSIONS[s.emission].toLowerCase()}</p>{/if}
  </header>
  {#if s && modifier}
    {#key s.id}<ModifierSoiree soiree={s} onferme={() => (modifier = false)} onchange={lire} />{/key}
  {/if}

  {#if erreur}<p class="mb-4 rounded-xl border border-destructive/60 px-4 py-2 text-sm" role="alert">{erreur}</p>{/if}

  {#if soirees === null}
    <p class="text-sm text-muted-foreground">Lecture…</p>

  {:else if !s}
    {#if actives.length}
      <Repliable class="mb-4" titre="Soirées en cours" nombre={actives.length}>
      <ul class="grid gap-3 p-2 sm:grid-cols-2" aria-label="Soirées">
        {#each actives as x (x.id)}
          <li><button class="carte" onclick={() => ouvrirSoiree(x.id)}>
            <span class="text-lg font-semibold">{x.nom}</span>
            <span class="text-sm text-muted-foreground">{x.concours} {x.annee}, {EMISSIONS[x.emission].toLowerCase()}</span>
            <span class="mt-2 text-sm {x.etat === 'brouillon' ? 'text-muted-foreground' : 'text-primary'}">{ETATS[x.etat]}</span>
          </button></li>
        {/each}
      </ul>
      </Repliable>
      {#if !creation}<Button onclick={() => (creation = true)}>Nouvelle soirée</Button>{/if}
    {/if}
    {#if creation || !actives.length}
    <form class="grid max-w-md gap-4 rounded-2xl border bg-card p-5" onsubmit={creer}>
      <h2 class="text-lg font-semibold">Nouvelle soirée</h2>
      <label class="champ">Concours
        <select bind:value={nouvelle.concours}>{#each concours as c}<option>{c}</option>{/each}</select>
        <span class="text-xs text-muted-foreground">Un autre concours ? Ajoute-le dans les Réglages.</span>
      </label>
      <div class="grid grid-cols-2 gap-3">
        <label class="champ">Année<input type="number" bind:value={nouvelle.annee} min="1956" max="2100" required /></label>
        <label class="champ">Émission
          <select bind:value={nouvelle.emission}>
            {#each Object.entries(EMISSIONS) as [cle, nom]}<option value={cle}>{nom}</option>{/each}
          </select>
        </label>
      </div>
      <label class="champ">Ville où le concours est organisé
        <input bind:value={nouvelle.ville} maxlength="60" placeholder="Burgas" />
      </label>
      <label class="champ">Titre de l'évènement
        <input value={titre} oninput={(e) => (titreEcrit = e.currentTarget.value)} required maxlength="80" />
        <span class="text-xs text-muted-foreground">
          {#if titreEcrit === null}Fabriqué d'après le concours, la ville, l'année et l'émission. Tu peux l'écrire autrement.
          {:else}<button type="button" class="underline" onclick={() => (titreEcrit = null)}>Revenir au titre fabriqué</button>{/if}
        </span>
      </label>
      <div class="flex gap-2">
        <Button type="submit" size="lg">Créer la soirée</Button>
        {#if actives.length}<Button type="button" variant="outline" size="lg" onclick={() => (creation = false)}>Annuler</Button>{/if}
      </div>
    </form>
    {/if}

  {:else if s.etat === 'brouillon'}
    <div class="grid gap-4 lg:grid-cols-2">
      <section class="rounded-2xl border bg-card p-5">
        <h2 class="text-lg font-semibold">Chansons <span class="font-normal text-muted-foreground">{s.chansons.length || ''}</span></h2>
        {#if s.chansons.length}
          <Repliable class="mt-3" titre="Chansons enregistrées" nombre={s.chansons.length}>
          <ol class="grid gap-1 p-2 text-sm">
            {#each s.chansons as c (c.id)}
              <li class="flex gap-2"><span class="w-6 text-right text-muted-foreground">{c.ordre}</span>
                <span>{drapeau(c.pays, c.code_pays)} {c.pays}</span>
                <span class="truncate text-muted-foreground">{c.artiste}{c.titre ? ', ' + c.titre : ''}</span>
                {#if c.hors_points}<span class="ml-auto shrink-0 text-xs text-muted-foreground" title="Réglages › Notre pays">Notre pays, sans points</span>{/if}</li>
            {/each}
          </ol>
          </Repliable>
        {/if}
        <!-- 1.13 : le « ? » propose un prompt pour obtenir la liste avec une IA (vrais votes compris si le concours est passé) -->
        <div class="mt-4">
          <PromptListe titre={s.nom} emission={s.emission}><span class="text-sm font-medium" id="intitule-collage">{s.chansons.length ? 'Remplacer la liste' : 'Coller la liste, dans l\'ordre de passage'}</span></PromptListe>
        </div>
        <textarea class="saisie mt-1 w-full" bind:value={collage} rows="5" aria-labelledby="intitule-collage" placeholder={'Une chanson par ligne :\n1;France;Artiste;Titre;Jury;Public;Rang\n2;Suède;Artiste;Titre;;;'}></textarea>
        <p class="mt-1 text-xs text-muted-foreground">Ordre de passage (facultatif : sinon l'ordre des lignes), pays, artiste et titre, séparés par un point-virgule ou une tabulation ; puis, si le concours a déjà eu lieu, points du jury, du public et rang final.</p>
        <Button class="mt-3" variant="outline" onclick={coller} disabled={!collage.trim()}>Enregistrer la liste</Button>
      </section>

      <section class="rounded-2xl border bg-card p-5">
        <h2 class="text-lg font-semibold">Invités attendus <span class="font-normal text-muted-foreground">{s.participants.length || ''}</span></h2>
        <ul class="mt-3 flex flex-wrap gap-2">
          {#each invites.filter((i) => i.actif) as i (i.id)}
            <li><button class="pastille" aria-pressed={attendus().has(i.prenom)} onclick={() => basculer(i)}>{i.prenom}</button></li>
          {/each}
        </ul>
        {@render formulaireAjout()}
        <p class="mt-2 text-xs text-muted-foreground">Tu notes aussi : ajoute ton prénom.</p>
        {#if s.participants.length}
          <!-- 1.17 : qui note sur une grille papier (son prénom ne sera pas proposé aux téléphones) -->
          <p class="mt-4 text-sm font-medium" id="intitule-papier">Grille papier</p>
          <ul class="mt-1 flex flex-wrap gap-2" aria-labelledby="intitule-papier">
            {#each s.participants as p (p.id)}
              <li><button class="pastille" aria-pressed={p.papier} onclick={() => marquerPapier(p, !p.papier)}
                          title="Note sur une grille papier : tu recopieras sa grille">{p.prenom}</button></li>
            {/each}
          </ul>
        {/if}
      </section>
    </div>

    <AlerteDrapeaux chansons={s.chansons} onchange={lire} />
    <Images soiree={s} onchange={lire} />
    <FilmOuverture soiree={s} />

    <section class="mt-4 flex flex-wrap items-center gap-3 rounded-2xl border bg-card p-5">
      <div class="mr-auto">
        <h2 class="text-lg font-semibold">Prêt ?</h2>
        <p class="text-sm text-muted-foreground">Le lien des invités existe déjà : tu peux l'envoyer avant de démarrer. Tu pourras encore ajouter quelqu'un jusqu'au dévoilement.</p>
      </div>
      <Button variant="outline" onclick={() => (grille = true)} disabled={!s.chansons.length}>Grille papier</Button>
      <Button variant="outline" onclick={ouvrirAccueil}>Écran d'accueil</Button>
      <Button variant="outline" onclick={() => (telecommande = true)} data-ouvrir-telecommande><Tv class="size-4" aria-hidden="true" /> Télécommande</Button>
      <Button size="lg" onclick={ouvrirLancement} disabled={!s.chansons.length || !s.participants.length}>Démarrer la soirée</Button>
    </section>

  {:else if s.etat === 'ouverte'}
    <section class="rounded-2xl border bg-card p-5">
      <div class="flex flex-wrap items-end gap-4">
        <p class="chiffre text-6xl" aria-label="{envoyes} classements envoyés sur {s.participants.length}">
          {envoyes}<span class="text-3xl text-muted-foreground">/{s.participants.length}</span>
        </p>
        <p class="mr-auto pb-1 text-sm text-muted-foreground">classements envoyés</p>
        <Button variant="outline" onclick={() => (grille = true)}>Grille papier</Button>
        <Button variant="outline" onclick={ouvrirAccueil}>Écran d'accueil</Button>
        <Button variant="outline" onclick={() => (telecommande = true)} data-ouvrir-telecommande><Tv class="size-4" aria-hidden="true" /> Télécommande</Button>
      </div>
      {#if papiersARecopier.length}
        <p class="mt-4 rounded-xl border border-primary/50 px-3 py-2 text-sm" role="status" data-rappel-papier>
          Grille papier à recopier : <strong>{papiersARecopier.map((p) => p.prenom).join(', ')}</strong>
        </p>
      {/if}
      <Repliable class="mt-4" titre="Classements des invités" nombre={s.participants.length}>
      <ul class="grid gap-2 p-2 sm:grid-cols-2">
        {#each s.participants as p (p.id)}
          <li class="flex items-center gap-3 rounded-xl border px-3 py-2">
            <span class="size-2.5 rounded-full {p.etat === 'envoye' ? 'bg-primary' : p.etat === 'en_cours' ? 'bg-foreground/50' : 'border border-muted-foreground'}"></span>
            <span class="font-medium">{p.prenom}</span>
            {#if p.jury}<span class="rounded-full border px-2 text-xs text-muted-foreground">jury</span>{/if}
            {#if p.papier}<span class="rounded-full border border-primary/60 px-2 text-xs text-primary" data-badge-papier>papier</span>{/if}
            <span class="mr-auto text-sm text-muted-foreground">{p.papier && p.etat === 'attendu' ? 'Sur papier' : libelle[p.etat]}{p.etat === 'en_cours' ? ` ${p.notees} / ${s.chansons.length}` : ''}</span>
            {#if p.pris && !p.papier}<button class="text-xs text-muted-foreground underline" onclick={() => liberer(p)} title="Téléphone changé ou mauvais prénom : les notes sont gardées">Libérer</button>{/if}
            {#if p.etat !== 'ecarte' && p.etat !== 'envoye'}
              {#if p.papier}
                <button class="text-xs text-muted-foreground underline" onclick={() => marquerPapier(p, false)} title="Il notera finalement sur son téléphone">Plus de papier</button>
              {:else}
                <button class="text-xs text-muted-foreground underline" onclick={() => (p.pris ? (aPapier = p) : marquerPapier(p))} title="Il note sur une grille papier : son prénom n'est plus proposé aux téléphones">Note sur papier</button>
              {/if}
            {/if}
            {#if p.etat !== 'ecarte'}
              {#if p.papier && p.etat !== 'envoye'}
                <Button size="sm" onclick={() => (p.pris ? (aSaisir = p) : saisir(p))}>Saisir sa grille</Button>
              {:else}
                <button class="text-xs text-muted-foreground underline" onclick={() => (p.pris ? (aSaisir = p) : saisir(p))} title="Recopier sa grille papier à sa place">Saisir sa grille</button>
              {/if}
            {/if}
          </li>
        {/each}
      </ul>
      </Repliable>
      {#if aPapier}
        <div class="mt-3 rounded-xl border border-primary/50 p-4 text-sm" role="alertdialog" aria-label="Grille papier pour {aPapier.prenom}">
          <p class="font-medium">Le téléphone de {aPapier.prenom} tient encore son prénom.</p>
          <p class="mt-1 text-muted-foreground">En passant en grille papier, ce téléphone perd la main (comme « Libérer »). Ses notes déjà faites restent.</p>
          <div class="mt-3 flex gap-2"><Button onclick={() => marquerPapier(aPapier)}>Note sur papier</Button><Button variant="outline" onclick={() => (aPapier = null)}>Annuler</Button></div>
        </div>
      {/if}
      <!-- 1.17 : un invité de plus, jusqu'au dévoilement -->
      <div class="mt-4">
        <p class="text-sm font-medium">Un invité de plus</p>
        {@render formulaireAjout()}
      </div>
      {#if aSaisir}
        <div class="mt-3 rounded-xl border border-primary/50 p-4 text-sm" role="alertdialog" aria-label="Saisir la grille de {aSaisir.prenom}">
          <p class="font-medium">Le téléphone de {aSaisir.prenom} tient encore son prénom.</p>
          <p class="mt-1 text-muted-foreground">En recopiant sa grille papier ici, ce téléphone perd la main (comme « Libérer »). Ses notes déjà faites restent.</p>
          <div class="mt-3 flex gap-2"><Button onclick={() => saisir(aSaisir)}>Saisir sa grille</Button><Button variant="outline" onclick={() => (aSaisir = null)}>Annuler</Button></div>
        </div>
      {/if}

      <div class="mt-5 flex flex-wrap items-center gap-3 border-t pt-4">
        <p class="mr-auto max-w-md text-sm text-muted-foreground">Le dévoilement se joue sur le téléphone de chacun{avecJury ? ' : le jury d\'un coup, puis le public chanson par chanson' : ', chanson par chanson'}. Tu le mènes depuis ton téléphone ; cet écran suit, si tu veux aussi l'afficher.</p>
        {#if s.tous_envoye}
          <Button size="lg" onclick={() => devoiler(false)}>Dévoiler</Button>
        {:else}
          <Button variant="outline" onclick={voirForcer}>Forcer le dévoilement</Button>
        {/if}
      </div>
      {#if forcer}
        <div class="mt-4 rounded-xl border border-primary/50 p-4 text-sm" role="alertdialog" aria-label="Forcer le dévoilement">
          <p class="font-medium">Tout le monde n'a pas envoyé.</p>
          {#each forcer.pris as f}<p class="mt-1">{f.prenom} : son classement du moment sera pris ({f.notees} chansons sur {s.chansons.length}).</p>{/each}
          {#if forcer.ecartes.length}<p class="mt-1">{forcer.ecartes.join(', ')} : rien de noté, ne comptera pas.</p>{/if}
          {#if forcer.papier?.length}<p class="mt-1 font-medium" data-forcer-papier>Grille papier pas recopiée : {forcer.papier.join(', ')}.</p>{/if}
          <p class="mt-1 text-muted-foreground">Ensuite, plus personne ne peut modifier ses notes.</p>
          <div class="mt-3 flex gap-2"><Button onclick={() => devoiler(true)}>Dévoiler quand même</Button><Button variant="outline" onclick={() => (forcer = null)}>Attendre</Button></div>
        </div>
      {/if}
    </section>

    <AlerteDrapeaux chansons={s.chansons} onchange={lire} />
    <Images soiree={s} onchange={lire} />
    <FilmOuverture soiree={s} />

    <section class="mt-4 rounded-2xl border bg-card p-5">
      <h2 class="text-lg font-semibold">Chanson en cours</h2>
      <p class="text-sm text-muted-foreground">Facultatif : touche la chanson qui passe, les téléphones la mettent en avant.</p>
      <Repliable class="mt-3" titre="Chansons de la soirée" nombre={s.chansons.length}>
      <ol class="grid gap-1 p-2 sm:grid-cols-2">
        {#each s.chansons as c (c.id)}
          <li class="flex items-center gap-1"><button class="ligne flex-1" aria-pressed={s.chanson_en_cours === c.id} onclick={() => enCours(s.chanson_en_cours === c.id ? null : c.id)}>
            <span class="w-6 text-right text-muted-foreground">{c.ordre}</span><span>{drapeau(c.pays, c.code_pays)} {c.pays}</span>
            <span class="truncate text-sm text-muted-foreground">{c.artiste}{c.titre ? ', ' + c.titre : ''}</span>
          </button>
          <button class="grid size-9 shrink-0 place-items-center rounded-lg text-muted-foreground hover:text-foreground" aria-label="Corriger le libellé : {c.pays}"
                  onclick={() => (edition = { id: c.id, pays: c.pays, artiste: c.artiste || '', titre: c.titre || '' })}><Pencil class="size-4" aria-hidden="true" /></button></li>
        {/each}
      </ol>
      </Repliable>
      {#if edition}
        <form class="mt-4 grid gap-3 rounded-xl border p-4 sm:grid-cols-3" onsubmit={corriger} aria-label="Corriger le libellé">
          <label class="champ">Pays<input bind:value={edition.pays} maxlength="60" required /></label>
          <label class="champ">Artiste<input bind:value={edition.artiste} maxlength="120" /></label>
          <label class="champ">Titre<input bind:value={edition.titre} maxlength="120" /></label>
          <p class="text-xs text-muted-foreground sm:col-span-3">L'ordre de passage ne change plus une fois la soirée ouverte. Les téléphones voient la correction à leur prochaine lecture.</p>
          <div class="flex gap-2 sm:col-span-3"><Button type="submit">Enregistrer</Button><Button type="button" variant="outline" onclick={() => (edition = null)}>Annuler</Button></div>
        </form>
      {/if}
    </section>

  {:else if s.etat === 'devoilement'}
    <section class="rounded-2xl border bg-card p-5">
      <h2 class="text-lg font-semibold">Le dévoilement est en cours</h2>
      <p class="mt-1 text-sm text-muted-foreground">Les points sont figés. Tourne le téléphone en paysage et recopie l'écran sur la télé, ou pilote l'écran télé du PC avec la télécommande.</p>
      <div class="mt-4 flex flex-wrap gap-2">
        <Button size="lg" onclick={reprendreDevoilement}>Reprendre le dévoilement</Button>
        <Button variant="outline" size="lg" onclick={() => (telecommande = true)} data-ouvrir-telecommande><Tv class="size-4" aria-hidden="true" /> Télécommande</Button>
      </div>
    </section>

  {:else}
    <section class="flex flex-wrap items-center gap-3 rounded-2xl border bg-card p-5">
      <div class="mr-auto">
        <h2 class="text-lg font-semibold">Soirée dévoilée</h2>
        <p class="text-sm text-muted-foreground">Les invités voient les résultats sur leur téléphone. Archiver ferme leur lien et permet de préparer la soirée suivante.</p>
      </div>
      <Button variant="outline" onclick={() => (fiche = s.id)}>Fiche de la soirée</Button>
      <Button variant="outline" onclick={() => (rejouer = s.id)}>Rejouer le dévoilement</Button>
      <Button onclick={archiver}>Archiver</Button>
    </section>
  {/if}

  {#if s && !aSupprimer}
    <p class="mt-6 text-right"><button class="text-sm text-muted-foreground underline" onclick={() => (aSupprimer = s)}>Supprimer cette soirée</button></p>
  {/if}
  {#if aSupprimer}
    <div class="mt-4 rounded-xl border border-destructive/60 p-4 text-sm" role="alertdialog" aria-label="Supprimer la soirée">
      <p class="font-medium">Supprimer « {aSupprimer.nom} » ?</p>
      <p class="mt-1 text-muted-foreground">Ses chansons, ses notes, ses commentaires, ses classements et ses images disparaissent, et le lien des invités ne répond plus. Les invités restent dans la liste. Une copie de la base est gardée dans les sauvegardes.</p>
      <div class="mt-3 flex gap-2"><Button variant="destructive" onclick={supprimer}>Supprimer la soirée</Button><Button variant="outline" onclick={() => (aSupprimer = null)}>Garder</Button></div>
    </div>
  {/if}

  {#if passees.length}
    <section class="mt-8">
      <h2 class="text-lg font-semibold">Soirées passées</h2>
      <Repliable class="mt-3" titre="Soirées terminées" nombre={passees.length}>
      <ul class="grid gap-2 p-2 sm:grid-cols-2">
        {#each passees as p (p.id)}
          <li class="flex flex-wrap items-center gap-2 rounded-xl border bg-card px-4 py-3">
            <span class="mr-auto min-w-0 basis-full sm:basis-auto"><span class="font-medium">{p.nom}</span><br /><span class="text-sm text-muted-foreground">{p.concours} {p.annee}, {EMISSIONS[p.emission].toLowerCase()}</span></span>
            <Button variant="outline" size="sm" onclick={() => (fiche = p.id)} aria-label="Fiche : {p.nom}">Fiche</Button>
            <Button variant="outline" size="sm" onclick={() => (rejouer = p.id)} aria-label="Rejouer : {p.nom}">Rejouer</Button>
            <Button variant="outline" size="sm" onclick={() => (aSupprimer = p)} aria-label="Supprimer : {p.nom}">Supprimer</Button>
          </li>
        {/each}
      </ul>
      </Repliable>
    </section>
  {/if}
{/if}

<style>
  .carte { display: flex; width: 100%; flex-direction: column; align-items: flex-start; gap: 0.1rem; border-radius: 1rem; border: 1px solid var(--border); background: var(--card); padding: 1.1rem 1.25rem; text-align: left; transition: border-color 0.15s; }
  .carte:hover, .carte:focus-visible { border-color: var(--primary); }
</style>
