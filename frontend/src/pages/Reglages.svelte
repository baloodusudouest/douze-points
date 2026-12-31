<script>
  import Repliable from '$lib/components/Repliable.svelte'
  // « Réglages » (charte 0.17.0) : ce qui n'est pas un service, en blocs par moment d'usage : Soirées (concours, notation,
  // invités), Dévoilement (étapes, sons), Ouverture, Configuration (exporter, importer), Restaurer, Journal, lignes d'état,
  // version et déconnexion. Les réglages d'un lien (webhook de Home Assistant, lumières du salon, envoi vers carnet) sont
  // sur la fiche du service, dans Connexion. Chaque réglage vaut dès qu'il est changé (le serveur le note au Journal).
  import { onDestroy, onMount } from 'svelte'
  import { api } from '$lib/api.js'
  import { Button } from '$lib/components/ui/button/index.js'
  import Interrupteur from '$lib/components/Interrupteur.svelte'
  import Journal from '$lib/components/Journal.svelte'
  import BoutonMaintenu from '$lib/components/BoutonMaintenu.svelte'
  import { dateCourte } from '$lib/dates.ts'
  import ChevronDown from '@lucide/svelte/icons/chevron-down'
  import * as sons from '$lib/sons.js'
  import { PAR_EMISSION, nomEmission, separer } from '$lib/emissions.js'
  import { PAYS, drapeau } from '$lib/pays.js'
  import ProgrammePC from '$lib/ProgrammePC.svelte'
  import ReglagesHabillage from '$lib/ReglagesHabillage.svelte'
  import Habillages from '$lib/Habillages.svelte'
  import * as generique from '$lib/generique.js'
  import DepotVideo from '$lib/DepotVideo.svelte'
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
  const BLOCS = { pays: ['notre_pays'],
    sons: ['sons', 'volume_sons'],
    ouverture: ['ouverture_style', 'hymne_decalage_ms', 'hymne_tag', 'signature', 'fond_carte', 'zooms_maisons'] }
  let messageBloc = $state({})        // « Enregistré. » ou l'erreur, par bloc
  let enregistrement = $state('')     // le bloc dont l'envoi est en cours
  function prendre(reponse, bloc = null) {
    const r = reponse.reglages ?? reponse      // PUT/GET /api/reglages : { reglages: {…} } ; restaurer : le dictionnaire seul
    const de = (b) => !bloc || bloc === b
    tousReglages = r
    if (de('sons')) {
      sonsActifs = r.sons ?? true
      volumeSons = r.volume_sons ?? 70
      sons.regler(r)
    }
    if (de('pays')) notrePays = r.notre_pays ?? 'FR'
    if (de('ouverture')) {
      fondCarte = r.fond_carte ?? 'satellite'
      zoomsMaisons = r.zooms_maisons ?? false
      styleOuverture = r.ouverture_style ?? 'terre'
      decalageHymne = r.hymne_decalage_ms ?? 0
      tagHymne = r.hymne_tag ?? '12points'
      signature = r.signature ?? ''
    }
    charges = true
  }
  function brouillon(bloc) {
    if (bloc === 'pays') return { notre_pays: notrePays }
    if (bloc === 'sons') return { sons: sonsActifs, volume_sons: Number(volumeSons) }
    return { ouverture_style: styleOuverture, hymne_decalage_ms: Math.round(+decalageHymne || 0), hymne_tag: tagHymne, signature, fond_carte: fondCarte, zooms_maisons: zoomsMaisons }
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
  // 1.26 : le fond de carte de l'ouverture : satellite (photos IGN, Sentinel-2) ou dessin
  let fondCarte = $state('satellite')
  // 1.30 (demande du propriétaire du 19/12/2026) : exporter la configuration dans un fichier, et l'importer ailleurs (le bac
  // à sable par exemple) : réglages, sons, police et vidéo du générique ; l'import montre d'abord ce qui changerait
  let importVu = $state(null)          // { jeton, version, exporte_le, differences, fichiers }
  let importProgression = $state(-1)
  let importMessage = $state('')
  let importAttente = $state(false)
  const NOMS_SORTES = { sons: 'Son', polices: 'Police', videos: 'Vidéo' }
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
      await Promise.all([lireSons(), lireVideo(), lirePolice()])
      await sons.chargerFichiers()
    } catch (x) { importMessage = x.message } finally { importAttente = false }
  }
  async function annulerImport() {
    const j = importVu?.jeton
    importVu = null
    importMessage = 'Import annulé : rien n\'a changé.'
    try { await api.del(`/api/configuration/import/${j}`) } catch { /* déjà oublié */ }
  }
  function tailleLisible(o) { return o >= 1048576 ? `${Math.round(o / 1048576)} Mo` : `${Math.max(1, Math.round(o / 1024))} Ko` }
  // 1.28 : l'ouverture jouée (La Terre la nuit ou l'hymne), le recalage de l'hymne, le tag Immich des cartes postales
  let styleOuverture = $state('terre'), decalageHymne = $state(0), tagHymne = $state('12points'), signature = $state('')
  // 1.30 (choix du propriétaire du 19/12/2026) : l'hymne est la seule ouverture ; « La Terre la nuit » revient en choix avec
  // la variable DOUZE_POINTS_TERRE_EN_CHOIX=1 de la stack (explication dépliable en bas de la page)
  let terreEnChoix = $derived(!!session?.terre_en_choix)      // GET /api/session (pas un réglage)
  let hymneJoue = $derived(!terreEnChoix || styleOuverture === 'hymne')
  // 1.75 : le repli, ou un fichier pour chacune des trois émissions
  const joue = (de) => listeSons.some((x) => x.nom === de && x.fichier) || PAR_EMISSION.every((e) => listeSons.some((x) => x.nom === `${de}_${e.cle}` && x.fichier))
  let hymnePresent = $derived(joue('hymne'))
  // 1.27 : ouverture « Terre la nuit » : zooms un par un sur chaque maison (non par défaut)
  let zoomsMaisons = $state(false)
  // 1.12 : notre pays, noté et classé mais sans points (vide : aucun)
  let notrePays = $state('FR')
  // 1.11.0 : les sons sur la télé : oui / non, un volume, et chaque son remplaçable par un fichier
  let sonsActifs = $state(true)
  let volumeSons = $state(70)
  let listeSons = $state([])
  let sonsMessage = $state('')
  // 1.34.2 : le message s'affiche sur la ligne du son concerné (avant : sous la liste, hors de l'écran) ; vide : sous la liste
  let sonsMessageDe = $state(''), sonsErreur = $state(false)
  let enCours = $state('')          // le son dont un fichier part
  // 1.29.1 (demande du propriétaire du 19/12/2026) : la liste des sons s'affiche ou se masque (masquée à l'ouverture)
  let voirSons = $state(false)
  const sonsDeBase = $derived(listeSons.filter((s) => !s.emission))
  const parEmission = (de) => listeSons.filter((s) => s.emission && s.de === de)
  const deposes = (de) => parEmission(de).filter((s) => s.fichier).length
  function libelle(nom) {
    const [de, e] = separer(nom)
    return (sons.LIBELLES[de] ?? de) + (e ? ` · ${nomEmission(e)}` : '')
  }
  async function lireSons() { try { listeSons = await api.get('/api/sons') } catch (x) { sonsMessage = x.message } }
  async function remplacer(nom, ev) {
    const fichier = ev.currentTarget.files?.[0]
    ev.currentTarget.value = ''
    if (!fichier) return
    sonsMessage = ''; sonsMessageDe = nom; sonsErreur = false
    if (fichier.size > 5 * 1024 * 1024) { sonsMessage = 'Fichier trop lourd : 5 Mo au plus.'; sonsErreur = true; return }
    enCours = nom
    try {
      const octets = await fichier.arrayBuffer()
      try { await sons.decoder(octets) }          // avis du conseil : un fichier illisible ici est refusé avant l'envoi
      catch { throw new Error(`« ${fichier.name} » ne se lit pas dans ce navigateur : rien n'est envoyé.`) }
      const titre = fichier.name.replace(/\.[a-z0-9]{2,4}$/i, '').replaceAll('_', ' ')
      const r = await fetch(`/api/sons/${nom}?${new URLSearchParams({ titre })}`, { method: 'PUT', credentials: 'same-origin', body: octets,
        headers: { 'Content-Type': fichier.type || 'application/octet-stream' } })
      if (!r.ok) throw new Error((await r.json().catch(() => null))?.detail || `Le serveur a répondu ${r.status}.`)
      sons.oublier(nom)
      await sons.chargerFichiers()
      sonsMessage = `${separer(nom)[1] ? nomEmission(separer(nom)[1]) : libelle(nom)} : remplacé par « ${fichier.name} ».${['hymne', 'devoilement'].includes(separer(nom)[0]) && separer(nom)[1] ? ' Il joue avec le calage du repli tant que tu ne le cales pas (Réglages › Calage).' : ''}`
      await lireSons()
    } catch (x) { sonsMessage = x.message; sonsErreur = true } finally { enCours = '' }
  }
  // 1.41 (demande du propriétaire du 23/12/2026) : tous les fichiers déposés pour un son sont gardés ; on passe de l'un à
  // l'autre, on écoute avant de choisir. Une seule écoute à la fois.
  let ecoute = null, ecouteDe = $state('')
  function arreterEcoute() { ecoute?.pause(); ecoute = null; ecouteDe = '' }
  onDestroy(arreterEcoute)
  function ecouterGarde(nom, g) {
    const meme = ecouteDe === g.id
    arreterEcoute()
    if (meme) return
    ecoute = new Audio(`/api/sons/${nom}/gardes/${g.id}`)
    ecoute.volume = volumeSons / 100
    ecouteDe = g.id
    ecoute.onended = arreterEcoute
    ecoute.play().catch(() => { sonsMessage = 'Ce fichier ne se lit pas dans ce navigateur.'; sonsMessageDe = nom; sonsErreur = true; arreterEcoute() })
  }
  // 1.75 : le fichier d'une émission s'écoute tel quel ; le repli passe par lib/sons.js, comme sur la télé
  function ecouterFichier(s) {
    if (!s.emission) { sons.ecouterSon(s.nom); return }
    const meme = ecouteDe === s.nom
    arreterEcoute()
    if (meme) return
    ecoute = new Audio(`/api/sons/${s.nom}?v=${s.version}`)
    ecoute.volume = volumeSons / 100
    ecouteDe = s.nom
    ecoute.onended = arreterEcoute
    ecoute.play().catch(() => { sonsMessage = 'Ce fichier ne se lit pas dans ce navigateur.'; sonsMessageDe = s.nom; sonsErreur = true; arreterEcoute() })
  }
  async function surGarde(nom, g, supprimer = false) {
    sonsMessage = ''; sonsMessageDe = nom; sonsErreur = false; enCours = nom; arreterEcoute()
    try {
      const r = await fetch(`/api/sons/${nom}/gardes/${g.id}${supprimer ? '' : '/choisir'}`, { method: supprimer ? 'DELETE' : 'POST', credentials: 'same-origin' })
      if (!r.ok) throw new Error((await r.json().catch(() => null))?.detail || `Le serveur a répondu ${r.status}.`)
      if (!supprimer) { sons.oublier(nom); await sons.chargerFichiers() }
      sonsMessage = supprimer ? `« ${g.titre} » supprimé.` : `${libelle(nom)} : c'est maintenant « ${g.titre} ».`
      await lireSons()
    } catch (x) { sonsMessage = x.message; sonsErreur = true } finally { enCours = '' }
  }
  async function revenir(nom) {
    sonsMessage = ''; sonsMessageDe = nom; sonsErreur = false
    try {
      const r = await fetch(`/api/sons/${nom}`, { method: 'DELETE', credentials: 'same-origin' })
      if (!r.ok) throw new Error(`Le serveur a répondu ${r.status}.`)
      sons.oublier(nom)
      await sons.chargerFichiers()
      sonsMessage = `${libelle(nom)} : ${separer(nom)[1] ? 'le repli est joué, le fichier reste dans la liste' : sons.SANS_FABRIQUE.has(nom) ? 'plus de fichier joué, il reste dans la liste' : "de nouveau le son de l'appli"}.`
      await lireSons()
    } catch (x) { sonsMessage = x.message; sonsErreur = true }
  }
  // 1.21 : la vidéo du générique de l'ouverture « tout le monde est là » (mp4 ou webm, 400 Mo au plus), envoyée en
  // flux avec sa progression ; et « Essayer l'ouverture » (avec les invités et les lieux d'une soirée, ou inventés)
  let videos = $state([]), videoMessage = $state('')            // { nom, fichier, taille, format, version }
  const videoDe = (nom) => videos.find((v) => v.nom === nom)
  // 1.28 : la police de l'hymne (Arsenica, payante : le fichier de l'hôte, gardé sur le NAS ; sinon Gloock)
  let police = $state(null), policeMessage = $state('')
  async function lirePolice() { try { police = (await api.get('/api/polices')).hymne } catch { police = null } }
  async function deposerPolice(ev) {
    const fichier = ev.currentTarget.files?.[0]
    ev.currentTarget.value = ''
    if (!fichier) return
    policeMessage = ''
    try {
      const r = await fetch('/api/polices/hymne', { method: 'PUT', body: fichier, credentials: 'same-origin' })
      const corps = await r.json().catch(() => ({}))
      if (!r.ok) throw new Error(corps.detail || `Le serveur a répondu ${r.status}.`)
      policeMessage = 'Police déposée.'
    } catch (x) { policeMessage = x.message }
    lirePolice()
  }
  async function retirerPolice() { try { await api.del('/api/polices/hymne'); policeMessage = 'Police retirée : Gloock.' } catch (x) { policeMessage = x.message } lirePolice() }
  async function lireVideo() { try { videos = await api.get('/api/videos') } catch (x) { videoMessage = x.message } }
  // 1.72 (demande du propriétaire du 31/12/2026) : un générique par émission, et celui de repli
  const repli = $derived(videoDe('generique')?.fichier)
  const GENERIQUES = [
    { nom: 'generique_demi1', titre: 'Première demi-finale' }, { nom: 'generique_demi2', titre: 'Seconde demi-finale' },
    { nom: 'generique_finale', titre: 'Finale' }, { nom: 'generique', titre: 'Repli' }]
  let soirees = $state.raw([]), tousReglages = $state.raw({})          // 1.69.1 : pour « Un habillage » (lib/ReglagesHabillage.svelte)
  const lireSoirees = () => api.get('/api/soirees').then((r) => (soirees = r)).catch(() => {})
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
    hymne_reperes: 'Repères de l\'hymne', devoilement_reperes: 'Repères du dévoilement', carte_arrivee: 'Carte d\'arrivée', arrivees: 'Arrivées par habillage', devoilement_video: 'Dévoilement en vidéo', paroles_toutes: 'Traduire les paroles de toutes les éditions' }
  const nomReglage = (cle) => { const [de, e] = separer(cle); return NOMS[cle] ?? (NOMS[de] ? `${NOMS[de]} · ${nomEmission(e)}` : cle) }
  const PAS = { 1: 'au point', 0.5: 'au demi-point', 0.25: 'au quart de point' }
  const montrer = (cle, v) => (cle === 'pas_note' ? (PAS[v] ?? String(v)) : v === '' || v == null ? '(vide)' : String(v))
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
  onMount(() => { sons.pourEmission(''); lireEtat(); lire().catch((e) => (erreur = e.message)); lireSons(); lireVideo(); lirePolice(); lireSoirees() })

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

{#snippet ligneSon(s)}
        <li class="flex flex-wrap items-center gap-2 rounded-xl border px-3 py-2">
          <span class="min-w-0 flex-1 basis-48"><span class="block text-secondaire font-medium">{s.emission ? nomEmission(s.emission) : libelle(s.nom)}</span>
            <span class="block text-petit text-muted-foreground">{s.fichier ? `Fichier de l'hôte${s.nivele ? ', mis au niveau' : ''} (${Math.max(1, Math.round(s.taille / 1024))} Ko)` : s.emission ? (sonsDeBase.some((x) => x.nom === s.de && x.fichier) || !sons.SANS_FABRIQUE.has(s.de) ? 'Joue le repli' : 'Pas de fichier, et pas de repli') : sons.SANS_FABRIQUE.has(s.de) ? 'Aucun son tant que tu ne déposes pas de fichier' : 'Son de l\'appli'}</span></span>
          {#if !s.emission || s.fichier}<Button variant="outline" size="sm" onclick={() => ecouterFichier(s)} aria-label="Écouter : {libelle(s.nom)}">{ecouteDe === s.nom ? 'Arrêter' : 'Écouter'}</Button>{/if}
          <label class="remplacer">
            <input type="file" accept="audio/mpeg,audio/mp4,audio/x-m4a,audio/ogg,audio/wav,audio/x-wav,.mp3,.m4a,.ogg,.wav" class="sr-only"
                   aria-label="Remplacer par un fichier : {libelle(s.nom)}" disabled={!!enCours} onchange={(ev) => remplacer(s.nom, ev)} />
            <span>{enCours === s.nom ? 'Envoi…' : s.emission && !s.fichier ? 'Déposer un fichier' : 'Remplacer par un fichier'}</span>
          </label>
          {#if s.fichier}<Button variant="outline" size="sm" onclick={() => revenir(s.nom)} aria-label="{s.emission ? 'Revenir au repli' : sons.SANS_FABRIQUE.has(s.de) ? 'Ne plus utiliser' : "Revenir au son de l'appli"} : {libelle(s.nom)}">{s.emission ? 'Revenir au repli' : sons.SANS_FABRIQUE.has(s.de) ? 'Ne plus utiliser' : "Revenir au son de l'appli"}</Button>{/if}
          {#if s.gardes?.length > (s.fichier ? 1 : 0)}
            <!-- 1.41 : les fichiers gardés pour ce son ; celui qui joue est marqué -->
            <ul class="grid basis-full gap-1 border-t pt-2" aria-label="Fichiers gardés : {libelle(s.nom)}" data-gardes={s.nom}>
              {#each s.gardes as g (g.id)}
                <li class="flex flex-wrap items-center gap-2 text-secondaire">
                  <span class="min-w-0 flex-1 basis-40 truncate">{g.titre} {#if g.joue}<span class="rounded-full bg-primary/15 px-2 py-0.5 text-petit font-medium text-primary">Joué</span>{/if}</span>
                  <Button variant="ghost" size="sm" onclick={() => ecouterGarde(s.nom, g)} aria-label="{ecouteDe === g.id ? 'Arrêter' : 'Écouter'} : {g.titre}">{ecouteDe === g.id ? 'Arrêter' : 'Écouter'}</Button>
                  {#if !g.joue}
                    <Button variant="outline" size="sm" disabled={!!enCours} onclick={() => surGarde(s.nom, g)} aria-label="Utiliser : {g.titre}">Utiliser</Button>
                    <Button variant="ghost" size="sm" disabled={!!enCours} onclick={() => surGarde(s.nom, g, true)} aria-label="Supprimer : {g.titre}">Supprimer</Button>
                  {/if}
                </li>
              {/each}
            </ul>
          {/if}
          {#if sonsMessage && sonsMessageDe === s.nom}<p class="basis-full text-secondaire {sonsErreur ? 'text-destructive' : 'text-muted-foreground'}" role={sonsErreur ? 'alert' : 'status'} data-message-son={s.nom}>{sonsMessage}</p>{/if}
          {#if !s.emission && parEmission(s.nom).length}
            <!-- 1.75 : un fichier par émission, replié ; celui au-dessus sert de repli -->
            <details class="basis-full border-t pt-2" data-par-emission={s.nom}>
              <summary class="cursor-pointer text-secondaire text-muted-foreground">Un fichier par émission{deposes(s.nom) ? ` (${deposes(s.nom)} déposé${deposes(s.nom) > 1 ? 's' : ''})` : ''}</summary>
              <ul class="mt-2 grid gap-2" aria-label="Par émission : {libelle(s.nom)}">{#each parEmission(s.nom) as x (x.nom)}{@render ligneSon(x)}{/each}</ul>
            </details>
          {/if}
        </li>
{/snippet}

{#snippet enregistrerBloc(bloc)}
  <div class="mt-4 flex flex-wrap items-center gap-3">
    <Button onclick={() => enregistrer(bloc)} disabled={!charges || enregistrement === bloc} attente={enregistrement === bloc} data-enregistrer-bloc={bloc}>Enregistrer</Button>
    {#if messageBloc[bloc]}<span class="text-secondaire text-muted-foreground" role="status">{messageBloc[bloc]}</span>{/if}
  </div>
{/snippet}

<header class="mb-5">
  <h1 class="titre">Réglages</h1>
</header>

<h2 class="mb-1 text-intertitre font-semibold" data-partie="commun">Pour toutes les soirées</h2>
<p class="mb-4 text-secondaire text-muted-foreground">Vaut quel que soit l'habillage. Plus bas : ce qui dépend de l'habillage, puis la sauvegarde.</p>
<section class="rounded-2xl border bg-card p-5">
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

<section class="mt-4 rounded-2xl border bg-card p-5" aria-label="Notre pays">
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

<section class="mt-4 rounded-2xl border bg-card p-5">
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

<section class="mt-4 rounded-2xl border bg-card p-5" aria-label="Sons sur la télé">
  <!-- 1.11.0 : les sons, joués par la télé seulement (les téléphones des invités restent muets) -->
  <div role="group" aria-label="Sons">
    <div class="flex flex-wrap items-center gap-3">
      <h2 class="mr-auto text-intertitre font-semibold">Sons sur la télé</h2>
      <Interrupteur coche={sonsActifs} label="Sons sur la télé" disabled={!charges} onchange={(v) => (sonsActifs = v)} />
    </div>
    <p class="mt-1 text-secondaire text-muted-foreground">La musique d'attente et le sachet ont un son de l'appli ; l'hymne et le dévoilement attendent ton fichier. Chacun peut en avoir un par émission ; sinon le repli est joué (mp3, m4a, ogg ou wav, 5 Mo au plus). La télé a aussi son bouton haut-parleur pour couper d'un geste.</p>
    <label class="mt-3 flex items-center gap-3 text-secondaire">
      <span class="w-16 shrink-0">Volume</span>
      <input type="range" min="0" max="100" step="5" class="min-w-0 flex-1" bind:value={volumeSons} disabled={!charges || !sonsActifs}
             aria-label="Volume des sons" />
      <span class="chiffre w-10 text-right">{volumeSons}</span>
    </label>
    <Button variant="outline" class="mt-3 w-full justify-between" aria-expanded={voirSons} aria-controls="liste-sons" data-afficher-sons onclick={() => (voirSons = !voirSons)}>
      <span>{voirSons ? 'Masquer les sons' : 'Afficher les sons'} <span class="text-muted-foreground">({sonsDeBase.length})</span></span>
      <ChevronDown class="size-4 text-muted-foreground transition-transform {voirSons ? 'rotate-180' : ''}" aria-hidden="true" />
    </Button>
    {#if voirSons}
    <ul class="mt-3 grid gap-2" aria-label="Les sons" id="liste-sons">
      {#each sonsDeBase as s (s.nom)}{@render ligneSon(s)}{/each}
    </ul>
    {/if}
    {#if sonsMessage && !(voirSons && listeSons.some((s) => s.nom === sonsMessageDe))}<p class="mt-2 text-secondaire text-muted-foreground" role="status">{sonsMessage}</p>{/if}
  </div>
  {@render enregistrerBloc('sons')}
</section>

<section class="mt-4 rounded-2xl border bg-card p-5" aria-label="Ouverture de la soirée">
  <h2 class="text-intertitre font-semibold">Ouverture « tout le monde est là »</h2>
  {#if terreEnChoix}
    <p class="mt-1 text-secondaire text-muted-foreground">Quand le dernier invité arrive, la télé joue le générique, puis l'ouverture choisie ci-dessous, avant le mode d'emploi.</p>
  {:else}
    <p class="mt-1 text-secondaire text-muted-foreground">Quand le dernier invité arrive, la télé joue le générique, puis l'hymne : le son « Hymne d'ouverture » (Sons sur la télé) ; « Ce soir », le nom de la soirée, le drapeau du pays hôte, le logo, « En compétition ce soir », le défilé des pays (un par mesure ; Big 5 et pays hôte regroupés s'il le faut, musique allongée ou raccourcie sinon), les invités avec leurs photos « carte postale », la photo de l'apéro, puis le 12. Ensuite, le mode d'emploi.</p>
    {#if !hymnePresent}
      <p class="mt-2 rounded-xl border border-destructive/60 px-3 py-2 text-secondaire" role="alert" data-hymne-manquant>Hymne manquant : sans le son « Hymne d'ouverture », la télé passe directement au mode d'emploi (pas d'ouverture). Dépose-le dans Sons sur la télé.</p>
    {/if}
  {/if}
  <h3 class="mt-4 text-secondaire font-medium">Générique (vidéo)</h3>
  <p class="mt-1 text-petit text-muted-foreground">La télé joue celui de l'émission de la soirée. S'il n'est pas déposé, ou pour une soirée hors demi-finales et finale, elle joue celui de repli.</p>
  <div class="mt-2 grid gap-2" data-generiques>
    {#each GENERIQUES as g (g.nom)}
      <DepotVideo {...g} video={videoDe(g.nom)} onchange={lireVideo} depose="servira de générique."
        vide={g.nom === 'generique' ? (terreEnChoix ? "Aucune vidéo : l'ouverture commence par la carte" : "Aucune vidéo : l'ouverture commence par l'hymne") : repli ? 'Aucune vidéo : le repli est joué' : 'Aucune vidéo, et pas de repli'}
        retire={g.nom === 'generique' ? 'Générique de repli retiré.' : repli ? 'Générique retiré : le repli est joué.' : 'Générique retiré.'} />
    {/each}
  </div>
  <p class="mt-1 text-petit text-muted-foreground">mp4 ou webm, 400 Mo au plus. Gardées sur le NAS, jamais sauvegardées avec les réglages.</p>
  <fieldset class="mt-3 min-w-0 rounded-xl border px-3 py-2" data-style-ouverture>
    <legend class="px-1 text-secondaire font-medium">{terreEnChoix ? 'Après le générique' : "L'hymne"}</legend>
    {#if terreEnChoix}
    <div class="flex flex-wrap gap-x-4 gap-y-1">
      <label class="flex items-center gap-2 text-secondaire"><input type="radio" name="style-ouverture" value="terre" checked={styleOuverture === 'terre'}
        onchange={() => (styleOuverture = 'terre')} /> La Terre la nuit</label>
      <label class="flex items-center gap-2 text-secondaire"><input type="radio" name="style-ouverture" value="hymne" checked={styleOuverture === 'hymne'}
        onchange={() => (styleOuverture = 'hymne')} /> L'hymne</label>
    </div>
    <p class="mt-1 text-petit text-muted-foreground">L'hymne : le son « Hymne d'ouverture » (Sons sur la télé) ; « Ce soir », le nom et le logo de la soirée, le défilé des drapeaux (un pays par mesure ; Big 5 et pays hôte regroupés s'il le faut, musique allongée ou raccourcie sinon), les invités avec leurs photos « carte postale », la photo de l'apéro, puis le 12. Sans fichier déposé : la Terre la nuit.</p>
    {/if}
    {#if hymneJoue}
      <div class="mt-2 grid gap-2 sm:grid-cols-2">
        <label class="grid gap-1 text-secondaire">Décalage des affichages (ms)
          <input class="saisie" type="number" step="10" min="-5000" max="5000" bind:value={decalageHymne} data-decalage-hymne /></label>
        <label class="grid gap-1 text-secondaire">Tag Immich des cartes postales
          <input class="saisie" type="text" maxlength="60" bind:value={tagHymne} data-tag-hymne /></label>
        <!-- 1.67 -->
        <label class="grid gap-1 text-secondaire sm:col-span-2">Signature, en bas du « 12 »
          <input class="saisie" type="text" maxlength="90" placeholder="Sur une idée de …, réalisation …" bind:value={signature} data-signature /></label>
      </div>
      <div class="mt-2 flex flex-wrap items-center gap-2 rounded-xl border px-3 py-2">
        <span class="min-w-0 flex-1 basis-48"><span class="block text-secondaire font-medium">Police des textes</span>
          <span class="block text-petit text-muted-foreground" data-police-etat>{police?.fichier ? `Police de l'hôte (${police.format})` : 'Gloock (libre, dans l\'appli)'}</span></span>
        <label class="remplacer">
          <input type="file" accept=".woff2,.woff,.otf,.ttf,font/woff2,font/woff,font/otf,font/ttf" class="sr-only" aria-label="Déposer la police de l'hymne"
                 onchange={deposerPolice} data-police-fichier />
          <span>{police?.fichier ? 'Remplacer la police' : 'Déposer une police'}</span>
        </label>
        {#if police?.fichier}<BoutonMaintenu forme="bouton" nom="Retirer la police" onconfirme={retirerPolice} />{/if}
      </div>
      <p class="mt-1 text-petit text-muted-foreground">Arsenica (Zetafonts, l'Eurovision 2022) : la version d'essai (licence CC BY-NC, usage privé, crédit affiché à la fin de l'hymne) ou une licence achetée ; gardée sur le NAS, jamais dans l'appli. Fichier conseillé : ArsenicaTrial-Medium.ttf (lisible de loin) ; les chiffres restent en Gloock (barrés dans la version d'essai). woff2, woff, otf ou ttf, 5 Mo au plus.{#if policeMessage}{' '}{policeMessage}{/if}</p>
      <p class="mt-1 text-petit text-muted-foreground">Positif : les affichages arrivent plus tard. Photos « carte postale » : celles du tag où Immich reconnaît l'invité (sa fiche carnet liée à Immich), tirées au hasard. Le film est à refaire après un changement.</p>
    {/if}
  </fieldset>
  {#if terreEnChoix}
  <fieldset class="mt-3 min-w-0 rounded-xl border px-3 py-2" data-fond-carte>
    <legend class="px-1 text-secondaire font-medium">Fond de carte</legend>
    <div class="flex flex-wrap gap-x-4 gap-y-1">
      <label class="flex items-center gap-2 text-secondaire"><input type="radio" name="fond-carte" value="satellite" checked={fondCarte === 'satellite'}
        onchange={() => (fondCarte = 'satellite')} /> Satellite</label>
      <label class="flex items-center gap-2 text-secondaire"><input type="radio" name="fond-carte" value="dessin" checked={fondCarte === 'dessin'}
        onchange={() => (fondCarte = 'dessin')} /> Dessin</label>
    </div>
    <p class="mt-1 text-petit text-muted-foreground">La Terre la nuit, puis la carte de la France en nuit. Satellite : photos aériennes de l'IGN (jusqu'aux toits), assombries. Dessin : le plan OpenStreetMap en sombre. Changer de fond : le film est à refaire.</p>
    <label class="mt-2 flex items-center gap-2 text-secondaire" data-zooms-maisons>
      <input type="checkbox" bind:checked={zoomsMaisons} />
      Zooms un par un sur la maison de chaque invité
    </label>
    <p class="mt-1 text-petit text-muted-foreground">Avant la vue de toutes les maisons (3,5 s par lieu au plus, pris sur le temps des pays : l'ouverture dure toujours une minute). Le film est à refaire.</p>
  </fieldset>
  {/if}
  <h3 class="mt-4 text-secondaire font-medium">Mode d'emploi en chanson (vidéo)</h3>
  <p class="mt-1 text-petit text-muted-foreground">Quand tout le monde est là, elle remplace le mode d'emploi et « Tout le monde est là ». À sa dernière image, le générique part tout seul.</p>
  <p class="mt-1 text-petit text-muted-foreground">La télé joue celui de l'émission de la soirée, sinon celui de repli.</p>
  <div class="mt-2 grid gap-2" data-modes-emploi>
    {#each [...PAR_EMISSION.map((e) => ({ nom: `mode_emploi_${e.cle}`, titre: e.nom })), { nom: 'mode_emploi', titre: 'Repli' }] as m (m.nom)}
      {@const secours = m.nom !== 'mode_emploi' && videoDe('mode_emploi')?.fichier}
      <DepotVideo {...m} video={videoDe(m.nom)} onchange={lireVideo} depose="servira de mode d'emploi."
        vide={secours ? 'Aucune vidéo : le repli est joué' : "Aucune vidéo : le mode d'emploi dessiné, puis le décompte"}
        retire={secours ? 'Retirée : le repli est joué.' : "Retirée : le mode d'emploi dessiné et le décompte reviennent."} />
    {/each}
  </div>
  {@render enregistrerBloc('ouverture')}
  {#if videoMessage}<p class="mt-2 text-secondaire text-muted-foreground" role="status">{videoMessage}</p>{/if}
</section>

<section class="mt-4 rounded-2xl border bg-card p-5" aria-label="Paroles">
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
<section class="mt-4 rounded-2xl border bg-card p-5" aria-label="Dévoilement">
  <h2 class="text-intertitre font-semibold">Dévoilement</h2>
  <p class="mt-1 text-secondaire text-muted-foreground">Tout passe seul, au rythme de la musique du dévoilement : « Stop voting », le jury, le public (son temps est partagé entre les pays), la révélation, la remontée du dernier pays, le vainqueur, le podium, puis la musique d'attente sur les jumeaux. L'hôte garde Pause, Revenir et Suivant. Les temps se changent dans la section Calage, juste en dessous ; l'essai est plus bas, avec l'habillage de ton choix.</p>
  <!-- 1.70 : la vidéo préparée pendant l'émission ; enregistré au toucher : c'est le retour arrière du soir même -->
  <label class="mt-3 flex min-h-11 cursor-pointer items-center gap-3 rounded-xl border px-3 py-2" data-devoilement-video>
    <input type="checkbox" class="size-5 shrink-0 accent-primary" checked={tousReglages.devoilement_video !== false} disabled={!charges} onchange={basculerVideo} />
    <span><span class="block text-secondaire font-medium">Jouer le dévoilement en vidéo</span>
      <span class="block text-petit text-muted-foreground">Le PC la prépare dès que tous les classements sont là ; la télécommande dit quand elle est prête. Pas prête, ou décochée : le dévoilement passe en direct.</span></span>
  </label>
  {#if videoErreur}<p class="mt-2 text-secondaire" role="alert">{videoErreur}</p>{/if}
  {#if charges && listeSons.length && !joue('devoilement')}
    <p class="mt-2 rounded-xl border px-3 py-2 text-secondaire" data-musique-manquante>Pas encore de musique : dépose le son « Musique du dévoilement » (Sons sur la télé, plus haut). Sans elle, les temps sont les mêmes, avec les sons de l'appli.</p>
  {/if}
</section>
<!-- 1.41 (demande du propriétaire du 23/12/2026) : une section pour les deux pages de calage -->
<section class="mt-4 rounded-2xl border bg-card p-5" aria-label="Calage">
  <h2 class="text-intertitre font-semibold">Calage</h2>
  <p class="mt-1 text-secondaire text-muted-foreground">Quand tu changes de musique : écouter, taper le rythme et faire glisser chaque écran à sa place sur le morceau. Chaque émission a son calage ; sans lui, elle prend celui du repli.</p>
  <ul class="mt-3 grid gap-2 sm:grid-cols-2" aria-label="Pages de calage">
    <li class="rounded-xl border px-3 py-3"><span class="block text-secondaire font-medium">L'hymne d'ouverture</span>
      <span class="mt-1 block text-petit text-muted-foreground">« Ce soir », le défilé, les invités, le 12. Le film est à refaire après un changement.</span>
      <a class="bouton-lien mt-2" href="#/reglages/calage" data-ouvrir-calage>Ouvrir le calage de l'hymne</a></li>
    <li class="rounded-xl border px-3 py-3"><span class="block text-secondaire font-medium">Le dévoilement</span>
      <span class="mt-1 block text-petit text-muted-foreground">« Stop voting », le jury, le public, la révélation, la remontée, le vainqueur, le podium.</span>
      <a class="bouton-lien mt-2" href="#/reglages/calage-devoilement" data-ouvrir-calage-devoilement>Ouvrir le calage du dévoilement</a></li>
  </ul>
</section>

<h2 class="mt-8 text-intertitre font-semibold" data-partie="habillage">Selon l'habillage</h2>
<ReglagesHabillage reglages={tousReglages} {charges} {soirees} {lireSoirees} hymneManque={!terreEnChoix && !hymnePresent} {terreEnChoix}
  onenregistre={(r) => { tousReglages = r.reglages ?? r; journal?.lire() }} />

<Habillages onchange={() => journal?.lire()} />

<h2 class="mt-8 text-intertitre font-semibold" data-partie="sauvegarde">Sauvegarde et état</h2>
<section class="mt-4 rounded-2xl border bg-card p-5" aria-label="Exporter ou importer la configuration">
  <h2 class="text-intertitre font-semibold">Exporter ou importer la configuration</h2>
  <p class="mt-1 text-secondaire text-muted-foreground">Un fichier zip avec les réglages, les sons déposés, la police de l'hymne et la vidéo du générique, pour les remettre ailleurs (le bac à sable par exemple). Ni soirée, ni invité, ni note, ni adresse de webhook. Le fichier reste privé : il contient une police et une vidéo sous droits.</p>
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
        <Repliable class="mt-2" titre="Ce que l'import changerait" nombre={importVu.differences.length + importVu.fichiers.length + (importVu.habillages?.length ?? 0)}>
        <ul class="grid gap-1 p-2 text-secondaire" aria-label="Ce que l'import changerait">
          {#each importVu.differences as d (d.cle)}
            <li><span class="font-medium">{nomReglage(d.cle)}</span> <span class="text-muted-foreground">{montrer(d.cle, d.actuel)} → <span class="text-foreground">{montrer(d.cle, d.sauve)}</span></span></li>
          {/each}
          {#each importVu.habillages ?? [] as h, i (i)}<li><span class="font-medium">Habillage : {h}</span> <span class="text-muted-foreground">nouveau ici</span></li>{/each}
          {#each importVu.fichiers as f (f.sorte + f.nom)}
            <li><span class="font-medium">{NOMS_SORTES[f.sorte]} : {f.sorte === 'sons' ? libelle(f.nom) : f.sorte === 'polices' ? 'police de l\'hymne' : 'générique'}</span>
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

<section class="mt-4 rounded-2xl border bg-card p-5">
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

<section class="mt-4 rounded-2xl border bg-card p-5" aria-label="État">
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
      <li>Revenir ici : la section « Ouverture » propose de nouveau « La Terre la nuit » ou « L'hymne », avec le fond de carte et les zooms sur les maisons.</li>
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
