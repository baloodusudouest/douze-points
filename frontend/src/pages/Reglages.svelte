<script>
  import Repliable from '$lib/components/Repliable.svelte'
  // « Réglages » : ce qui n'est pas un service. Toujours en bas : la version et la déconnexion.
  import { onMount } from 'svelte'
  import { api } from '$lib/api.js'
  import { Button } from '$lib/components/ui/button/index.js'
  import * as sons from '$lib/sons.js'
  import { PAYS, drapeau } from '$lib/pays.js'
  import Sachet from '$lib/Sachet.svelte'
  import OuvertureSoiree from '$lib/OuvertureSoiree.svelte'
  import * as generique from '$lib/generique.js'
  let { session, deconnecter } = $props()
  // 1.16 : « Essayer l'arrivée » joue l'ouverture du sachet avec un invité inventé, sur cet appareil
  let essai = $state(0)

  let concours = $state([])
  let invites = $state([])
  let nom = $state('')
  let erreur = $state('')

  async function lire() {
    concours = (await api.get('/api/concours')).filter((c) => c.actif)
    invites = (await api.get('/api/invites')).filter((i) => i.actif)
    prendre(await api.get('/api/reglages'))
  }
  let pasNote = $state(0.5)
  let webhook = $state('')
  let webhookMessage = $state('')
  let webhookErreur = $state('')
  let charges = $state(false)      // le champ attend les réglages lus avant d'être modifiable
  function prendre(r) {
    pasNote = r.pas_note
    webhook = r.ha_webhook ?? ''
    for (const e of ETAPES) temps[e.cle] = r[e.cle] ?? temps[e.cle]
    auto = r.devoilement_auto ?? true
    sonsActifs = r.sons ?? true
    volumeSons = r.volume_sons ?? 70
    notrePays = r.notre_pays ?? 'FR'
    lumieres = r.lumieres_salon ?? true
    fondCarte = r.fond_carte ?? 'satellite'
    zoomsMaisons = r.zooms_maisons ?? false
    styleOuverture = r.ouverture_style ?? 'terre'
    decalageHymne = r.hymne_decalage_ms ?? 0
    tagHymne = r.hymne_tag ?? '12points'
    sons.regler(r)
    charges = true
  }
  // 1.26 : le fond de carte de l'ouverture : satellite (photos IGN, Sentinel-2) ou dessin
  let fondCarte = $state('satellite')
  let fondErreur = $state('')
  async function reglerFond(v) {
    fondErreur = ''
    try { prendre(await api.put('/api/reglages', { fond_carte: v })) } catch (x) { fondErreur = x.message; prendre(await api.get('/api/reglages')) }
  }
  // 1.30 (demande de Julien du 19/12/2026) : exporter la configuration dans un fichier, et l'importer ailleurs (le bac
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
  let styleOuverture = $state('terre'), decalageHymne = $state(0), tagHymne = $state('12points')
  // 1.30 (choix de Julien du 19/12/2026) : l'hymne est la seule ouverture ; « La Terre la nuit » revient en choix avec
  // la variable DOUZE_POINTS_TERRE_EN_CHOIX=1 de la stack (explication dépliable en bas de la page)
  let terreEnChoix = $derived(!!session?.terre_en_choix)      // GET /api/session (pas un réglage)
  let hymneJoue = $derived(!terreEnChoix || styleOuverture === 'hymne')
  let hymnePresent = $derived(listeSons.some((x) => x.nom === 'hymne' && x.fichier))
  async function reglerOuverture(corps) {
    fondErreur = ''
    try { prendre(await api.put('/api/reglages', corps)) } catch (x) { fondErreur = x.message; prendre(await api.get('/api/reglages')) }
  }
  // 1.27 : ouverture « Terre la nuit » : zooms un par un sur chaque maison (non par défaut)
  let zoomsMaisons = $state(false)
  async function reglerZooms(v) {
    fondErreur = ''
    try { prendre(await api.put('/api/reglages', { zooms_maisons: v })) } catch (x) { fondErreur = x.message; prendre(await api.get('/api/reglages')) }
  }
  // 1.15 : les lumières du salon suivent le dévoilement (webhook de Home Assistant)
  let lumieres = $state(true)
  let lumieresErreur = $state('')
  async function reglerLumieres(v) {
    lumieresErreur = ''
    try { prendre(await api.put('/api/reglages', { lumieres_salon: v })) } catch (x) { lumieresErreur = x.message; prendre(await api.get('/api/reglages')) }
  }
  // 1.12 : notre pays, noté et classé mais sans points (vide : aucun)
  let notrePays = $state('FR')
  let paysErreur = $state('')
  async function reglerPays(v) {
    paysErreur = ''
    try { prendre(await api.put('/api/reglages', { notre_pays: v })) } catch (x) { paysErreur = x.message; prendre(await api.get('/api/reglages')) }
  }
  // 1.11.0 : les sons sur la télé : oui / non, un volume, et chaque son remplaçable par un fichier
  let sonsActifs = $state(true)
  let volumeSons = $state(70)
  let listeSons = $state([])
  let sonsMessage = $state('')
  let enCours = $state('')          // le son dont un fichier part
  // 1.29.1 (demande de Julien du 19/12/2026) : la liste des sons s'affiche ou se masque (masquée à l'ouverture)
  let voirSons = $state(false)
  async function lireSons() { try { listeSons = await api.get('/api/sons') } catch (x) { sonsMessage = x.message } }
  async function reglerSons(corps) {
    sonsMessage = ''
    try { prendre(await api.put('/api/reglages', corps)) } catch (x) { sonsMessage = x.message; prendre(await api.get('/api/reglages')) }
  }
  async function remplacer(nom, ev) {
    const fichier = ev.currentTarget.files?.[0]
    ev.currentTarget.value = ''
    if (!fichier) return
    sonsMessage = ''
    if (fichier.size > 5 * 1024 * 1024) { sonsMessage = 'Fichier trop lourd : 5 Mo au plus.'; return }
    enCours = nom
    try {
      const octets = await fichier.arrayBuffer()
      try { await sons.decoder(octets) }          // avis du conseil : un fichier illisible ici est refusé avant l'envoi
      catch { throw new Error(`« ${fichier.name} » ne se lit pas dans ce navigateur : rien n'est envoyé.`) }
      const r = await fetch(`/api/sons/${nom}`, { method: 'PUT', credentials: 'same-origin', body: octets,
        headers: { 'Content-Type': fichier.type || 'application/octet-stream' } })
      if (!r.ok) throw new Error((await r.json().catch(() => null))?.detail || `Le serveur a répondu ${r.status}.`)
      sons.oublier(nom)
      await sons.chargerFichiers()
      sonsMessage = `${sons.LIBELLES[nom]} : remplacé par « ${fichier.name} ».`
      await lireSons()
    } catch (x) { sonsMessage = x.message } finally { enCours = '' }
  }
  async function revenir(nom) {
    sonsMessage = ''
    try {
      const r = await fetch(`/api/sons/${nom}`, { method: 'DELETE', credentials: 'same-origin' })
      if (!r.ok) throw new Error(`Le serveur a répondu ${r.status}.`)
      sons.oublier(nom)
      await sons.chargerFichiers()
      sonsMessage = `${sons.LIBELLES[nom]} : de nouveau le son de l'appli.`
      await lireSons()
    } catch (x) { sonsMessage = x.message }
  }
  // 1.21 : la vidéo du générique de l'ouverture « tout le monde est là » (mp4 ou webm, 400 Mo au plus), envoyée en
  // flux avec sa progression ; et « Essayer l'ouverture » (avec les invités et les lieux d'une soirée, ou inventés)
  const VIDEO_MAX = 400 * 1024 * 1024
  let video = $state(null)            // { fichier, taille, format, version }
  let videoMessage = $state('')
  let videoProgression = $state(-1)   // 0 → 100 pendant l'envoi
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
  async function lireVideo() { try { video = (await api.get('/api/videos'))[0] } catch (x) { videoMessage = x.message } }
  function deposerVideo(ev) {
    const fichier = ev.currentTarget.files?.[0]
    ev.currentTarget.value = ''
    if (!fichier) return
    videoMessage = ''
    if (fichier.size > VIDEO_MAX) { videoMessage = 'Vidéo trop lourde : 400 Mo au plus.'; return }
    videoProgression = 0
    const xhr = new XMLHttpRequest()
    xhr.open('PUT', '/api/videos/generique')
    xhr.withCredentials = true
    xhr.setRequestHeader('Content-Type', fichier.type || 'application/octet-stream')
    xhr.upload.onprogress = (e) => { if (e.lengthComputable) videoProgression = Math.round((e.loaded / e.total) * 100) }
    xhr.onload = async () => {
      videoProgression = -1
      if (xhr.status >= 200 && xhr.status < 300) videoMessage = `Générique remplacé par « ${fichier.name} ».`
      else { let d = ''; try { d = JSON.parse(xhr.responseText).detail } catch { /* rien */ } videoMessage = d || `Le serveur a répondu ${xhr.status}.` }
      await lireVideo()
    }
    xhr.onerror = () => { videoProgression = -1; videoMessage = "L'envoi a échoué : rien n'est remplacé." }
    xhr.send(fichier)
  }
  async function retirerVideo() {
    videoMessage = ''
    try {
      const r = await fetch('/api/videos/generique', { method: 'DELETE', credentials: 'same-origin' })
      if (!r.ok) throw new Error(`Le serveur a répondu ${r.status}.`)
      videoMessage = "Générique retiré : l'ouverture commence par la carte."
      await lireVideo()
    } catch (x) { videoMessage = x.message }
  }
  let soireesEssai = $state([])
  let soireeEssai = $state(0)
  let essaiOuverture = $state(null)    // données de GET /api/ouverture/essai
  let essaiMessage = $state('')
  async function lireSoireesEssai() {
    try { soireesEssai = (await api.get('/api/soirees')).filter((x) => ['brouillon', 'ouverte'].includes(x.etat)) } catch { /* plus tard */ }
  }
  async function essayerOuverture() {
    essaiMessage = ''
    if (!terreEnChoix && !hymnePresent) { essaiMessage = "Pas d'ouverture sans l'hymne : dépose le son « Hymne d'ouverture » (Dévoilement › Sons)."; return }
    generique.amorcer()
    try { essaiOuverture = await api.get(`/api/ouverture/essai${soireeEssai ? `?soiree_id=${soireeEssai}` : ''}`) } catch (x) { essaiMessage = x.message }
  }
  function bilanEssai(d) {
    const places = d.groupes.reduce((n, gr) => n + gr.invites.length, 0)
    return `${d.pays.length} pays, ${d.invites.length} invité(s) : ${places} placé(s) sur ${d.groupes.length} lieu(x), ${d.sans_lieu.length} posé(s) chez nous` +
      (d.chez_moi ? '.' : ' ; « Ma fiche » de carnet sans point : arrivée au centre de notre pays.')
  }
  // 1.9 : le dévoilement, manuel (tout au toucher) ou automatique, et le temps de chaque étape (choix de Julien)
  const ETAPES = [
    { cle: 'duree_depart', nom: 'Départ', aide: 'de l\'écran d\'attente au top 5 du jury', min: 2, max: 600 },
    { cle: 'duree_jury', nom: 'Jury', aide: 'le top 5, tous les points du jury d\'un coup', min: 2, max: 600 },
    { cle: 'duree_public', nom: 'Public', aide: 'chaque pays, jusqu\'à l\'avant-dernier', min: 2, max: 120 },
    { cle: 'duree_revelation', nom: 'Révélation', aide: 'durée maximum de la remontée du dernier pays', min: 5, max: 300 },
    { cle: 'duree_podium', nom: 'Podium', aide: 'puis l\'écran des jumeaux', min: 2, max: 600 },
    { cle: 'duree_selfie', nom: 'Selfie d\'un duo en grand', aide: 'avant qu\'il se range dans sa carte', min: 2, max: 60 },
    { cle: 'duree_mode_emploi', nom: 'Mode d\'emploi sur la télé', aide: 'quand tout le monde est là', min: 5, max: 600 },
  ]
  let auto = $state(true)
  let temps = $state({ duree_depart: 10, duree_jury: 15, duree_public: 5, duree_revelation: 60, duree_podium: 15, duree_selfie: 6, duree_mode_emploi: 30 })
  let tempsMessage = $state('')
  async function reglerAuto(v) {
    erreur = ''
    try { prendre(await api.put('/api/reglages', { devoilement_auto: v })) } catch (x) { erreur = x.message }
  }
  async function reglerTemps(cle) {
    tempsMessage = ''
    const v = Number(temps[cle])
    try { prendre(await api.put('/api/reglages', { [cle]: v })); tempsMessage = 'Enregistré.' }
    catch (x) { tempsMessage = x.message; prendre(await api.get('/api/reglages')) }
  }
  // 1.5 : reprise de toutes les soirées dévoilées vers carnet (fiche et coffre Contacts)
  let carnetMessage = $state('')
  async function envoyerCarnet() {
    carnetMessage = 'Envoi…'
    try {
      const r = await api.post('/api/carnet/envoyer', {})
      carnetMessage = `${r.envoyees} soirée(s) sur ${r.soirees} reçue(s) par carnet` + (r.en_attente ? ` ; ${r.en_attente} en attente (carnet injoignable ou trop ancien).` : '.')
    } catch (err) { carnetMessage = err.message }
  }
  async function reglerPas(v) {
    erreur = ''
    try { prendre(await api.put('/api/reglages', { pas_note: v })) } catch (x) { erreur = x.message }
  }
  async function enregistrerWebhook(e) {
    e.preventDefault()
    webhookMessage = ''
    webhookErreur = ''
    try {
      prendre(await api.put('/api/reglages', { ha_webhook: webhook }))
      webhookMessage = webhook ? 'Adresse enregistrée.' : 'Adresse effacée : rien n\'est envoyé à Home Assistant.'
    } catch (x) { webhookErreur = x.message }
  }

  // 1.2 : restaurer les réglages depuis une sauvegarde gardée par l'Anneau (réglages seulement)
  const NOMS = { pas_note: 'Pas de la note', ha_webhook: 'Webhook de Home Assistant', devoilement_auto: 'Dévoilement automatique',
    duree_depart: 'Temps du départ', duree_jury: 'Temps du jury', duree_public: 'Temps par pays du public',
    duree_revelation: 'Durée maximum de la révélation', duree_podium: 'Temps du podium', duree_selfie: 'Selfie en grand',
    duree_mode_emploi: 'Mode d\'emploi sur la télé', sons: 'Sons sur la télé', volume_sons: 'Volume des sons', lumieres_salon: 'Lumières du salon',
    notre_pays: 'Notre pays', fond_carte: 'Fond de carte de l\'ouverture', zooms_maisons: 'Zooms un par un de l\'ouverture', ouverture_style: 'Ouverture après le générique', hymne_decalage_ms: 'Décalage de l\'hymne', hymne_tag: 'Tag des cartes postales' }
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
        ? `Réglages du ${jour} restaurés : ${r.restaures.map((c) => NOMS[c] ?? c).join(', ')}.`
        : 'Rien à changer : les réglages sont déjà ceux de cette sauvegarde.'
      ecarts = []
    } catch (x) { restaurerErreur = x.message } finally { restaurerAttente = false }
  }
  async function regler(invite, corps) {
    erreur = ''
    try { await api.put('/api/invites/' + invite.id, corps); await lire() } catch (x) { erreur = x.message }
  }
  onMount(() => { lire().catch((e) => (erreur = e.message)); lireSons(); lireVideo(); lirePolice(); lireSoireesEssai() })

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

<header class="mb-5">
  <h1 class="titre">Réglages</h1>
</header>

<section class="rounded-2xl border bg-card p-5">
  <h2 class="text-lg font-semibold">Concours</h2>
  <p class="mt-1 text-sm text-muted-foreground">La liste proposée quand tu crées une soirée. Retirer un concours ne touche pas aux soirées déjà faites.</p>
  {#if erreur}<p class="mt-2 text-sm text-destructive" role="alert">{erreur}</p>{/if}
  <Repliable class="mt-3" titre="Concours proposés" nombre={concours.length}>
  <ul class="grid gap-2 p-2" aria-label="Concours">
    {#each concours as c (c.id)}
      <li class="flex items-center gap-3 rounded-xl border px-3 py-2">
        <span class="font-medium">{c.nom}</span>
        <span class="mr-auto text-sm text-muted-foreground">{c.soirees ? `${c.soirees} soirée${c.soirees > 1 ? 's' : ''}` : ''}</span>
        <Button variant="outline" size="sm" onclick={() => retirer(c)} aria-label="Retirer {c.nom}" disabled={concours.length === 1}>Retirer</Button>
      </li>
    {/each}
  </ul>
  </Repliable>
  <form class="mt-4 flex gap-2" onsubmit={ajouter}>
    <input class="saisie flex-1" bind:value={nom} placeholder="Nom du concours" maxlength="60" aria-label="Nom d'un nouveau concours" required />
    <Button type="submit">Ajouter</Button>
  </form>
</section>

<section class="mt-4 rounded-2xl border bg-card p-5">
  <h2 class="text-lg font-semibold">Pas de la note</h2>
  <p class="text-sm text-muted-foreground">Les invités notent de 0 à 20. Les notes déjà données restent telles quelles.</p>
  <div class="mt-3 flex flex-wrap gap-2" role="group" aria-label="Pas de la note">
    {#each [[1, 'Au point (12, 13…)'], [0.5, 'Au demi-point (12,5)'], [0.25, 'Au quart de point (12,25)']] as [v, nom]}
      <button class="pastille" aria-pressed={pasNote === v} onclick={() => reglerPas(v)}>{nom}</button>
    {/each}
  </div>
</section>

<section class="mt-4 rounded-2xl border bg-card p-5" aria-label="Notre pays">
  <h2 class="text-lg font-semibold">Notre pays</h2>
  <p class="text-sm text-muted-foreground">Comme au concours, on ne vote pas pour son propre pays. Les invités le notent, le commentent et le classent, mais il ne reçoit aucun point : ses points vont à la chanson suivante de leur classement. Le réglage compte pour les soirées pas encore dévoilées.</p>
  <label class="mt-3 block text-sm">
    <span class="sr-only">Notre pays</span>
    <select class="champ-select" value={notrePays} disabled={!charges} onchange={(ev) => reglerPays(ev.currentTarget.value)}>
      <option value="">Aucun : tous les pays reçoivent des points</option>
      {#each PAYS as p (p.code)}<option value={p.code}>{drapeau('', p.code)} {p.nom}</option>{/each}
    </select>
  </label>
  {#if paysErreur}<p class="mt-2 text-sm text-destructive" role="alert">{paysErreur}</p>{/if}
</section>

<section class="mt-4 rounded-2xl border bg-card p-5" aria-label="Dévoilement">
  <h2 class="text-lg font-semibold">Dévoilement</h2>
  <p class="mt-1 text-sm text-muted-foreground">En automatique, chaque étape passe seule ; l'hôte garde Pause, Revenir et Suivant. En manuel, tout se fait au toucher.</p>
  <div class="mt-3 flex flex-wrap gap-2" role="group" aria-label="Manuel ou automatique">
    <button class="pastille" aria-pressed={!auto} disabled={!charges} onclick={() => reglerAuto(false)}>Manuel</button>
    <button class="pastille" aria-pressed={auto} disabled={!charges} onclick={() => reglerAuto(true)}>Automatique</button>
  </div>
  <div class="mt-4 grid gap-2 sm:grid-cols-2">
    {#each ETAPES as e (e.cle)}
      <label class="flex items-center gap-3 rounded-xl border px-3 py-2">
        <span class="min-w-0 flex-1"><span class="block text-sm font-medium">{e.nom}</span><span class="block text-xs text-muted-foreground">{e.aide}</span></span>
        <input type="number" inputmode="numeric" min={e.min} max={e.max} step="1" class="w-20 rounded-lg border bg-background px-2 py-2 text-right"
               bind:value={temps[e.cle]} onchange={() => reglerTemps(e.cle)} disabled={!charges} aria-label="{e.nom}, en secondes" />
        <span class="text-sm text-muted-foreground">s</span>
      </label>
    {/each}
  </div>
  {#if tempsMessage}<p class="mt-2 text-sm text-muted-foreground" role="status">{tempsMessage}</p>{/if}

  <!-- 1.11.0 : les sons, joués par la télé seulement (les téléphones des invités restent muets) -->
  <div class="mt-5 border-t pt-4" role="group" aria-label="Sons">
    <div class="flex flex-wrap items-center gap-3">
      <h3 class="mr-auto font-semibold">Sons sur la télé</h3>
      <button class="interrupteur" role="switch" aria-checked={sonsActifs} aria-label="Sons sur la télé" disabled={!charges}
              onclick={() => reglerSons({ sons: !sonsActifs })}><i></i></button>
    </div>
    <p class="mt-1 text-sm text-muted-foreground">Fabriqués par l'appli ; chacun peut être remplacé par un fichier (mp3, m4a, ogg ou wav, 5 Mo au plus). La télé a aussi son bouton haut-parleur pour couper d'un geste.</p>
    <label class="mt-3 flex items-center gap-3 text-sm">
      <span class="w-16 shrink-0">Volume</span>
      <input type="range" min="0" max="100" step="5" class="min-w-0 flex-1" bind:value={volumeSons} disabled={!charges || !sonsActifs}
             onchange={() => reglerSons({ volume_sons: Number(volumeSons) })} aria-label="Volume des sons" />
      <span class="chiffre w-10 text-right">{volumeSons}</span>
    </label>
    <button class="mt-3 flex w-full items-center justify-between gap-3 rounded-xl border px-3 py-2 text-left text-sm font-medium"
            aria-expanded={voirSons} aria-controls="liste-sons" data-afficher-sons onclick={() => (voirSons = !voirSons)}>
      <span>{voirSons ? 'Masquer les sons' : 'Afficher les sons'} <span class="text-muted-foreground">({listeSons.length})</span></span>
      <span aria-hidden="true" class="text-muted-foreground transition-transform" style:transform={voirSons ? 'rotate(180deg)' : 'none'}>▾</span>
    </button>
    {#if voirSons}
    <ul class="mt-3 grid gap-2" aria-label="Les sons" id="liste-sons">
      {#each listeSons as s (s.nom)}
        <li class="flex flex-wrap items-center gap-2 rounded-xl border px-3 py-2">
          <span class="min-w-0 flex-1 basis-48"><span class="block text-sm font-medium">{sons.LIBELLES[s.nom] ?? s.nom}</span>
            <span class="block text-xs text-muted-foreground">{s.fichier ? `Fichier de l'hôte${s.nivele ? ', mis au niveau' : ''} (${Math.max(1, Math.round(s.taille / 1024))} Ko)` : sons.SANS_FABRIQUE.has(s.nom) ? 'Aucun son tant que tu ne déposes pas de fichier' : 'Son de l\'appli'}</span></span>
          <Button variant="outline" size="sm" onclick={() => sons.ecouterSon(s.nom)} aria-label="Écouter : {sons.LIBELLES[s.nom]}">Écouter</Button>
          <label class="remplacer">
            <input type="file" accept="audio/mpeg,audio/mp4,audio/x-m4a,audio/ogg,audio/wav,audio/x-wav,.mp3,.m4a,.ogg,.wav" class="sr-only"
                   aria-label="Remplacer par un fichier : {sons.LIBELLES[s.nom]}" disabled={!!enCours} onchange={(ev) => remplacer(s.nom, ev)} />
            <span>{enCours === s.nom ? 'Envoi…' : 'Remplacer par un fichier'}</span>
          </label>
          {#if s.fichier}<Button variant="outline" size="sm" onclick={() => revenir(s.nom)} aria-label="Revenir au son de l'appli : {sons.LIBELLES[s.nom]}">Revenir au son de l'appli</Button>{/if}
        </li>
      {/each}
    </ul>
    {/if}
    <div class="mt-3 flex flex-wrap items-center gap-3">
      <Button variant="outline" size="sm" onclick={() => (essai += 1)}>Essayer l'arrivée</Button>
      <span class="text-xs text-muted-foreground">L'ouverture du sachet de l'écran du QR code, avec un invité inventé.</span>
    </div>
    {#if sonsMessage}<p class="mt-2 text-sm text-muted-foreground" role="status">{sonsMessage}</p>{/if}
  </div>
</section>
<section class="mt-4 rounded-2xl border bg-card p-5" aria-label="Ouverture de la soirée">
  <h2 class="text-lg font-semibold">Ouverture « tout le monde est là »</h2>
  {#if terreEnChoix}
    <p class="mt-1 text-sm text-muted-foreground">Quand le dernier invité arrive, la télé joue le générique, puis l'ouverture choisie ci-dessous, avant le mode d'emploi.</p>
  {:else}
    <p class="mt-1 text-sm text-muted-foreground">Quand le dernier invité arrive, la télé joue le générique, puis l'hymne : le son « Hymne d'ouverture » (Dévoilement › Sons) ; « Ce soir », le nom de la soirée, le drapeau du pays hôte, le logo, « En compétition ce soir », le défilé des pays (un par mesure ; Big 5 et pays hôte regroupés s'il le faut, musique allongée ou raccourcie sinon), les invités avec leurs photos « carte postale », la photo de l'apéro, puis le 12. Ensuite, le mode d'emploi.</p>
    {#if !hymnePresent}
      <p class="mt-2 rounded-xl border border-destructive/60 px-3 py-2 text-sm" role="alert" data-hymne-manquant>Hymne manquant : sans le son « Hymne d'ouverture », la télé passe directement au mode d'emploi (pas d'ouverture). Dépose-le dans Dévoilement › Sons.</p>
    {/if}
  {/if}
  <div class="mt-3 flex flex-wrap items-center gap-2 rounded-xl border px-3 py-2">
    <span class="min-w-0 flex-1 basis-48"><span class="block text-sm font-medium">Générique (vidéo)</span>
      <span class="block text-xs text-muted-foreground" data-video-etat>{video?.fichier ? `Vidéo ${video.format} de l'hôte (${Math.max(1, Math.round(video.taille / 1048576))} Mo)` : (terreEnChoix ? "Aucune vidéo : l'ouverture commence par la carte" : "Aucune vidéo : l'ouverture commence par l'hymne")}</span></span>
    <label class="remplacer">
      <input type="file" accept="video/mp4,video/webm,.mp4,.m4v,.webm" class="sr-only" aria-label="Déposer la vidéo du générique"
             disabled={videoProgression >= 0} onchange={deposerVideo} data-video-fichier />
      <span>{videoProgression >= 0 ? `Envoi… ${videoProgression} %` : video?.fichier ? 'Remplacer la vidéo' : 'Déposer une vidéo'}</span>
    </label>
    {#if video?.fichier}<Button variant="outline" size="sm" onclick={retirerVideo} aria-label="Retirer la vidéo du générique">Retirer</Button>{/if}
  </div>
  <p class="mt-1 text-xs text-muted-foreground">mp4 ou webm, 400 Mo au plus. Gardée sur le NAS, jamais sauvegardée avec les réglages.</p>
  <fieldset class="mt-3 min-w-0 rounded-xl border px-3 py-2" data-style-ouverture>
    <legend class="px-1 text-sm font-medium">{terreEnChoix ? 'Après le générique' : "L'hymne"}</legend>
    {#if terreEnChoix}
    <div class="flex flex-wrap gap-x-4 gap-y-1">
      <label class="flex items-center gap-2 text-sm"><input type="radio" name="style-ouverture" value="terre" checked={styleOuverture === 'terre'}
        onchange={() => reglerOuverture({ ouverture_style: 'terre' })} /> La Terre la nuit</label>
      <label class="flex items-center gap-2 text-sm"><input type="radio" name="style-ouverture" value="hymne" checked={styleOuverture === 'hymne'}
        onchange={() => reglerOuverture({ ouverture_style: 'hymne' })} /> L'hymne</label>
    </div>
    <p class="mt-1 text-xs text-muted-foreground">L'hymne : le son « Hymne d'ouverture » (Réglages › Sons) ; « Ce soir », le nom et le logo de la soirée, le défilé des drapeaux (un pays par mesure ; Big 5 et pays hôte regroupés s'il le faut, musique allongée ou raccourcie sinon), les invités avec leurs photos « carte postale », la photo de l'apéro, puis le 12. Sans fichier déposé : la Terre la nuit.</p>
    {/if}
    {#if hymneJoue}
      <div class="mt-2 grid gap-2 sm:grid-cols-2">
        <label class="grid gap-1 text-sm">Décalage des affichages (ms)
          <input class="saisie" type="number" step="10" min="-5000" max="5000" value={decalageHymne} data-decalage-hymne
                 onchange={(e) => reglerOuverture({ hymne_decalage_ms: Math.round(+e.currentTarget.value || 0) })} /></label>
        <label class="grid gap-1 text-sm">Tag Immich des cartes postales
          <input class="saisie" type="text" maxlength="60" value={tagHymne} data-tag-hymne
                 onchange={(e) => reglerOuverture({ hymne_tag: e.currentTarget.value })} /></label>
      </div>
      <div class="mt-2 flex flex-wrap items-center gap-2 rounded-xl border px-3 py-2">
        <span class="min-w-0 flex-1 basis-48"><span class="block text-sm font-medium">Police des textes</span>
          <span class="block text-xs text-muted-foreground" data-police-etat>{police?.fichier ? `Police de l'hôte (${police.format})` : 'Gloock (libre, dans l\'appli)'}</span></span>
        <label class="remplacer">
          <input type="file" accept=".woff2,.woff,.otf,.ttf,font/woff2,font/woff,font/otf,font/ttf" class="sr-only" aria-label="Déposer la police de l'hymne"
                 onchange={deposerPolice} data-police-fichier />
          <span>{police?.fichier ? 'Remplacer la police' : 'Déposer une police'}</span>
        </label>
        {#if police?.fichier}<Button variant="outline" size="sm" onclick={retirerPolice} aria-label="Retirer la police de l'hymne">Retirer</Button>{/if}
      </div>
      <p class="mt-1 text-xs text-muted-foreground">Arsenica (Zetafonts, l'Eurovision 2022) : la version d'essai (licence CC BY-NC, usage privé, crédit affiché à la fin de l'hymne) ou une licence achetée ; gardée sur le NAS, jamais dans l'appli. Fichier conseillé : ArsenicaTrial-Medium.ttf (lisible de loin) ; les chiffres restent en Gloock (barrés dans la version d'essai). woff2, woff, otf ou ttf, 5 Mo au plus.{#if policeMessage} {policeMessage}{/if}</p>
      <div class="mt-2 flex flex-wrap items-center gap-2">
        <a class="bouton-lien" href="#/reglages/calage" data-ouvrir-calage>Ouvrir le calage de l'hymne</a>
        <span class="text-xs text-muted-foreground">Taper le rythme et faire glisser les écrans sur la musique.</span>
      </div>
      <p class="mt-1 text-xs text-muted-foreground">Positif : les affichages arrivent plus tard. Photos « carte postale » : celles du tag où Immich reconnaît l'invité (sa fiche carnet liée à Immich), tirées au hasard. Le film est à refaire après un changement.</p>
    {/if}
  </fieldset>
  {#if terreEnChoix}
  <fieldset class="mt-3 min-w-0 rounded-xl border px-3 py-2" data-fond-carte>
    <legend class="px-1 text-sm font-medium">Fond de carte</legend>
    <div class="flex flex-wrap gap-x-4 gap-y-1">
      <label class="flex items-center gap-2 text-sm"><input type="radio" name="fond-carte" value="satellite" checked={fondCarte === 'satellite'}
        onchange={() => reglerFond('satellite')} /> Satellite</label>
      <label class="flex items-center gap-2 text-sm"><input type="radio" name="fond-carte" value="dessin" checked={fondCarte === 'dessin'}
        onchange={() => reglerFond('dessin')} /> Dessin</label>
    </div>
    <p class="mt-1 text-xs text-muted-foreground">La Terre la nuit, puis la carte de la France en nuit. Satellite : photos aériennes de l'IGN (jusqu'aux toits), assombries. Dessin : le plan OpenStreetMap en sombre. Changer de fond : le film est à refaire.</p>
    <label class="mt-2 flex items-center gap-2 text-sm" data-zooms-maisons>
      <input type="checkbox" checked={zoomsMaisons} onchange={(e) => reglerZooms(e.currentTarget.checked)} />
      Zooms un par un sur la maison de chaque invité
    </label>
    <p class="mt-1 text-xs text-muted-foreground">Avant la vue de toutes les maisons (3,5 s par lieu au plus, pris sur le temps des pays : l'ouverture dure toujours une minute). Le film est à refaire.</p>
  </fieldset>
  {/if}
  {#if fondErreur}<p class="mt-1 text-sm text-destructive" role="alert">{fondErreur}</p>{/if}
  {#if videoMessage}<p class="mt-2 text-sm text-muted-foreground" role="status">{videoMessage}</p>{/if}
  <div class="mt-4 flex flex-wrap items-center gap-2">
    <select class="saisie min-w-0 flex-1 basis-48" bind:value={soireeEssai} aria-label="Soirée de l'essai" onfocus={lireSoireesEssai}>
      <option value={0}>Invités et lieux inventés</option>
      {#each soireesEssai as x (x.id)}<option value={x.id}>{x.nom}</option>{/each}
    </select>
    <Button variant="outline" size="sm" onclick={essayerOuverture} data-essayer-ouverture>Essayer l'ouverture</Button>
  </div>
  <p class="mt-1 text-xs text-muted-foreground">{terreEnChoix ? 'Avec une soirée : ses vrais invités et leurs lieux, pour vérifier les zooms avant le jour J.' : 'Avec une soirée : ses vrais pays, invités et photos, pour vérifier l\'hymne avant le jour J.'} Rien n'est enregistré.</p>
  {#if essaiMessage}<p class="mt-2 text-sm text-muted-foreground" role="status">{essaiMessage}</p>{/if}
</section>
{#if essaiOuverture}
  <OuvertureSoiree donnees={essaiOuverture} essai onfini={() => { essaiMessage = bilanEssai(essaiOuverture); essaiOuverture = null }} />
{/if}
{#if essai}
  {#key essai}<Sachet cartes={[{ id: 'essai', prenom: 'Camille', jury: false, portrait: null }]} titre="Soirée d'essai" forcerSon onfini={() => (essai = 0)} />{/key}
{/if}

<section class="mt-4 rounded-2xl border bg-card p-5" aria-label="Envoi vers carnet">
  <h2 class="text-lg font-semibold">Envoi vers carnet</h2>
  <p class="mt-1 text-sm text-muted-foreground">Quand tu clôtures la soirée (À traiter), elle part à carnet : note moyenne, classement et podium de chaque invité, rangés sur sa fiche et dans le coffre Contacts. Un envoi raté est réessayé toutes les 10 minutes. Le bouton renvoie toutes les soirées clôturées.</p>
  <div class="mt-3 flex flex-wrap items-center gap-3">
    <Button variant="outline" onclick={envoyerCarnet}>Renvoyer les soirées clôturées à carnet</Button>
    {#if carnetMessage}<span class="text-sm text-muted-foreground" role="status">{carnetMessage}</span>{/if}
  </div>
</section>

<section class="mt-4 rounded-2xl border bg-card p-5">
  <h2 class="text-lg font-semibold">Home Assistant</h2>
  <p class="mt-1 text-sm text-muted-foreground">L'adresse du webhook de Home Assistant (adresse du réseau de la maison, pas celle de l'extérieur). Elle n'est jamais copiée dans les sauvegardes. La notification « tous les invités ont envoyé » n'est pas encore branchée : c'est la régie qui le montre.</p>
  <form class="mt-3 flex flex-wrap gap-2" onsubmit={enregistrerWebhook}>
    <input class="saisie min-w-0 flex-1" type="text" inputmode="url" bind:value={webhook} placeholder="http://…/api/webhook/…" maxlength="300"
      aria-label="Adresse du webhook de Home Assistant" autocomplete="off" spellcheck="false" disabled={!charges} />
    <Button type="submit" disabled={!charges}>Enregistrer</Button>
  </form>
  {#if webhookErreur}<p class="mt-2 text-sm text-destructive" role="alert">{webhookErreur}</p>{/if}
  {#if webhookMessage}<p class="mt-2 text-sm text-muted-foreground" role="status">{webhookMessage}</p>{/if}
  <!-- 1.15 : les lumières du salon pendant le dévoilement -->
  <div class="mt-5 border-t pt-4" role="group" aria-label="Lumières du salon">
    <div class="flex flex-wrap items-center gap-3">
      <h3 class="mr-auto font-semibold">Lumières du salon pendant le dévoilement</h3>
      <button class="interrupteur" role="switch" aria-checked={lumieres} aria-label="Lumières du salon pendant le dévoilement" disabled={!charges}
              onclick={() => reglerLumieres(!lumieres)}><i></i></button>
    </div>
    <p class="mt-1 text-sm text-muted-foreground">À chaque étape, Home Assistant reçoit le pays en tête et les couleurs de son drapeau (jamais un prénom, une note ni un commentaire) : le salon le suit, jusqu'au vainqueur. Rien ne part sans l'adresse du webhook. Si Home Assistant ne répond pas, le dévoilement continue sans lumières.</p>
    {#if !webhook && charges}<p class="mt-2 text-sm text-muted-foreground" role="status">Pas d'adresse : rien n'est envoyé.</p>{/if}
    {#if lumieresErreur}<p class="mt-2 text-sm text-destructive" role="alert">{lumieresErreur}</p>{/if}
  </div>
</section>

<section class="mt-4 rounded-2xl border bg-card p-5" aria-label="Exporter ou importer la configuration">
  <h2 class="text-lg font-semibold">Exporter ou importer la configuration</h2>
  <p class="mt-1 text-sm text-muted-foreground">Un fichier zip avec les réglages, les sons déposés, la police de l'hymne et la vidéo du générique, pour les remettre ailleurs (le bac à sable par exemple). Ni soirée, ni invité, ni note, ni adresse de webhook. Le fichier reste privé : il contient une police et une vidéo sous droits.</p>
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
      <p class="text-sm">Exportée {importVu.exporte_le ? `le ${importVu.exporte_le.slice(0, 10)}` : ''}{importVu.version ? ` par la version ${importVu.version}` : ''}. Ce qui changerait ici :</p>
      {#if importVu.differences.length || importVu.fichiers.length}
        <Repliable class="mt-2" titre="Ce que l'import changerait" nombre={importVu.differences.length + importVu.fichiers.length}>
        <ul class="grid gap-1 p-2 text-sm" aria-label="Ce que l'import changerait">
          {#each importVu.differences as d (d.cle)}
            <li><span class="font-medium">{NOMS[d.cle] ?? d.cle}</span> <span class="text-muted-foreground">{montrer(d.cle, d.actuel)} → <span class="text-foreground">{montrer(d.cle, d.sauve)}</span></span></li>
          {/each}
          {#each importVu.fichiers as f (f.sorte + f.nom)}
            <li><span class="font-medium">{NOMS_SORTES[f.sorte]} : {f.sorte === 'sons' ? (sons.LIBELLES[f.nom] ?? f.nom) : f.sorte === 'polices' ? 'police de l\'hymne' : 'générique'}</span>
              <span class="text-muted-foreground">{f.etat === 'remplace' ? 'remplace celui d\'ici' : 'nouveau ici'} ({tailleLisible(f.taille)})</span></li>
          {/each}
        </ul>
        </Repliable>
        <p class="mt-2 text-xs text-muted-foreground">Rien n'est retiré : un son ou un fichier absent du zip reste tel quel ici.</p>
        <div class="mt-2 flex flex-wrap gap-2">
          <Button onclick={appliquerImport} disabled={importAttente} data-appliquer-import>{importAttente ? 'Import…' : 'Importer'}</Button>
          <Button variant="outline" onclick={annulerImport} disabled={importAttente}>Annuler</Button>
        </div>
      {:else}
        <p class="mt-2 text-sm text-muted-foreground">Rien : cette configuration est déjà celle d'ici.</p>
        <Button class="mt-2" variant="outline" onclick={annulerImport}>Fermer</Button>
      {/if}
    </div>
  {/if}
  {#if importMessage}<p class="mt-2 text-sm text-muted-foreground" role="status" data-import-message>{importMessage}</p>{/if}
</section>

<section class="mt-4 rounded-2xl border bg-card p-5">
  <h2 class="text-lg font-semibold">Restaurer les réglages</h2>
  <p class="mt-1 text-sm text-muted-foreground">L'Anneau garde chaque nuit une copie des réglages de Douze points (pas de la note). Choisis un jour, regarde ce qui changerait, puis confirme. Les soirées, les invités et les notes ne bougent pas.</p>
  <div class="mt-3 flex flex-wrap items-center gap-2">
    <Button variant="outline" onclick={voirSauvegardes} disabled={restaurerAttente}>Voir les sauvegardes</Button>
    {#if dates.length}
      <select class="saisie min-w-0" bind:value={jour} onchange={voirEcarts} aria-label="Date de la sauvegarde">
        {#each dates as d}<option value={d}>{d}</option>{/each}
      </select>
    {/if}
  </div>
  {#if restaurerErreur}<p class="mt-2 text-sm text-destructive" role="alert">{restaurerErreur}</p>{/if}
  {#if ecarts}
    {#if ecarts.length}
      <Repliable class="mt-3" titre="Différences avec la sauvegarde" nombre={ecarts.length}>
      <ul class="grid gap-2 p-2" aria-label="Différences avec la sauvegarde">
        {#each ecarts as d (d.cle)}
          <li class="flex flex-wrap items-baseline gap-x-2 rounded-xl border px-3 py-2 text-sm">
            <span class="font-medium">{NOMS[d.cle] ?? d.cle}</span>
            <span class="text-muted-foreground">{montrer(d.cle, d.actuel)} → <span class="text-foreground">{montrer(d.cle, d.sauve)}</span></span>
          </li>
        {/each}
      </ul>
      </Repliable>
      <div class="mt-3 flex flex-wrap items-center gap-3">
        <Button onclick={restaurer} disabled={restaurerAttente}>Restaurer ces réglages</Button>
        {#if versionSauvee}<span class="text-sm text-muted-foreground">sauvegardés par la version {versionSauvee}</span>{/if}
      </div>
    {:else if !restaurerMessage}
      <p class="mt-3 text-sm text-muted-foreground">Rien à changer : les réglages sont déjà ceux du {jour}.</p>
    {/if}
  {/if}
  {#if restaurerMessage}<p class="mt-2 text-sm text-muted-foreground" role="status">{restaurerMessage}</p>{/if}
</section>

<section class="mt-4 rounded-2xl border bg-card p-5">
  <h2 class="text-lg font-semibold">Invités : jury ou public</h2>
  <p class="mt-1 text-sm text-muted-foreground">Coche les membres du jury ; les autres sont le public. Au dévoilement « jury puis public », les points du jury arrivent d'abord, chanson par chanson, puis ceux du public en partant du bas du classement. Tous les points comptent pareil.</p>
  {#if invites.length}
    <Repliable class="mt-3" titre="Invités" nombre={invites.length}>
    <ul class="grid gap-2 p-2 sm:grid-cols-2" aria-label="Invités">
      {#each invites as i (i.id)}
        <li class="flex items-center gap-2 rounded-xl border px-3 py-2">
          <span class="mr-auto font-medium">{i.prenom}</span>
          <button class="pastille" aria-pressed={i.jury} aria-label="{i.prenom} : jury" onclick={() => regler(i, { jury: true })}>Jury</button>
          <button class="pastille" aria-pressed={!i.jury} aria-label="{i.prenom} : public" onclick={() => regler(i, { jury: false })}>Public</button>
          <Button variant="outline" size="sm" onclick={() => regler(i, { actif: false })} aria-label="Retirer {i.prenom} de la liste">Retirer</Button>
        </li>
      {/each}
    </ul>
    </Repliable>
  {:else}
    <p class="mt-3 text-sm text-muted-foreground">Aucun invité pour l'instant : ils s'ajoutent en préparant une soirée.</p>
  {/if}
</section>

<section class="mt-4 rounded-2xl border bg-card p-5">
  <h2 class="text-lg font-semibold">Adresse donnée aux invités</h2>
  <p class="mt-1 text-sm text-muted-foreground">
    {#if session.adresse}
      Le QR code et le lien mènent à <span class="text-foreground">{session.adresse}</span>. Ils ne répondent que sur le Wi-Fi de la maison.
    {:else}
      Aucune adresse n'est réglée : sans elle, pas de QR code ni de lien. Elle vient de l'Anneau : tuile « Douze points », adresse locale. Si l'Anneau ne répond pas, il n'y a pas de QR code.
    {/if}
  </p>
</section>

<!-- 1.30 (demande de Julien du 19/12/2026) : comment remettre « La Terre la nuit » en choix, replié par défaut -->
<details class="mt-4 rounded-2xl border bg-card px-5 py-3 text-sm" data-terre-en-sommeil>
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

<p class="mt-6 flex items-center justify-between gap-3 text-sm text-muted-foreground">
  <span>Douze points {session.version}</span>
  <Button variant="outline" onclick={deconnecter}>Se déconnecter</Button>
</p>

<style>
  /* 1.11.0 : l'interrupteur « Sons sur la télé » et le bouton « Remplacer par un fichier » */
  .interrupteur { position: relative; width: 3.25rem; height: 1.9rem; flex-shrink: 0; border-radius: 999px; background: var(--muted);
    border: 1px solid var(--border); transition: background-color 0.2s; }
  .interrupteur i { position: absolute; top: 0.2rem; left: 0.2rem; width: 1.4rem; height: 1.4rem; border-radius: 999px;
    background: var(--foreground); transition: transform 0.2s; }
  .interrupteur[aria-checked="true"] { background: var(--primary); border-color: var(--primary); }
  .interrupteur[aria-checked="true"] i { transform: translateX(1.35rem); background: var(--primary-foreground); }
  .interrupteur:focus-visible, .remplacer:focus-within { outline: 3px solid color-mix(in oklab, var(--primary) 55%, transparent); outline-offset: 2px; }
  .remplacer, .bouton-lien { display: inline-flex; min-height: 2rem; align-items: center; border-radius: 0.5rem; border: 1px solid var(--border);
    padding: 0 0.75rem; font-size: 0.875rem; cursor: pointer; }
  .bouton-lien:focus-visible { outline: 3px solid color-mix(in oklab, var(--primary) 55%, transparent); outline-offset: 2px; }
  @media (prefers-reduced-motion: reduce) { .interrupteur, .interrupteur i { transition: none; } }
  .champ-select { width: 100%; max-width: 22rem; min-height: 2.75rem; border-radius: 0.6rem; border: 1px solid var(--border); background: var(--background); padding: 0 0.75rem; color: var(--foreground); }
</style>
