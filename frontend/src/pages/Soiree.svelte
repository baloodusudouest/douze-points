<script>
  import Drapeau from '$lib/Drapeau.svelte'
  import ChevronLeft from '@lucide/svelte/icons/chevron-left'   // 1.33.1 : retour en vrai bouton (le lien débordait de sa pastille)
  import Repliable from '$lib/components/Repliable.svelte'
  // L'écran de travail de l'hôte : préparer la soirée, l'ouvrir, suivre qui a envoyé, dévoiler.
  // Aucune note ni aucun classement n'y apparaît avant le dévoilement : l'hôte note lui aussi.
  import { onMount, onDestroy } from 'svelte'
  import { api } from '$lib/api.js'
  import { EMISSIONS, titreEvenement, normaliser } from '$lib/pays.js'
  import VillePays from '$lib/VillePays.svelte'
  import LogoVille from '$lib/LogoVille.svelte'
  import { Button } from '$lib/components/ui/button/index.js'
  import Accueil from './Accueil.svelte'
  import Devoilement from './Devoilement.svelte'
  import Images from './Images.svelte'
  import ChoixHabillage from '$lib/ChoixHabillage.svelte'
  import EssaiHabillage from '$lib/EssaiHabillage.svelte'
  import FilmOuverture from './FilmOuverture.svelte'
  import Fiche from './Fiche.svelte'
  import Grille from './Grille.svelte'
  import Pencil from '@lucide/svelte/icons/pencil'
  import Plus from '@lucide/svelte/icons/plus'
  import FileText from '@lucide/svelte/icons/file-text'
  import Play from '@lucide/svelte/icons/play'
  import ClipboardCheck from '@lucide/svelte/icons/clipboard-check'
  import DoorOpen from '@lucide/svelte/icons/door-open'
  import IconesLigne from '$lib/components/IconesLigne.svelte'
  import BoutonMaintenu from '$lib/components/BoutonMaintenu.svelte'
  import Attente from '$lib/components/Attente.svelte'
  import Vide from '$lib/components/Vide.svelte'
  import SaisieVraisVotes from '$lib/SaisieVraisVotes.svelte'
  import { dateCourte } from '$lib/dates.ts'
  import { heureEnClair } from '$lib/billet.js'
  import PromptListe from './PromptListe.svelte'
  import ImportListe from '$lib/ImportListe.svelte'
  import MontrerAppli, { amorcer as amorcerDemo } from '$lib/MontrerAppli.svelte'
  import ParolesSoiree from '$lib/ParolesSoiree.svelte'
  import ModifierSoiree from './ModifierSoiree.svelte'
  import Lancement from './Lancement.svelte'
  import AlerteDrapeaux from './AlerteDrapeaux.svelte'
  import Ouverture from '$lib/Ouverture.svelte'
  import Telecommande from './Telecommande.svelte'
  import Pilote from '$lib/Pilote.svelte'
  import Inviter from './Inviter.svelte'
  import PhotosArrivee from './PhotosArrivee.svelte'
  import Tv from '@lucide/svelte/icons/tv'
  let { ondeconnecte } = $props()

  let soirees = $state(null)      // toutes, la plus récente d'abord
  let s = $state(null)            // la soirée ouverte à l'écran (celle qu'on a choisie dans la liste)
  let choisie = $state(null)      // son numéro ; gardé le temps de la session pour y revenir après la notation
  let creation = $state(false)    // le formulaire « Nouvelle soirée » est déplié
  // 1.49 : une soirée test, copiée d'une vraie : tout marche en vrai, rien ne part ailleurs
  let essai = $state(false)
  let modele = $state(null)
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
  let vraisVotes = $state(null)   // 1.33 : une soirée passée dont on refait les vrais votes (clôturer à nouveau)
  let message = $state('')
  let photosArrivee = $state(false)     // 1.61 : choisir la photo montrée quand chacun entre
  let inviter = $state(false)     // 1.34 : l'écran « Inviter » (message d'invitation et billets) est à l'écran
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
  let nouvelle = $state({ concours: 'Eurovision', annee: new Date().getFullYear(), emission: 'finale', ville: '', pays_hote: '', date: '', heure: '' })
  // Le titre se fabrique tout seul (concours, ville, année, émission) tant que l'hôte n'écrit pas le sien.
  let titreEcrit = $state(null)
  let titre = $derived(titreEcrit ?? titreEvenement(nouvelle))
  // 1.75 : la ville, le pays hôte et la date de l'édition, lus sur GitHub ; ce que l'hôte a tapé ne change jamais. La date d'une édition
  // passée est seulement dite : la soirée, elle, est à venir.
  let jourEdition = $state(null)
  const auto = { ville: '', pays_hote: '', date: '' }
  function preremplir(r, emission) {
    const jour = r.dates[emission === 'unique' ? 'finale' : emission] ?? '', la = nouvelle.ville === auto.ville && nouvelle.pays_hote === auto.pays_hote
    if (la) { nouvelle.ville = auto.ville = r.ville; nouvelle.pays_hote = auto.pays_hote = r.pays_hote }
    const date = jour >= new Date().toLocaleDateString('sv-SE') ? jour : ''
    if (nouvelle.date === auto.date) nouvelle.date = auto.date = date
    jourEdition = jour ? { jour, passee: !date } : null
  }
  $effect(() => {
    const { concours: c, annee, emission } = nouvelle
    if (!soirees || !(creation || !actives.length) || !(annee >= 1956 && annee <= 2100)) return
    let vivant = true
    const attente = setTimeout(() => api.get(`/api/editions/${annee}?${new URLSearchParams({ concours: c })}`)
      .then((r) => { if (vivant) preremplir(r, emission) }).catch(() => {}), 400)
    return () => { vivant = false; clearTimeout(attente) }
  })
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
      const actives = soirees.filter((x) => !estPassee(x))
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

  // 1.82 : « Importer l'habillage » : la soirée est créée, puis son décor se choisit (Habillage) ; plus tard : Cœurs en attendant
  const creer = (e) => { e.preventDefault(); const importer = e.submitter?.value !== 'plus-tard'; essayer(async () => {
    choisie = (await api.post('/api/soirees', { ...nouvelle, nom: titre })).id      // créée, elle s'ouvre à l'écran
    titreEcrit = null; creation = false
    nouvelle.date = ''; nouvelle.heure = ''; auto.date = ''
    try { sessionStorage.setItem(CLE, choisie) } catch { /* stockage fermé */ }
    if (importer) { location.hash = `#/habillage/importer?soiree=${choisie}`; return }
    await lire()
  }) }
  let vraies = $derived((soirees || []).filter((x) => !x.test))
  // 1.75 (demande du propriétaire du 31/12/2026) : tous les écrans et leurs sons sur ce téléphone, pour montrer l'appli à quelqu'un
  let demo = $state.raw(null)
  const montrerAppli = (x) => { amorcerDemo(); demo = { habillage: x?.habillage ?? null, emission: x?.emission ?? 'finale' } }
  let habillageEssai = $state('copie'), habillages = $state.raw([])          // 1.52 : l'allure de la soirée test
  const preparerEssai = () => { habillageEssai = 'copie'; api.get('/api/habillages').then((r) => (habillages = r.habillages)).catch(() => {}); modele = vraies[0]?.id ?? null; creation = false; essai = true }
  const creerEssai = (e) => { e.preventDefault(); essayer(async () => {
    choisie = (await api.post(`/api/soirees/${modele}/test`, habillageEssai === 'copie' ? {} : { habillage: habillageEssai })).id
    essai = false
    await lire()
  }) }
  const ouvrirSoiree = (id) => { choisie = id; erreur = ''; lire() }
  const toutes = () => { choisie = null; s = null; forcer = null; modifier = false; lire() }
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
  // 1.46 : « Dépannage › Le PC est en panne » : l'écran se joue sur cet appareil (l'ancienne régie, gardée jusqu'à une vraie soirée réussie)
  async function jouerIci(quoi) {
    telecommande = false
    await lire()
    if (quoi === 'accueil') { if (s.etat === 'brouillon') lancement = 'eteint'; else accueil = true }
    else if (s.etat === 'devoilement') rejouer = s.id
    else if (s.tous_envoye) await devoilerIci(false)
    else { await voirForcer(); ici = true }
  }
  let ici = $state(false)
  const devoilerIci = (force) => essayer(async () => {
    await api.post(`/api/soirees/${s.id}/devoiler`, { forcer: force, mode })
    forcer = null; ici = false
    rejouer = s.id
    await lire()
  })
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
  // 1.33 : la suppression passe par BoutonMaintenu (appui maintenu, ou « Supprimer » puis « Valider » au toucher) : plus de
  // boîte de confirmation à part. Les chansons, notes, commentaires, classements et images disparaissent ; les invités restent.
  const supprimer = (x) => essayer(async () => {
    const r = await fetch('/api/soirees/' + x.id, { method: 'DELETE', credentials: 'same-origin',
      headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ confirmation: true }) })
    if (!r.ok) throw new Error((await r.json().catch(() => null))?.detail || "La soirée n'a pas pu être supprimée.")
    if (x.id === choisie) choisie = null
    message = `« ${x.nom} » est supprimée.`
    await lire()
  })
  const archiver = () => essayer(async () => { await api.post(`/api/soirees/${s.id}/archiver`); choisie = null; await lire() })
  const ETATS = { brouillon: 'En préparation', ouverte: 'En cours', devoilement: 'Dévoilement en cours', devoilee: 'Dévoilée', archivee: 'Archivée' }
  // « Passées » : archivées, ou dévoilées et clôturées. Une dévoilée pas encore clôturée reste dans la liste principale
  // (et dans « À traiter »).
  const estPassee = (x) => x.etat === 'archivee' || (x.etat === 'devoilee' && !!x.cloturee_le)
  const quand = (x) => {                                            // 1.35 : l'heure, avec ou sans date
    const h = x.heure ? `à ${heureEnClair(x.heure)}` : ''
    if (x.date) return [dateCourte(x.date), h].filter(Boolean).join(' ')
    return h || dateCourte(x.cree_le)
  }
  let actives = $derived((soirees || []).filter((x) => !estPassee(x)))
  const precisions = (x) => x.test && x.etat === 'devoilee' ? 'Terminée' : x.etat === 'devoilee' && x.a_cloturer ? 'Dévoilée, à clôturer' : ETATS[x.etat]

  const libelle = { attendu: 'Pas arrivé', en_cours: 'Note', envoye: 'Envoyé', ecarte: 'Écarté' }
  // « Jury puis public » n'est proposé que s'il y a au moins un membre du jury et un du public (Réglages › Invités)
  let avecJury = $derived(!!s && s.participants.some((p) => p.jury) && s.participants.some((p) => !p.jury))
  let envoyes = $derived(s ? s.participants.filter((p) => p.etat === 'envoye').length : 0)
  let passees = $derived((soirees || []).filter(estPassee))
  const actionsPassee = (p) => [
    { id: 'fiche', nom: `Fiche : ${p.nom}`, court: 'Fiche de la soirée', icone: FileText, onclick: () => (fiche = p.id) },
    { id: 'rejouer', nom: `Rejouer le dévoilement : ${p.nom}`, court: 'Rejouer le dévoilement', icone: Play, onclick: () => (rejouer = p.id) },
    { id: 'votes', nom: `Vrais votes, clôturer à nouveau : ${p.nom}`, court: 'Vrais votes, clôturer à nouveau', icone: ClipboardCheck, onclick: () => (vraisVotes = p) },
    ...(p.etat !== 'archivee' ? [{ id: 'ouvrir', nom: `Ouvrir : ${p.nom}`, court: 'Ouvrir la soirée', icone: DoorOpen, onclick: () => ouvrirSoiree(p.id) }] : []),
    { id: 'supprimer', nom: `Supprimer : ${p.nom}`, supprimer: true, onclick: () => supprimer(p) },
  ]
</script>

{#if demo}<MontrerAppli {...demo} onferme={() => (demo = null)} />{/if}

<!-- formulaire d'ajout d'un invité (prénom tapé, ou personne de carnet) : avant la soirée et, depuis la 1.17, pendant -->
{#snippet formulaireAjout()}
  <form class="mt-2 flex gap-2" onsubmit={ajouter}>
    <input class="saisie flex-1" style="width: 0; min-width: 0" bind:value={prenom} oninput={taper} placeholder="Prénom ou nom" maxlength="40" aria-label="Prénom d'un nouvel invité" autocomplete="off" required />
    <Button type="submit" variant="outline">Ajouter</Button>
  </form>
  {#if propositions.length}
    <ul class="mt-2 grid gap-1" aria-label="Personnes de carnet">
      {#each propositions as p (p.carnet_id)}
        <li><Button variant="outline" class="w-full justify-start" onclick={() => choisir(p)}>{p.nom}</Button></li>
      {/each}
    </ul>
  {/if}
{/snippet}

<!-- 1.46 : la frise des cinq étapes et le bouton de l'étape, les mêmes que sur la télécommande -->
{#snippet frise()}
  <div class="mb-4 grid gap-2">
    {#key s.id}<Pilote soiree={s.id} avant={() => fileAttendus} onchange={lire} onphotos={() => (photosArrivee = true)} />{/key}
    <p class="flex justify-end"><Button variant="outline" onclick={() => (telecommande = true)} data-ouvrir-telecommande><Tv class="size-4" aria-hidden="true" /> Télécommande et dépannage</Button></p>
  </div>
{/snippet}

{#if telecommande && s}
  <Telecommande soiree={s} onlocal={jouerIci} onferme={() => { telecommande = false; lire() }} />
{:else if rejouer}
  <Devoilement soiree={rejouer} onferme={() => { rejouer = null; lire() }} />
{:else if vraisVotes}
  <SaisieVraisVotes soiree={vraisVotes} onferme={() => (vraisVotes = null)} onmaj={lire}
                    onfait={async (phrase) => { message = phrase; vraisVotes = null; await lire() }} />
{:else if fiche}
  <Fiche soiree={fiche} onferme={() => (fiche = null)} />
{:else if inviter && s}
  <Inviter soiree={s} onferme={() => (inviter = false)} />
{:else if photosArrivee && s}
  <PhotosArrivee soiree={s} onferme={() => (photosArrivee = false)} />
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
    {#if s}<Button variant="outline" class="mb-3" onclick={toutes}><ChevronLeft aria-hidden="true" /> Toutes les soirées</Button>{/if}
    <div class="flex items-start gap-2">
      <h1 class="titre mr-auto">{s ? s.nom : 'Soirées'}</h1>
      {#if s && s.etat !== 'archivee'}
        <!-- 1.18 : corriger un oubli sans recréer la soirée -->
        <Button variant="ghost" size="icon" class="shrink-0 text-muted-foreground" aria-label="Modifier la soirée" aria-expanded={modifier}
                onclick={() => (modifier = !modifier)}><Pencil class="size-5" aria-hidden="true" /></Button>
      {:else if !s && soirees !== null && !creation && actives.length}
        <!-- 1.33 : « Nouvelle soirée » dans l'en-tête, pas collée sous la liste -->
        <div class="grid shrink-0 gap-2">
          <Button onclick={() => { essai = false; creation = true }}><Plus class="size-4" aria-hidden="true" /> Nouvelle soirée</Button>
          {#if vraies.length && !essai}<Button variant="outline" onclick={preparerEssai} data-soiree-test>Soirée test</Button>{/if}
        </div>
      {:else if !s && soirees !== null && !actives.length && vraies.length && !essai}
        <Button variant="outline" class="shrink-0" onclick={preparerEssai} data-soiree-test>Soirée test</Button>
      {/if}
    </div>
    {#if s}<p class="mt-1 text-secondaire text-muted-foreground">{precisions(s)} · {quand(s)}</p>{/if}
    {#if s?.test}
      <p class="mt-3 max-w-prose rounded-xl border border-primary/50 px-4 py-2 text-secondaire" role="note" data-bandeau-test><strong>Soirée test.</strong> La télé, le PC, les lumières et les téléphones marchent en vrai. Rien ne part vers carnet, Immich, Gazette ou l'Anneau. Effacée le <span class="whitespace-nowrap">{dateCourte(s.effacee_le)}</span>.</p>
      <div class="mt-3 flex flex-wrap items-center gap-3"><Button variant="outline" onclick={() => montrerAppli(s)} data-montrer-appli>Montrer l'application ici</Button>
        <span class="min-w-0 flex-1 basis-60 text-petit text-muted-foreground">Tous les écrans de la télé et leurs sons, sur cet appareil, avec des invités inventés. La soirée test ne bouge pas.</span></div>
    {/if}
  </header>
  {#if s && modifier}
    {#key s.id}<ModifierSoiree soiree={s} onferme={() => (modifier = false)} onchange={lire} />{/key}
  {/if}

  {#if s?.test}<div class="mb-4"><EssaiHabillage soiree={s} fini={!['brouillon', 'ouverte', 'devoilement'].includes(s.etat)} onnouvelle={(id) => { history.replaceState(null, '', `#/soiree/${id}`); ouvrirSoiree(id) }} /></div>{/if}

  {#if erreur}<p class="mb-4 rounded-xl border border-destructive/60 px-4 py-2 text-secondaire" role="alert">{erreur}</p>{/if}

  {#if soirees === null}
    <Attente forme="liste" nombre={3} libelle="Lecture des soirées…" />

  {:else if !s}
    {#if message}<p class="mb-4 rounded-xl border px-4 py-2 text-secondaire" role="status">{message}</p>{/if}
    {#if actives.length}
      <!-- 1.33 : la liste principale de l'écran n'est pas dans un bloc repliable (format.md), et n'a pas de titre qui
           répéterait celui de l'écran. Sous le titre d'une soirée : son état et sa date. -->
      <ul class="grid gap-3 sm:grid-cols-2" aria-label="Soirées">
        {#each actives as x (x.id)}
          <li><Button variant="outline" class="h-auto w-full flex-col items-start justify-start gap-1 rounded-2xl bg-card p-4 text-left font-normal whitespace-normal hover:bg-card" onclick={() => ouvrirSoiree(x.id)}>
            <span class="text-intertitre font-semibold">{x.nom}{#if x.test}<span class="ml-2 rounded-full border border-primary/60 px-2 align-middle text-petit font-normal text-primary" data-badge-test>test</span>{/if}</span>
            <span class="text-secondaire {x.etat === 'brouillon' ? 'text-muted-foreground' : 'text-app-texte'}">{precisions(x)} · {quand(x)}</span>
          </Button></li>
        {/each}
      </ul>
    {/if}
    {#if essai}
    <form class="mt-4 grid gap-4 rounded-2xl border bg-card p-5" onsubmit={creerEssai} data-form-test>
      <h2 class="text-intertitre font-semibold">Soirée test</h2>
      <label class="champ">Copier la soirée
        <select bind:value={modele}>{#each vraies as x (x.id)}<option value={x.id}>{x.nom}</option>{/each}</select>
      </label>
      <label class="champ">Habillage de la télé
        <select bind:value={habillageEssai} data-habillage-essai><option value="copie">Celui de la soirée copiée</option>{#each habillages as h (h.id)}<option value={h.id}>{h.nom}</option>{/each}</select>
      </label>
      <p class="text-secondaire text-muted-foreground">Elle reprend les pays, les images, les invités et la vidéo de l'ouverture, sans aucun vote. La télé, le PC et les lumières marchent en vrai ; rien ne part vers carnet, Immich, Gazette ou l'Anneau. Elle s'efface seule sept jours après son dernier usage.</p>
      <div class="flex gap-2">
        <Button type="submit" size="lg" disabled={!modele}>Créer la soirée test</Button>
        <Button type="button" variant="outline" size="lg" onclick={() => (essai = false)}>Annuler</Button>
      </div>
      <p class="border-t pt-4 text-secondaire text-muted-foreground">Seulement montrer l'appli à quelqu'un ? Tous les écrans et leurs sons se jouent ici, sans créer de soirée.</p>
      <div><Button type="button" variant="outline" onclick={() => montrerAppli(null)} data-montrer-appli>Montrer l'application ici</Button></div>
    </form>
    {:else if creation || !actives.length}
    <!-- 1.72 : aussi large que « Passées » ; sur PC, deux colonnes -->
    <form class="grid items-start gap-4 rounded-2xl border bg-card p-5 lg:grid-cols-2 lg:gap-x-6" onsubmit={creer} data-nouvelle-soiree>
      <h2 class="text-intertitre font-semibold lg:col-span-2">Nouvelle soirée</h2>
      <label class="champ">Concours
        <select bind:value={nouvelle.concours}>{#each concours as c}<option>{c}</option>{/each}</select>
        <span class="text-petit text-muted-foreground">Un autre concours ? Ajoute-le dans les Réglages.</span>
      </label>
      <div class="grid grid-cols-2 gap-3">
        <label class="champ">Année<input type="number" bind:value={nouvelle.annee} min="1956" max="2100" required /></label>
        <label class="champ">Émission
          <select bind:value={nouvelle.emission}>
            {#each Object.entries(EMISSIONS) as [cle, nom]}<option value={cle}>{nom}</option>{/each}
          </select>
        </label>
      </div>
      <div class="grid items-start gap-3 sm:grid-cols-2">
        <VillePays bind:ville={nouvelle.ville} bind:pays={nouvelle.pays_hote} libelle="Ville du concours" exemple="Burgas" />
      </div>
      <!-- 1.35 : date et heure de la soirée, facultatives : reprises dans l'invitation et sur le billet -->
      <div class="grid grid-cols-2 gap-3">
        <label class="champ">Date de la soirée<input type="date" bind:value={nouvelle.date} /></label>
        <label class="champ">Heure<input type="time" bind:value={nouvelle.heure} /></label>
        {#if jourEdition}<p class="col-span-2 text-petit text-muted-foreground" role="status" data-date-edition>{jourEdition.passee ? `Cette émission a eu lieu le ${dateCourte(jourEdition.jour)}.` : `L'émission a lieu le ${dateCourte(jourEdition.jour)}.`}</p>{/if}
      </div>
      <label class="champ">Titre de l'évènement
        <input value={titre} oninput={(e) => (titreEcrit = e.currentTarget.value)} required maxlength="80" />
        <span class="text-petit text-muted-foreground">
          {#if titreEcrit === null}Fabriqué d'après le concours, la ville, l'année et l'émission. Tu peux l'écrire autrement.
          {:else}<Button variant="link" class="h-auto p-0 text-petit" onclick={() => (titreEcrit = null)}>Revenir au titre fabriqué</Button>{/if}
        </span>
      </label>
      <LogoVille ville={nouvelle.ville} pays={nouvelle.pays_hote} concours={nouvelle.concours} annee={nouvelle.annee} />
      <p class="text-secondaire text-muted-foreground lg:col-span-2">Les sons et les vidéos suivent l'émission tout seuls. Il reste à choisir le décor.</p>
      <div class="flex flex-wrap gap-2 lg:col-span-2">
        <Button type="submit" size="lg" value="importer" data-creer="importer">Importer l'habillage</Button>
        <Button type="submit" variant="outline" size="lg" value="plus-tard" class="h-auto min-h-(--hauteur-bouton) py-2 whitespace-normal" data-creer="plus-tard">Créer, et choisir l'habillage plus tard</Button>
        {#if actives.length}<Button type="button" variant="outline" size="lg" onclick={() => (creation = false)}>Annuler</Button>{/if}
      </div>
    </form>
    {/if}

  {:else if s.etat === 'brouillon'}
    {@render frise()}
    <div class="grid gap-4 lg:grid-cols-2">
      <section class="rounded-2xl border bg-card p-5">
        <h2 class="text-intertitre font-semibold">Chansons <span class="font-normal text-muted-foreground">{s.chansons.length || ''}</span></h2>
        {#if s.chansons.length}
          <Repliable class="mt-3" titre="Chansons enregistrées" nombre={s.chansons.length}>
          <ol class="grid gap-1 p-2 text-secondaire">
            {#each s.chansons as c (c.id)}
              <li class="flex gap-2"><span class="w-6 text-right text-muted-foreground">{c.ordre}</span>
                <span><Drapeau pays={c.pays} code={c.code_pays} />{c.pays}</span>
                <span class="truncate text-muted-foreground">{c.artiste}{c.titre ? ', ' + c.titre : ''}</span>
                {#if c.hors_points}<span class="ml-auto shrink-0 text-petit text-muted-foreground" title="Réglages › Notre pays">Notre pays, sans points</span>{/if}</li>
            {/each}
          </ol>
          </Repliable>
        {/if}
        <!-- 1.73 : la liste de l'édition, lue sur GitHub par le serveur -->
        <ImportListe {s} onfait={lire} />
        <!-- 1.13 : le « ? » propose un prompt pour obtenir la liste avec une IA (vrais votes compris si le concours est passé) -->
        <div class="mt-4">
          <PromptListe titre={s.nom} emission={s.emission}><span class="text-secondaire font-medium" id="intitule-collage">{s.chansons.length ? 'Remplacer la liste' : 'Coller la liste, dans l\'ordre de passage'}</span></PromptListe>
        </div>
        <textarea class="saisie mt-1 w-full" bind:value={collage} rows="5" aria-labelledby="intitule-collage" placeholder={'Une chanson par ligne :\n1;France;Artiste;Titre;Jury;Public;Rang\n2;Suède;Artiste;Titre;;;'}></textarea>
        <p class="mt-1 text-petit text-muted-foreground">Ordre de passage (facultatif : sinon l'ordre des lignes), pays, artiste et titre, séparés par un point-virgule ou une tabulation ; puis, si le concours a déjà eu lieu, points du jury, du public et rang final.</p>
        <Button class="mt-3" variant="outline" onclick={coller} disabled={!collage.trim()}>Enregistrer la liste</Button>
        <ParolesSoiree {s} />
      </section>

      <section class="rounded-2xl border bg-card p-5">
        <div class="flex flex-wrap items-center gap-3">
          <h2 class="mr-auto text-intertitre font-semibold">Invités attendus <span class="font-normal text-muted-foreground">{s.participants.length || ''}</span></h2>
          <!-- 1.34 : le message d'invitation (un seul pour tous) et un billet par invité -->
          <Button variant="outline" onclick={() => (inviter = true)} disabled={!s.participants.length} data-inviter>Inviter</Button>
          <Button variant="outline" onclick={() => (photosArrivee = true)} disabled={!s.participants.length} data-photos-arrivee>Photos d'arrivée</Button>
        </div>
        <ul class="mt-3 flex flex-wrap gap-2">
          {#each invites.filter((i) => i.actif) as i (i.id)}
            <li><Button variant="outline" class="rounded-full" aria-pressed={attendus().has(i.prenom)} onclick={() => basculer(i)}>{i.prenom}</Button></li>
          {/each}
        </ul>
        {@render formulaireAjout()}
        <p class="mt-2 text-petit text-muted-foreground">Tu notes aussi : ajoute ton prénom.</p>
        {#if s.participants.length}
          <!-- 1.17 : qui note sur une grille papier (son prénom ne sera pas proposé aux téléphones) -->
          <p class="mt-4 text-secondaire font-medium" id="intitule-papier">Grille papier</p>
          <ul class="mt-1 flex flex-wrap gap-2" aria-labelledby="intitule-papier">
            {#each s.participants as p (p.id)}
              <li><Button variant="outline" class="rounded-full" aria-pressed={p.papier} onclick={() => marquerPapier(p, !p.papier)}
                          title="Note sur une grille papier : tu recopieras sa grille">{p.prenom}</Button></li>
            {/each}
          </ul>
        {/if}
      </section>
    </div>

    <AlerteDrapeaux chansons={s.chansons} onchange={lire} />
    <ChoixHabillage soiree={s} />
    <Images soiree={s} onchange={lire} />
    <FilmOuverture soiree={s} />

    <section class="mt-4 flex flex-wrap items-center gap-3 rounded-2xl border bg-card p-5">
      <div class="mr-auto">
        <h2 class="text-intertitre font-semibold">Avant la soirée</h2>
        <p class="text-secondaire text-muted-foreground">Le lien des invités existe déjà : tu peux l'envoyer avant de lancer. Tu pourras encore ajouter quelqu'un jusqu'au dévoilement.</p>
      </div>
      <Button variant="outline" onclick={() => (grille = true)} disabled={!s.chansons.length}>Grille papier</Button>
      <!-- l'affiche à partager et le lien des invités, sur cet appareil (la télé n'est pas touchée) -->
      <Button variant="outline" onclick={() => (accueil = true)}>Écran d'accueil</Button>
    </section>

  {:else if s.etat === 'ouverte'}
    {@render frise()}
    <section class="rounded-2xl border bg-card p-5">
      <div class="flex flex-wrap items-end gap-4">
        <p class="chiffre text-[clamp(3rem,8vw,4.5rem)]" aria-label="{envoyes} classements envoyés sur {s.participants.length}">
          {envoyes}<span class="text-titre text-muted-foreground">/{s.participants.length}</span>
        </p>
        <p class="mr-auto pb-1 text-secondaire text-muted-foreground">classements envoyés</p>
        <Button variant="outline" onclick={() => (inviter = true)} data-inviter>Inviter</Button>
        <Button variant="outline" onclick={() => (photosArrivee = true)} data-photos-arrivee>Photos d'arrivée</Button>
        <Button variant="outline" onclick={() => (grille = true)}>Grille papier</Button>
      </div>
      {#if papiersARecopier.length}
        <p class="mt-4 rounded-xl border border-primary/50 px-3 py-2 text-secondaire" role="status" data-rappel-papier>
          Grille papier à recopier : <strong>{papiersARecopier.map((p) => p.prenom).join(', ')}</strong>
        </p>
      {/if}
      <Repliable class="mt-4" titre="Classements des invités" nombre={s.participants.length}>
      <ul class="grid gap-2 p-2 sm:grid-cols-2">
        {#each s.participants as p (p.id)}
          <li class="flex flex-wrap items-center gap-x-3 gap-y-1 rounded-xl border px-3 py-2">
            <span class="size-2.5 rounded-full {p.etat === 'envoye' ? 'bg-primary' : p.etat === 'en_cours' ? 'bg-foreground/50' : 'border border-muted-foreground'}"></span>
            <span class="font-medium">{p.prenom}</span>
            {#if p.jury}<span class="rounded-full border px-2 text-petit text-muted-foreground">jury</span>{/if}
            {#if p.papier}<span class="rounded-full border border-primary/60 px-2 text-petit text-primary" data-badge-papier>papier</span>{/if}
            <span class="mr-auto text-secondaire text-muted-foreground">{p.papier && p.etat === 'attendu' ? 'Sur papier' : libelle[p.etat]}{p.etat === 'en_cours' ? ` ${p.notees} / ${s.chansons.length}` : ''}</span>
            {#if p.pris && !p.papier}<Button variant="link" class="h-auto px-1 text-petit text-muted-foreground" onclick={() => liberer(p)} title="Téléphone changé ou mauvais prénom : les notes sont gardées">Libérer</Button>{/if}
            {#if p.etat !== 'ecarte' && p.etat !== 'envoye'}
              {#if p.papier}
                <Button variant="link" class="h-auto px-1 text-petit text-muted-foreground" onclick={() => marquerPapier(p, false)} title="Il notera finalement sur son téléphone">Plus de papier</Button>
              {:else}
                <Button variant="link" class="h-auto px-1 text-petit text-muted-foreground" onclick={() => (p.pris ? (aPapier = p) : marquerPapier(p))} title="Il note sur une grille papier : son prénom n'est plus proposé aux téléphones">Note sur papier</Button>
              {/if}
            {/if}
            {#if p.etat !== 'ecarte'}
              {#if p.papier && p.etat !== 'envoye'}
                <Button size="sm" onclick={() => (p.pris ? (aSaisir = p) : saisir(p))}>Saisir sa grille</Button>
              {:else}
                <Button variant="link" class="h-auto px-1 text-petit text-muted-foreground" onclick={() => (p.pris ? (aSaisir = p) : saisir(p))} title="Recopier sa grille papier à sa place">Saisir sa grille</Button>
              {/if}
            {/if}
          </li>
        {/each}
      </ul>
      </Repliable>
      {#if aPapier}
        <div class="mt-3 rounded-xl border border-primary/50 p-4 text-secondaire" role="alertdialog" aria-label="Grille papier pour {aPapier.prenom}">
          <p class="font-medium">Le téléphone de {aPapier.prenom} tient encore son prénom.</p>
          <p class="mt-1 text-muted-foreground">En passant en grille papier, ce téléphone perd la main (comme « Libérer »). Ses notes déjà faites restent.</p>
          <div class="mt-3 flex gap-2"><Button onclick={() => marquerPapier(aPapier)}>Note sur papier</Button><Button variant="outline" onclick={() => (aPapier = null)}>Annuler</Button></div>
        </div>
      {/if}
      <!-- 1.17 : un invité de plus, jusqu'au dévoilement -->
      <div class="mt-4">
        <p class="text-secondaire font-medium">Un invité de plus</p>
        {@render formulaireAjout()}
      </div>
      {#if aSaisir}
        <div class="mt-3 rounded-xl border border-primary/50 p-4 text-secondaire" role="alertdialog" aria-label="Saisir la grille de {aSaisir.prenom}">
          <p class="font-medium">Le téléphone de {aSaisir.prenom} tient encore son prénom.</p>
          <p class="mt-1 text-muted-foreground">En recopiant sa grille papier ici, ce téléphone perd la main (comme « Libérer »). Ses notes déjà faites restent.</p>
          <div class="mt-3 flex gap-2"><Button onclick={() => saisir(aSaisir)}>Saisir sa grille</Button><Button variant="outline" onclick={() => (aSaisir = null)}>Annuler</Button></div>
        </div>
      {/if}

      {#if forcer && ici}
        <div class="mt-4 rounded-xl border border-primary/50 p-4 text-secondaire" role="alertdialog" aria-label="Forcer le dévoilement">
          <p class="font-medium">Tout le monde n'a pas envoyé.</p>
          {#each forcer.pris as f}<p class="mt-1">{f.prenom} : son classement du moment sera pris ({f.notees} chansons sur {s.chansons.length}).</p>{/each}
          {#if forcer.ecartes.length}<p class="mt-1">{forcer.ecartes.join(', ')} : rien de noté, ne comptera pas.</p>{/if}
          {#if forcer.papier?.length}<p class="mt-1 font-medium" data-forcer-papier>Grille papier pas recopiée : {forcer.papier.join(', ')}.</p>{/if}
          <p class="mt-1 text-muted-foreground">Ensuite, plus personne ne peut modifier ses notes.</p>
          <div class="mt-3 flex gap-2"><Button onclick={() => devoilerIci(true)}>Dévoiler quand même</Button><Button variant="outline" onclick={() => { forcer = null; ici = false }}>Attendre</Button></div>
        </div>
      {/if}
    </section>

    <AlerteDrapeaux chansons={s.chansons} onchange={lire} />
    <ChoixHabillage soiree={s} />
    <Images soiree={s} onchange={lire} />
    <FilmOuverture soiree={s} />

    <section class="mt-4 rounded-2xl border bg-card p-5">
      <h2 class="text-intertitre font-semibold">Chanson en cours</h2>
      <p class="text-secondaire text-muted-foreground">Facultatif : touche la chanson qui passe, les téléphones la mettent en avant.</p>
      <Repliable class="mt-3" titre="Chansons de la soirée" nombre={s.chansons.length}>
      <ol class="grid gap-1 p-2 sm:grid-cols-2">
        {#each s.chansons as c (c.id)}
          <li class="flex items-center gap-1"><Button variant="ghost" data-selection="propre" class="min-w-0 flex-1 justify-start gap-2 font-normal aria-pressed:bg-primary aria-pressed:text-primary-foreground" aria-pressed={s.chanson_en_cours === c.id} onclick={() => enCours(s.chanson_en_cours === c.id ? null : c.id)}>
            <span class="w-6 text-right opacity-70">{c.ordre}</span><span><Drapeau pays={c.pays} code={c.code_pays} />{c.pays}</span>
            <span class="truncate text-secondaire opacity-70">{c.artiste}{c.titre ? ', ' + c.titre : ''}</span>
          </Button>
          <Button variant="ghost" size="icon" class="shrink-0 text-muted-foreground" aria-label="Corriger le libellé : {c.pays}"
                  onclick={() => (edition = { id: c.id, pays: c.pays, artiste: c.artiste || '', titre: c.titre || '' })}><Pencil class="size-4" aria-hidden="true" /></Button></li>
        {/each}
      </ol>
      </Repliable>
      {#if edition}
        <form class="mt-4 grid gap-3 rounded-xl border p-4 sm:grid-cols-3" onsubmit={corriger} aria-label="Corriger le libellé">
          <label class="champ">Pays<input bind:value={edition.pays} maxlength="60" required /></label>
          <label class="champ">Artiste<input bind:value={edition.artiste} maxlength="120" /></label>
          <label class="champ">Titre<input bind:value={edition.titre} maxlength="120" /></label>
          <p class="text-petit text-muted-foreground sm:col-span-3">L'ordre de passage ne change plus une fois la soirée ouverte. Les téléphones voient la correction à leur prochaine lecture.</p>
          <div class="flex gap-2 sm:col-span-3"><Button type="submit">Enregistrer</Button><Button type="button" variant="outline" onclick={() => (edition = null)}>Annuler</Button></div>
        </form>
      {/if}
    </section>

  {:else if s.etat === 'devoilement'}
    {@render frise()}

  {:else}
    {@render frise()}
    <section class="flex flex-wrap items-center gap-3 rounded-2xl border bg-card p-5">
      <div class="mr-auto">
        <h2 class="text-intertitre font-semibold">Soirée dévoilée</h2>
        <p class="text-secondaire text-muted-foreground">Les invités voient les résultats sur leur téléphone. Archiver ferme leur lien et permet de préparer la soirée suivante.</p>
      </div>
      <Button variant="outline" onclick={() => (fiche = s.id)}>Fiche de la soirée</Button>
      <Button variant="outline" onclick={() => (rejouer = s.id)}>Rejouer le dévoilement</Button>
      <Button onclick={archiver}>Archiver</Button>
    </section>
  {/if}

  {#if s}
    <p class="mt-6 flex justify-end"><BoutonMaintenu forme="bouton" nom="Supprimer cette soirée" onconfirme={() => supprimer(s)} /></p>
  {/if}

  {#if !s && passees.length}
    <section class="mt-8" aria-label="Soirées passées">
      <!-- « Passées » : repliable au-delà de 5 seulement (Repliable). Les soirées clôturées n'attendent plus rien : elles sont ici. -->
      <Repliable titre="Passées" nombre={passees.length}>
        <ul class="grid gap-2 p-2">
          {#each passees as p (p.id)}
            <li class="flex items-center gap-2 rounded-xl border bg-card px-4 py-2">
              <span class="mr-auto min-w-0">
                <span class="block truncate font-medium">{p.nom}</span>
                <span class="block text-secondaire text-muted-foreground">{p.cloturee_le ? `Clôturée le ${dateCourte(p.cloturee_le)}` : `Archivée · ${quand(p)}`}{p.version > 1 ? ` · résultat refait ${p.version - 1} fois` : ''}{p.manques?.length ? ` · à compléter : ${p.manques.join(' ; ')}` : ''}</span>
              </span>
              <IconesLigne actions={actionsPassee(p)} etiquette="Actions : {p.nom}" />
            </li>
          {/each}
        </ul>
      </Repliable>
    </section>
  {/if}
{/if}
