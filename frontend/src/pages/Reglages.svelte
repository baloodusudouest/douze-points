<script>
  import LogosEditions from '$lib/LogosEditions.svelte'
  import Repliable from '$lib/components/Repliable.svelte'
  // « Réglages » (charte 0.17.0) : ce qui n'est pas un service, en blocs par moment d'usage : Soirées (concours, notation,
  // invités), Dévoilement (étapes, sons), Ouverture, Configuration (exporter, importer), Restaurer, Journal, lignes d'état,
  // version et déconnexion. Les réglages d'un lien (webhook de Home Assistant, lumières du salon, envoi vers carnet) sont
  // sur la fiche du service, dans Connexion. Chaque réglage vaut dès qu'il est changé (le serveur le note au Journal).
  import { onMount } from 'svelte'
  import { api } from '$lib/api.js'
  import { Button } from '$lib/components/ui/button/index.js'
  import Interrupteur from '$lib/components/Interrupteur.svelte'
  import Journal from '$lib/components/Journal.svelte'
  import BoutonMaintenu from '$lib/components/BoutonMaintenu.svelte'
  import { dateCourte } from '$lib/dates.ts'
  import * as sons from '$lib/sons.js'
  import { PAR_EMISSION, nomEmission, separer } from '$lib/emissions.js'
  import { PAYS, drapeau } from '$lib/pays.js'
  import ProgrammePC from '$lib/ProgrammePC.svelte'
  import { pave, plierTout, toutPlie } from '$lib/pave.svelte.js'
  const plier = pave()          // une seule fonction : un pavé n'est jamais reposé quand la page change
  let { session, deconnecter, onversion = () => {} } = $props()
  let journal = $state(null)          // le Journal se relit par journal.lire(), jamais en le recréant
  let concours = $state([])
  let invites = $state([])
  let nom = $state('')
  let erreur = $state('')

  async function lire() {
    concours = (await api.get('/api/concours')).filter((c) => c.actif)
    invites = (await api.get('/api/invites')).filter((i) => i.actif)
    prendre(await api.get('/api/reglages'))
  }
  let charges = $state(false)      // le champ attend les réglages lus avant d'être modifiable
  // 1.33 : chaque bloc de réglages a son « Enregistrer » ; ce qu'on change reste un brouillon jusque-là. `prendre`
  // relit les réglages du serveur ; avec `bloc`, seules les cases de ce bloc sont remises (les brouillons des autres restent).
  let messageBloc = $state({})        // « Enregistré. » ou l'erreur, par bloc
  let enregistrement = $state('')     // le bloc dont l'envoi est en cours
  function prendre(reponse, bloc = null) {
    const r = reponse.reglages ?? reponse      // PUT/GET /api/reglages : { reglages: {…} } ; restaurer : le dictionnaire seul
    const de = (b) => !bloc || bloc === b
    tousReglages = r
    if (de('pays')) notrePays = r.notre_pays ?? 'FR'
    charges = true
  }
  function brouillon(bloc) {
    return { [bloc === 'pays' ? 'notre_pays' : bloc]: notrePays }
  }
  async function enregistrer(bloc) {
    enregistrement = bloc
    messageBloc[bloc] = ''
    try {
      prendre(await api.put('/api/reglages', brouillon(bloc)), bloc)
      messageBloc[bloc] = 'Enregistré.'
    } catch (x) {
      messageBloc[bloc] = x.message
    } finally { enregistrement = '' }
    journal?.lire()
  }
  // 1.30 (demande du propriétaire du 19/12/2026) : exporter la configuration dans un fichier, et l'importer ailleurs (le bac
  // à sable par exemple) : réglages, sons, police et vidéo du générique ; l'import montre d'abord ce qui changerait
  let importVu = $state(null)          // { jeton, version, exporte_le, differences, fichiers }
  let importProgression = $state(-1)
  let importMessage = $state('')
  let importAttente = $state(false)
  // 1.81.1 : les logos des éditions sur une seule ligne (ils sont une centaine)
  const logosVus = $derived((importVu?.fichiers ?? []).filter((f) => f.sorte === 'logos'))
  const NOMS_SORTES = { sons: 'Son', polices: 'Police', videos: 'Vidéo', douze: 'Le 12 de' }
  function envoyerImport(ev) {
    const fichier = ev.currentTarget.files?.[0]
    ev.currentTarget.value = ''
    if (!fichier) return
    importMessage = ''
    importVu = null
    importProgression = 0
    const xhr = new XMLHttpRequest()
    xhr.open('POST', '/api/configuration/import')
    xhr.withCredentials = true
    xhr.setRequestHeader('Content-Type', 'application/zip')
    xhr.upload.onprogress = (e) => { if (e.lengthComputable) importProgression = Math.round((e.loaded / e.total) * 100) }
    xhr.onload = () => {
      importProgression = -1
      let r = null; try { r = JSON.parse(xhr.responseText) } catch { /* rien */ }
      if (xhr.status >= 200 && xhr.status < 300 && r) importVu = r
      else importMessage = r?.detail || `Le serveur a répondu ${xhr.status}.`
    }
    xhr.onerror = () => { importProgression = -1; importMessage = "L'envoi a échoué : rien n'est importé." }
    xhr.send(fichier)
  }
  async function appliquerImport() {
    importAttente = true
    importMessage = ''
    try {
      const r = await api.post(`/api/configuration/import/${importVu.jeton}`, {})
      importMessage = `Importé : ${r.reglages.length} réglage(s), ${r.fichiers.length} fichier(s).` + (r.erreurs.length ? ` Pas importé : ${r.erreurs.join(' ; ')}.` : '')
      importVu = null
      prendre(await api.get('/api/reglages'))
      await lireSons()
      await sons.chargerFichiers()
    } catch (x) { importMessage = x.message } finally { importAttente = false }
  }
  async function annulerImport() {
    const j = importVu?.jeton
    importVu = null
    importMessage = 'Import annulé : rien n\'a changé.'
    try { await api.del(`/api/configuration/import/${j}`) } catch { /* déjà oublié */ }
  }
  const NOMS_VIDEOS = { generique: 'générique', mode_emploi: "mode d'emploi en chanson", avant_devoilement: 'avant le dévoilement' }
  function nomVideo(nom) { const [place, decor] = nom.split('--'), [de, x] = separer(place); return (NOMS_VIDEOS[de] ?? de) + (x ? ` · ${nomEmission(x)}` : '') + (decor ? ` · décor ${decor}` : '') }
  function tailleLisible(o) { return o >= 1048576 ? `${Math.round(o / 1048576)} Mo` : `${Math.max(1, Math.round(o / 1024))} Ko` }
  // 1.12 : notre pays, noté et classé mais sans points (vide : aucun)
  let notrePays = $state('FR')
  function libelle(nom) {
    const [de, e] = separer(nom)
    return (sons.LIBELLES[de] ?? de) + (e ? ` · ${nomEmission(e)}` : '')
  }
  // 1.82 : les sons et l'ouverture se règlent dans l'onglet Habillage ; ici, savoir seulement si le dévoilement a sa musique
  let listeSons = $state([])
  const musiqueLa = $derived(listeSons.some((x) => x.nom === 'devoilement' && x.fichier) || PAR_EMISSION.every((e) => listeSons.some((x) => x.nom === `devoilement_${e.cle}` && x.fichier)))
  async function lireSons() { try { listeSons = await api.get('/api/sons') } catch { /* la phrase ne s'affiche pas */ } }
  const terreEnChoix = $derived(!!session?.terre_en_choix)      // GET /api/session (pas un réglage)
  let tousReglages = $state.raw({})
  // 1.74 : traduire aussi les paroles des éditions sans soirée
  let paroles = $state(null), parolesErreur = $state('')
  const lireParoles = () => api.get('/api/paroles').then((r) => (paroles = r)).catch(() => {})
  lireParoles()
  async function basculerParoles(e) {
    const c = e.currentTarget, v = c.checked
    parolesErreur = ''
    try { const r = await api.put('/api/reglages', { paroles_toutes: v }); tousReglages = r.reglages ?? r; journal?.lire(); lireParoles() }
    catch (x) { c.checked = !v; parolesErreur = x.message }
  }
  // 1.83 : l'écran de note des invités ; enregistré au toucher, les téléphones suivent dès qu'ils reviennent à leur liste
  const ECRANS_NOTE = [
    { cle: 'fusion', nom: 'Fusion', dit: 'Le nouveau (1.83) : la bande qui glisse, les deux voisines, le pouce et le téléchargement en bas. Une note avant de passer à la suite.' },
    { cle: 'onglets', nom: 'Onglets', dit: 'De la 1.72 à la 1.82 : « Petit plus » et « À télécharger » en haut à droite, onglets Ma note, Paroles et Infos.' },
    { cle: 'historique', nom: 'Historique', dit: 'Avant la 1.72 : le curseur, les voisines et le mot. Ni pouce, ni téléchargement, ni paroles.' },
  ]
  let ecranErreur = $state('')
  async function choisirEcran(cle) {
    ecranErreur = ''
    try { const r = await api.put('/api/reglages', { ecran_note: cle }); tousReglages = r.reglages ?? r; journal?.lire() }
    catch (x) { ecranErreur = x.message }
  }
  let videoErreur = $state('')
  async function basculerVideo(e) {
    const c = e.currentTarget, v = c.checked
    videoErreur = ''
    try { const r = await api.put('/api/reglages', { devoilement_video: v }); tousReglages = r.reglages ?? r; journal?.lire() }
    catch (x) { c.checked = !v; videoErreur = x.message }
  }
  // 1.2 : restaurer les réglages depuis une sauvegarde gardée par l'Anneau (réglages seulement)
  const NOMS = { pas_note: 'Pas de la note', devoilement_auto: 'Dévoilement automatique',
    duree_depart: 'Temps du départ', duree_jury: 'Temps du jury', duree_public: 'Temps par pays du public',
    duree_revelation: 'Durée maximum de la révélation', duree_podium: 'Temps du podium', duree_selfie: 'Selfie en grand',
    duree_mode_emploi: 'Mode d\'emploi sur la télé', sons: 'Sons sur la télé', volume_sons: 'Volume des sons', lumieres_salon: 'Lumières du salon',
    notre_pays: 'Notre pays', fond_carte: 'Fond de carte de l\'ouverture', zooms_maisons: 'Zooms un par un de l\'ouverture', ouverture_style: 'Ouverture après le générique', signature: 'Signature sous le 12', hymne_decalage_ms: 'Décalage de l\'hymne', hymne_tag: 'Tag des cartes postales',
    hymne_reperes: 'Repères de l\'hymne', devoilement_reperes: 'Repères du dévoilement', carte_arrivee: 'Carte d\'arrivée', ecran_note: 'Écran de note des invités', arrivees: 'Arrivées par habillage', devoilement_video: 'Dévoilement en vidéo', paroles_toutes: 'Traduire les paroles de toutes les éditions',
    noms_habillages: 'Noms des habillages', titres_fichiers: 'Titres des fichiers', calages_a_refaire: 'Calages à refaire', calages_musiques: 'Calages par musique', ouverture_reperes: 'Repères du sachet', decors_videos: 'Décors des vidéos' }
  const nomReglage = (cle) => { const [de, e] = separer(cle); return NOMS[cle] ?? (NOMS[de] ? `${NOMS[de]} · ${nomEmission(e)}` : cle) }
  const PAS = { 1: 'au point', 0.5: 'au demi-point', 0.25: 'au quart de point' }
  // 1.76 : un réglage gardé en JSON se dit en mots (avant : « [object Object] », ou une ligne de chiffres qui sortait de l'écran)
  function enMots(cle, v) {
    let d = v
    if (typeof v === 'string' && v.startsWith('{')) { try { d = JSON.parse(v) } catch { return v } }
    if (!d || typeof d !== 'object') return null
    const n = cle === 'calages_a_refaire' ? Object.values(d).filter(Boolean).length : Object.keys(d).length
    if (/_reperes(_|$)/.test(cle)) return `calé, ${n} repères`
    return n ? `${n} ${{ calages_a_refaire: 'à refaire', titres_fichiers: n > 1 ? 'titres' : 'titre', calages_musiques: n > 1 ? 'musiques' : 'musique', decors_videos: n > 1 ? 'vidéos' : 'vidéo', noms_habillages: n > 1 ? 'noms' : 'nom' }[cle] ?? 'choix'}` : 'aucun'
  }
  const montrer = (cle, v) => (cle === 'pas_note' ? (PAS[v] ?? String(v)) : v === '' || v == null ? '(vide)' : enMots(cle, v) ?? String(v))
  let dates = $state([])
  let jour = $state('')
  let ecarts = $state(null)
  let versionSauvee = $state('')
  let restaurerMessage = $state('')
  let restaurerErreur = $state('')
  let restaurerAttente = $state(false)
  async function voirSauvegardes() {
    restaurerMessage = ''
    restaurerErreur = ''
    ecarts = null
    restaurerAttente = true
    try {
      dates = (await api.get('/api/restaurer')).dates
      jour = dates[0] ?? ''
      if (jour) await voirEcarts()
    } catch (x) { dates = []; restaurerErreur = x.message } finally { restaurerAttente = false }
  }
  async function voirEcarts() {
    restaurerMessage = ''
    restaurerErreur = ''
    ecarts = null
    if (!jour) return
    try {
      const r = await api.get('/api/restaurer?le=' + encodeURIComponent(jour))
      ecarts = r.differences
      versionSauvee = r.version
    } catch (x) { restaurerErreur = x.message }
  }
  async function restaurer() {
    restaurerErreur = ''
    restaurerAttente = true
    try {
      const r = await api.post('/api/restaurer', { le: jour })
      prendre(r.reglages)
      restaurerMessage = r.restaures.length
        ? `Réglages du ${dateCourte(jour)} restaurés : ${r.restaures.map((c) => NOMS[c] ?? c).join(', ')}.`
        : 'Rien à changer : les réglages sont déjà ceux de cette sauvegarde.'
      ecarts = []
      journal?.lire()
    } catch (x) { restaurerErreur = x.message } finally { restaurerAttente = false }
  }
  async function regler(invite, corps) {
    erreur = ''
    try { await api.put('/api/invites/' + invite.id, corps); await lire() } catch (x) { erreur = x.message }
  }
  // lignes d'état (GET /api/etat)
  let etat = $state(null)
  let erreurEtat = $state(false)
  async function lireEtat() { try { etat = await api.get('/api/etat') } catch { erreurEtat = true } }
  const lectureSeule = $derived(etat ? etat.lecture_seule : false)
  // un réglage annulé depuis le Journal vaut aussitôt : l'écran se relit
  async function apresJournal() { await lire(); lireEtat() }
  onMount(() => { lireEtat(); lire().catch((e) => (erreur = e.message)); lireSons() })

  async function ajouter(e) {
    e.preventDefault()
    erreur = ''
    try { await api.post('/api/concours', { nom }); nom = ''; await lire() } catch (x) { erreur = x.message }
  }
  async function retirer(c) {
    erreur = ''
    try {
      const r = await fetch('/api/concours/' + c.id, { method: 'DELETE', credentials: 'same-origin' })
      if (!r.ok) throw new Error((await r.json().catch(() => null))?.detail || 'Le concours n\'a pas pu être retiré.')
      await lire()
    } catch (x) { erreur = x.message }
  }
</script>

{#snippet enregistrerBloc(bloc)}
  <div class="mt-4 flex flex-wrap items-center gap-3">
    <Button onclick={() => enregistrer(bloc)} disabled={!charges || enregistrement === bloc} attente={enregistrement === bloc} data-enregistrer-bloc={bloc}>Enregistrer</Button>
    {#if messageBloc[bloc]}<span class="text-secondaire text-muted-foreground" role="status">{messageBloc[bloc]}</span>{/if}
  </div>
{/snippet}

<header class="mb-5 flex flex-wrap items-center gap-3">
  <h1 class="titre mr-auto">Réglages</h1>
  <Button variant="outline" onclick={() => plierTout(!toutPlie())} data-plier-tout>{toutPlie() ? 'Tout déplier' : 'Tout replier'}</Button>
</header>

<h2 class="mb-1 text-intertitre font-semibold" data-partie="commun">Pour toutes les soirées</h2>
<p class="mb-4 text-secondaire text-muted-foreground">Vaut quel que soit l'habillage. Les sons, les vidéos et les décors sont dans <a class="underline" href="#/habillage">Habillage</a>.</p>
<section {@attach plier} class="rounded-2xl border bg-card p-5">
  <h2 class="text-intertitre font-semibold">Concours</h2>
  <p class="mt-1 text-secondaire text-muted-foreground">La liste proposée quand tu crées une soirée. Retirer un concours ne touche pas aux soirées déjà faites.</p>
  {#if erreur}<p class="mt-2 text-secondaire text-destructive" role="alert">{erreur}</p>{/if}
  <Repliable class="mt-3" titre="Concours proposés" nombre={concours.length} pret={charges}>
  <ul class="grid gap-2 p-2" aria-label="Concours">
    {#each concours as c (c.id)}
      <li class="flex flex-wrap items-center gap-3 rounded-xl border px-3 py-2">
        <span class="font-medium">{c.nom}</span>
        <span class="mr-auto text-secondaire text-muted-foreground">{c.soirees ? `${c.soirees} soirée${c.soirees > 1 ? 's' : ''}` : ''}</span>
        <BoutonMaintenu forme="bouton" nom="Retirer {c.nom}" disabled={concours.length === 1} onconfirme={() => retirer(c)} />
      </li>
    {/each}
  </ul>
  </Repliable>
  <form class="mt-4 flex gap-2" onsubmit={ajouter}>
    <input class="saisie min-w-0 flex-1" bind:value={nom} placeholder="Nom du concours" maxlength="60" aria-label="Nom d'un nouveau concours" required />
    <Button type="submit">Ajouter</Button>
  </form>
</section>

<section {@attach plier} class="mt-4 rounded-2xl border bg-card p-5" aria-label="Logos des éditions">
  <h2 class="text-intertitre font-semibold">Logos des éditions</h2>
  <LogosEditions />
</section>

<section {@attach plier} class="mt-4 rounded-2xl border bg-card p-5" aria-label="Notre pays">
  <h2 class="text-intertitre font-semibold">Notre pays</h2>
  <p class="text-secondaire text-muted-foreground">Comme au concours, on ne vote pas pour son propre pays. Les invités le notent, le commentent et le classent, mais il ne reçoit aucun point : ses points vont à la chanson suivante de leur classement. Le réglage compte pour les soirées pas encore dévoilées.</p>
  <label class="mt-3 block text-secondaire">
    <span class="sr-only">Notre pays</span>
    <select class="champ-select" value={notrePays} disabled={!charges} onchange={(ev) => (notrePays = ev.currentTarget.value)}>
      <option value="">Aucun : tous les pays reçoivent des points</option>
      {#each PAYS as p (p.code)}<option value={p.code}>{drapeau('', p.code)} {p.nom}</option>{/each}
    </select>
  </label>
  {@render enregistrerBloc('pays')}
</section>

<section {@attach plier} class="mt-4 rounded-2xl border bg-card p-5">
  <h2 class="text-intertitre font-semibold">Invités : jury ou public</h2>
  <p class="mt-1 text-secondaire text-muted-foreground">Coche les membres du jury ; les autres sont le public. Au dévoilement « jury puis public », les points du jury arrivent d'abord, chanson par chanson, puis ceux du public en partant du bas du classement. Tous les points comptent pareil.</p>
  {#if invites.length}
    <Repliable class="mt-3" titre="Invités" nombre={invites.length} pret={charges}>
    <ul class="grid gap-2 p-2 sm:grid-cols-2" aria-label="Invités">
      {#each invites as i (i.id)}
        <li class="flex flex-wrap items-center gap-2 rounded-xl border px-3 py-2">
          <span class="mr-auto font-medium">{i.prenom}</span>
          <Button variant="outline" size="sm" class="rounded-full" aria-pressed={i.jury} aria-label="{i.prenom} : jury" onclick={() => regler(i, { jury: true })}>Jury</Button>
          <Button variant="outline" size="sm" class="rounded-full" aria-pressed={!i.jury} aria-label="{i.prenom} : public" onclick={() => regler(i, { jury: false })}>Public</Button>
          <BoutonMaintenu forme="bouton" nom="Retirer {i.prenom}" onconfirme={() => regler(i, { actif: false })} />
        </li>
      {/each}
    </ul>
    </Repliable>
  {:else}
    <p class="mt-3 text-secondaire text-muted-foreground">Aucun invité pour l'instant : ils s'ajoutent en préparant une soirée.</p>
  {/if}
</section>

<ProgrammePC />

<section {@attach plier} class="mt-4 rounded-2xl border bg-card p-5" aria-label="Écran de note des invités">
  <h2 class="text-intertitre font-semibold">Écran de note des invités</h2>
  <p class="mt-1 text-secondaire text-muted-foreground">Ce que les invités ont sur leur téléphone pour noter et classer. Le changement vaut tout de suite, même pendant une soirée : aucune note n'est perdue, et personne ne change d'écran au milieu d'une note.</p>
  <div class="mt-3 grid gap-3 sm:grid-cols-3" role="radiogroup" aria-label="Écran de note" data-ecrans-note>
    {#each ECRANS_NOTE as x (x.cle)}
      {@const pris = (tousReglages.ecran_note ?? 'fusion') === x.cle}
      <label class={['flex cursor-pointer gap-3 rounded-xl border p-3 sm:flex-col', pris && 'border-primary']}>
        <img src="/ecrans-note/{x.cle}.webp" alt="" width="234" height="506" loading="lazy" class="h-auto w-24 shrink-0 rounded-lg border sm:w-full sm:max-w-48 sm:self-center" />
        <span><span class="flex min-h-11 items-center gap-2 font-medium"><input type="radio" class="size-5 shrink-0 accent-primary" name="ecran-note" value={x.cle} checked={pris} disabled={!charges} onchange={() => choisirEcran(x.cle)} />{x.nom}</span>
          <span class="block text-petit text-muted-foreground">{x.dit}</span></span>
      </label>
    {/each}
  </div>
  {#if ecranErreur}<p class="mt-2 text-secondaire" role="alert">{ecranErreur}</p>{/if}
</section>
<section {@attach plier} class="mt-4 rounded-2xl border bg-card p-5" aria-label="Paroles">
  <h2 class="text-intertitre font-semibold">Paroles</h2>
  <p class="mt-1 text-secondaire text-muted-foreground">Les chansons d'une soirée en préparation sont traduites par le PC sans rien régler.</p>
  <label class="mt-3 flex min-h-11 cursor-pointer items-center gap-3 rounded-xl border px-3 py-2" data-paroles-toutes>
    <input type="checkbox" class="size-5 shrink-0 accent-primary" checked={tousReglages.paroles_toutes === true} disabled={!charges || (paroles && !paroles.ia)} onchange={basculerParoles} />
    <span><span class="block text-secondaire font-medium">Traduire aussi toutes les autres éditions</span>
      <span class="block text-petit text-muted-foreground">Une chanson à la fois, de la plus récente à 1956, quand le PC est allumé ; en pause pendant une soirée.
        {#if paroles && !paroles.ia}L'IA du PC n'est pas réglée.{:else if paroles?.paroles}{paroles.a_traduire ? `Reste ${paroles.a_traduire} sur ${paroles.paroles}.` : `Les ${paroles.paroles} chansons se lisent en français.`}{/if}</span></span>
  </label>
  {#if parolesErreur}<p class="mt-2 text-secondaire" role="alert">{parolesErreur}</p>{/if}
</section>
<section {@attach plier} class="mt-4 rounded-2xl border bg-card p-5" aria-label="Dévoilement">
  <h2 class="text-intertitre font-semibold">Dévoilement</h2>
  <p class="mt-1 text-secondaire text-muted-foreground">Tout passe seul, au rythme de la musique du dévoilement : « Stop voting », le jury, le public (son temps est partagé entre les pays), la révélation, la remontée du dernier pays, le vainqueur, le podium, puis la musique d'attente sur les jumeaux. L'hôte garde Pause, Revenir et Suivant. Les temps se changent par le calage de chaque émission (Habillage des émissions) ; l'essai est plus bas, avec l'habillage de ton choix.</p>
  <!-- 1.70 : la vidéo préparée pendant l'émission ; enregistré au toucher : c'est le retour arrière du soir même -->
  <label class="mt-3 flex min-h-11 cursor-pointer items-center gap-3 rounded-xl border px-3 py-2" data-devoilement-video>
    <input type="checkbox" class="size-5 shrink-0 accent-primary" checked={tousReglages.devoilement_video !== false} disabled={!charges} onchange={basculerVideo} />
    <span><span class="block text-secondaire font-medium">Jouer le dévoilement en vidéo</span>
      <span class="block text-petit text-muted-foreground">Le PC la prépare dès que tous les classements sont là ; la télécommande dit quand elle est prête. Pas prête, ou décochée : le dévoilement passe en direct.</span></span>
  </label>
  {#if videoErreur}<p class="mt-2 text-secondaire" role="alert">{videoErreur}</p>{/if}
  {#if charges && listeSons.length && !musiqueLa}
    <p class="mt-2 rounded-xl border px-3 py-2 text-secondaire" data-musique-manquante>Pas encore de musique : dépose le son « Dévoilement » (Habillage, Le déroulé). Sans elle, les temps sont les mêmes, avec les sons de l'appli.</p>
  {/if}
</section>

<h2 class="mt-8 text-intertitre font-semibold" data-partie="sauvegarde">Sauvegarde et état</h2>
<section {@attach plier} class="mt-4 rounded-2xl border bg-card p-5" aria-label="Exporter ou importer la configuration">
  <h2 class="text-intertitre font-semibold">Exporter ou importer la configuration</h2>
  <p class="mt-1 text-secondaire text-muted-foreground">Un fichier zip avec les réglages, les sons et les vidéos déposés, la police de l'hymne et les logos des éditions, pour les remettre ailleurs (le bac à sable par exemple). Ni soirée, ni invité, ni note, ni adresse de webhook. Le fichier reste privé : il contient une police et une vidéo sous droits.</p>
  <div class="mt-3 flex flex-wrap items-center gap-2">
    <a class="bouton-lien" href="/api/configuration/export" download data-exporter-config>Exporter la configuration</a>
    <label class="remplacer">
      <input type="file" accept=".zip,application/zip" class="sr-only" aria-label="Importer une configuration"
             disabled={importProgression >= 0 || importAttente} onchange={envoyerImport} data-importer-config />
      <span>{importProgression >= 0 ? `Envoi… ${importProgression} %` : 'Importer une configuration'}</span>
    </label>
  </div>
  {#if importVu}
    <div class="mt-3 rounded-xl border px-3 py-2" data-import-vu>
      <p class="text-secondaire">Exportée {importVu.exporte_le ? `le ${dateCourte(importVu.exporte_le)}` : ''}{importVu.version ? ` par la version ${importVu.version}` : ''}. Ce qui changerait ici :</p>
      {#if importVu.differences.length || importVu.fichiers.length || importVu.habillages?.length}
        <Repliable class="mt-2" titre="Ce que l'import changerait" nombre={importVu.differences.length + importVu.fichiers.length - Math.max(0, logosVus.length - 1) + (importVu.habillages?.length ?? 0)}>
        <ul class="grid gap-1 p-2 text-secondaire" aria-label="Ce que l'import changerait">
          {#each importVu.differences as d (d.cle)}
            <li class="min-w-0 wrap-anywhere"><span class="font-medium">{nomReglage(d.cle)}</span> <span class="text-muted-foreground">{montrer(d.cle, d.actuel)} → <span class="text-foreground">{montrer(d.cle, d.sauve)}</span></span></li>
          {/each}
          {#each importVu.habillages ?? [] as h, i (i)}<li><span class="font-medium">Habillage : {h}</span> <span class="text-muted-foreground">nouveau ici</span></li>{/each}
          {#if logosVus.length}
            {@const la = logosVus.filter((f) => f.etat === 'remplace').length}
            <li data-import-logos><span class="font-medium">Logos des éditions : {logosVus.length}</span>
              <span class="text-muted-foreground">{la === logosVus.length ? `${la} remplacés` : la ? `${la} remplacés, ${logosVus.length - la} nouveaux` : 'nouveaux ici'} ({tailleLisible(logosVus.reduce((t, f) => t + f.taille, 0))})</span></li>
          {/if}
          {#each importVu.fichiers.filter((f) => f.sorte !== 'logos') as f (f.sorte + f.nom)}
            <li class="min-w-0 wrap-anywhere"><span class="font-medium">{NOMS_SORTES[f.sorte]}{f.sorte === 'douze' ? ' ' : ' : '}{f.sorte === 'douze' ? f.nom : f.sorte === 'sons' ? libelle(f.nom) : f.sorte === 'polices' ? 'police de l\'hymne' : nomVideo(f.nom)}</span>
              <span class="text-muted-foreground">{f.etat === 'remplace' ? 'remplace celui d\'ici' : 'nouveau ici'} ({tailleLisible(f.taille)})</span></li>
          {/each}
        </ul>
        </Repliable>
        <p class="mt-2 text-petit text-muted-foreground">Rien n'est retiré : un son ou un fichier absent du zip reste tel quel ici.</p>
        <div class="mt-2 flex flex-wrap gap-2">
          <Button onclick={appliquerImport} disabled={importAttente} data-appliquer-import>{importAttente ? 'Import…' : 'Importer'}</Button>
          <Button variant="outline" onclick={annulerImport} disabled={importAttente}>Annuler</Button>
        </div>
      {:else}
        <p class="mt-2 text-secondaire text-muted-foreground">Rien : cette configuration est déjà celle d'ici.</p>
        <Button class="mt-2" variant="outline" onclick={annulerImport}>Fermer</Button>
      {/if}
    </div>
  {/if}
  {#if importMessage}<p class="mt-2 text-secondaire text-muted-foreground" role="status" data-import-message>{importMessage}</p>{/if}
</section>

<section {@attach plier} class="mt-4 rounded-2xl border bg-card p-5">
  <h2 class="text-intertitre font-semibold">Restaurer les réglages</h2>
  <p class="mt-1 text-secondaire text-muted-foreground">L'Anneau garde chaque nuit une copie des réglages de Douze points . Choisis un jour, regarde ce qui changerait, puis confirme. Les soirées, les invités et les notes ne bougent pas.</p>
  <div class="mt-3 flex flex-wrap items-center gap-2">
    <Button variant="outline" onclick={voirSauvegardes} disabled={restaurerAttente}>Voir les sauvegardes</Button>
    {#if dates.length}
      <select class="saisie min-w-0" bind:value={jour} onchange={voirEcarts} aria-label="Date de la sauvegarde">
        {#each dates as d}<option value={d}>{dateCourte(d)}</option>{/each}
      </select>
    {/if}
  </div>
  {#if restaurerErreur}<p class="mt-2 text-secondaire text-destructive" role="alert">{restaurerErreur}</p>{/if}
  {#if ecarts}
    {#if ecarts.length}
      <Repliable class="mt-3" titre="Différences avec la sauvegarde" nombre={ecarts.length}>
      <ul class="grid gap-2 p-2" aria-label="Différences avec la sauvegarde">
        {#each ecarts as d (d.cle)}
          <li class="flex flex-wrap items-baseline gap-x-2 rounded-xl border px-3 py-2 text-secondaire">
            <span class="font-medium">{NOMS[d.cle] ?? d.cle}</span>
            <span class="text-muted-foreground">{montrer(d.cle, d.actuel)} → <span class="text-foreground">{montrer(d.cle, d.sauve)}</span></span>
          </li>
        {/each}
      </ul>
      </Repliable>
      <div class="mt-3 flex flex-wrap items-center gap-3">
        <Button onclick={restaurer} disabled={restaurerAttente}>Restaurer ces réglages</Button>
        {#if versionSauvee}<span class="text-secondaire text-muted-foreground">sauvegardés par la version {versionSauvee}</span>{/if}
      </div>
    {:else if !restaurerMessage}
      <p class="mt-3 text-secondaire text-muted-foreground">Rien à changer : les réglages sont déjà ceux du {dateCourte(jour)}.</p>
    {/if}
  {/if}
  {#if restaurerMessage}<p class="mt-2 text-secondaire text-muted-foreground" role="status">{restaurerMessage}</p>{/if}
</section>

<div class="mt-4 min-w-0"><Journal bind:this={journal} onchange={apresJournal} /></div>

<section {@attach plier} class="mt-4 rounded-2xl border bg-card p-5" aria-label="État">
  <h2 class="text-intertitre font-semibold">État</h2>
  <dl class="mt-3 grid gap-x-6 gap-y-2 text-secondaire sm:grid-cols-[auto_1fr]">
    <dt class="text-muted-foreground">Données</dt>
    <dd>{#if etat}{etat.donnees_ecriture ? 'écriture possible' : 'écriture refusée'}{:else if erreurEtat}état indisponible{:else}lecture…{/if}</dd>
    <dt class="text-muted-foreground">Écriture</dt>
    <dd>{lectureSeule ? 'lecture seule' : 'permise'}</dd>
    <dt class="text-muted-foreground">Adresse donnée aux invités</dt>
    <dd>{session.adresse ? 'réglée (le QR code et le lien ne répondent que sur le Wi-Fi de la maison)' : "pas réglée : sans elle, pas de QR code ni de lien ; elle vient de l'Anneau, tuile « Douze points »"}</dd>
  </dl>
</section>

<!-- 1.30 (demande du propriétaire du 19/12/2026) : comment remettre « La Terre la nuit » en choix, replié par défaut -->
<details class="mt-4 rounded-2xl border bg-card px-5 py-3 text-secondaire" data-terre-en-sommeil>
  <summary class="cursor-pointer font-medium">{terreEnChoix ? '« La Terre la nuit » est en choix' : 'Remettre « La Terre la nuit » en choix d\'ouverture'}</summary>
  <div class="mt-2 grid gap-2 text-muted-foreground">
    <p>Depuis la version 1.30, l'ouverture est l'hymne seul. « La Terre la nuit » (la Terre de nuit, les faisceaux des pays, les zooms sur la maison de chaque invité, le 12) reste dans l'appli, en sommeil : rien n'est perdu, ni ses réglages ni la musique de la carte.</p>
    <p>Pour la remettre en choix :</p>
    <ol class="ml-5 list-decimal grid gap-1">
      <li>Dans Portainer, pile <span class="font-mono text-foreground">homelab</span>, service <span class="font-mono text-foreground">douze-points</span> : ajouter la variable <span class="font-mono text-foreground">DOUZE_POINTS_TERRE_EN_CHOIX=1</span>.</li>
      <li>Mettre à jour la pile (le conteneur redémarre).</li>
      <li>Revenir ici : Habillage, Sons communs, propose de nouveau « La Terre la nuit » ou « L'hymne », avec le fond de carte et les zooms sur les maisons.</li>
    </ol>
    <p>Elle a besoin des lieux des invités dans carnet (et de « Ma fiche » pour chez nous) ; sans eux, les invités sont posés chez nous. Pour revenir à l'hymne seul : retirer la variable et mettre à jour la pile.</p>
  </div>
</details>

<p class="mt-6 flex items-center justify-between gap-3 text-secondaire text-muted-foreground">
  <Button variant="ghost" onclick={onversion} aria-haspopup="dialog" aria-label={`Nouveautés de la version ${session.version}`}>Douze points {session.version}</Button>
  <Button variant="outline" onclick={deconnecter}>Se déconnecter</Button>
</p>

<style>
  .remplacer, .bouton-lien { display: inline-flex; min-height: var(--hauteur-bouton); align-items: center; border-radius: 0.5rem; border: 1px solid var(--primary);
    padding: 0 0.75rem; font-size: var(--text-secondaire); cursor: pointer; }
  .remplacer:focus-within, .bouton-lien:focus-visible { outline: 3px solid color-mix(in oklab, var(--primary) 55%, transparent); outline-offset: 2px; }
  .champ-select { width: 100%; max-width: 22rem; min-height: 2.75rem; border-radius: 0.6rem; border: 1px solid var(--border); background: var(--background); padding: 0 0.75rem; color: var(--foreground); }
</style>
