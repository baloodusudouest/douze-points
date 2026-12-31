<script>
  import Drapeau from '$lib/Drapeau.svelte'
  import BoutonNu from '$lib/components/ui/button/bouton-nu.svelte'
  // Le téléphone d'un invité : choisir son prénom, noter chaque chanson sur 20, ranger son classement, l'envoyer.
  // Tout passe par /invite/<jeton>/api/… ; le serveur ne rend jamais rien des autres avant la fin du dévoilement.
  import { onMount, onDestroy } from 'svelte'
  import { flip } from 'svelte/animate'
  import ChevronUp from '@lucide/svelte/icons/chevron-up'
  import ChevronDown from '@lucide/svelte/icons/chevron-down'
  import Grip from '@lucide/svelte/icons/grip-vertical'
  import { EMISSIONS, BAREME, note, normaliser, pointsDuClassement } from '$lib/pays.js'
  import { Button } from '$lib/components/ui/button/index.js'
  import { poserDouze } from '$lib/douze.svelte.js'
  import Embleme from '$lib/Embleme.svelte'
  import NotrePays from '$lib/NotrePays.svelte'
  import Ouverture from '$lib/Ouverture.svelte'
  import Spectacle from './Spectacle.svelte'
  import Podium from './Podium.svelte'
  import VraisVotes from './VraisVotes.svelte'
  import Affinites from '$lib/Affinites.svelte'
  import Attente from './Attente.svelte'
  import Photo from './Photo.svelte'
  import Clins from './Clins.svelte'
  import Jumeaux from './Jumeaux.svelte'
  import Explorer from './Explorer.svelte'
  import Precedent from './Precedent.svelte'
  import Plus from './Plus.svelte'
  import Envies from './Envies.svelte'
  import Paroles from './Paroles.svelte'
  import Infos from './Infos.svelte'
  import ThumbsUp from '@lucide/svelte/icons/thumbs-up'
  import Bookmark from '@lucide/svelte/icons/bookmark'
  import { direPlus } from '$lib/plus.js'
  import SaisieGrille from './SaisieGrille.svelte'
  import QuiEsTu from './QuiEsTu.svelte'
  // `depart` (1.75) : la démo (pages/DemoInvite.svelte) ouvre la page à un endroit : { onglet, chanson, volet }
  let { jeton, depart = null } = $props()

  const CLE = 'douze-points:' + jeton
  // Le jeton personnel du téléphone : gardé par le navigateur quand il le permet (pas en navigation privée stricte).
  let tel = $state('')
  // 1.3 : grille papier. L'hôte ouvre cette page par un lien « #saisie=<jeton> » pour recopier la grille d'un
  // invité. Ce jeton reste dans cet onglet (sessionStorage) : le prénom de l'hôte, gardé par le navigateur, n'est pas touché.
  const CLE_SAISIE = CLE + ':saisie'
  let saisie = $state(false)
  const lienSaisie = location.hash.match(/saisie=([\w-]+)/)
  try {
    if (lienSaisie) {
      tel = lienSaisie[1]; saisie = true
      sessionStorage.setItem(CLE_SAISIE, tel)
      history.replaceState(null, '', location.pathname)      // le jeton ne reste pas dans la barre d'adresse
    } else if (sessionStorage.getItem(CLE_SAISIE)) {
      tel = sessionStorage.getItem(CLE_SAISIE); saisie = true
    } else tel = localStorage.getItem(CLE) || ''
  } catch { if (lienSaisie) { tel = lienSaisie[1]; saisie = true } /* stockage fermé : le prénom tiendra le temps de la page */ }
  function finirSaisie() {
    try { sessionStorage.removeItem(CLE_SAISIE) } catch { /* rien */ }
    window.close()
    location.reload()             // si l'onglet ne se ferme pas, il redevient la page de l'hôte
  }

  let e = $state(null)             // l'état de la soirée vu par ce téléphone
  let erreur = $state('')
  let ferme = $state(false)        // lien qui n'est plus valable
  let onglet = $state('chansons')
  let fiche = $state(null)         // chanson ouverte pour être notée
  let valeur = $state(10)
  let commentaire = $state('')
  let plus = $state(null)          // 1.72 : le petit plus de la chanson ouverte : null, ou ses raisons
  let tri = $state('classement')   // 1.72 : « Mon classement » par ordre de passage, par note ou par classement (seul endroit où l'on range)
  let confirmer = $state(false)
  let resultats = $state(null)
  let luResultats = 0
  let occupe = 0                   // demandes en cours : la relecture n'écrase pas ce qu'on est en train de faire
  let glisse = $state(null)        // { id, depart, y } pendant un glisser
  let minuterie
  let touche = $state(false)       // la note ou le mot de la fiche ouverte ont été modifiés
  let regie = $state(null)         // pour l'hôte connecté à la régie : où en est chacun (jamais les notes)
  let estHote = $state(false)
  let grille = $state(null)        // 1.8 : la grille papier en cours de saisie

  let forcerDevoiler = $state(false)
  async function devoilerDepuisTelephone() {
    erreur = ''
    try {
      const r = await fetch(`/api/soirees/${regie.id}/devoiler`, { method: 'POST', credentials: 'same-origin',
        headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ forcer: forcerDevoiler, mode: 'auto' }) })
      const x = await r.json().catch(() => ({}))
      if (!r.ok) throw new Error(x.detail || `Le serveur a répondu ${r.status}.`)
      forcerDevoiler = false
      await lire(); await lireRegie()
    } catch (x) { erreur = x.message }
  }

  // L'hôte note sur la même page que ses invités. S'il est connecté à la régie sur cet appareil, l'onglet
  // « Les invités » lui montre en plus combien de chansons chacun a notées. Ni notes ni commentaires : surprise.
  async function lireRegie() {
    try {
      const soirees = await (await fetch('/api/soirees', { credentials: 'same-origin' })).json()
      for (const x of soirees.filter((y) => ['ouverte', 'devoilement', 'devoilee'].includes(y.etat))) {
        const d = await (await fetch('/api/soirees/' + x.id, { credentials: 'same-origin' })).json()
        if (d.jeton_invite === jeton) { regie = d; return }
      }
      regie = null
    } catch { regie = null }
  }

  async function appel(methode, suite, corps) {
    const r = await fetch(`/invite/${jeton}/api/${suite}`, {
      method: methode,
      headers: { ...(corps ? { 'Content-Type': 'application/json' } : {}), ...(tel ? { 'X-Telephone': tel } : {}) },
      body: corps ? JSON.stringify(corps) : undefined,
    })
    let donnees = null
    try { donnees = await r.json() } catch { /* sans contenu */ }
    if (!r.ok) throw Object.assign(new Error(donnees?.detail || `Le serveur a répondu ${r.status}.`), { statut: r.status })
    return donnees
  }

  async function ecrire(methode, suite, corps) {
    erreur = ''
    occupe++
    try {
      const d = await appel(methode, suite, corps)
      if (d?.moi) e.moi = d.moi
      return d
    } catch (x) {
      erreur = x.message
      if (x.statut === 403) { e.moi = null }      // prénom libéré par l'hôte : on le rechoisit
    } finally { occupe-- }
  }

  async function lire() {
    if (occupe || glisse || document.hidden) return
    try {
      const d = await appel('GET', 'etat')
      if (occupe || glisse) return
      poserDouze(d.douze)
      e = d
      // les résultats sont relus de temps en temps : les vrais votes peuvent arriver pendant la soirée
      if (d.etat === 'devoilee' && (!resultats || Date.now() - luResultats > 15000)) { resultats = await appel('GET', 'resultats'); luResultats = Date.now() }
    } catch (x) {
      if (x.statut === 404) ferme = true
      else if (!e) erreur = "L'appli ne répond pas. Es-tu sur le Wi-Fi de la maison ?"
    }
  }

  async function partirDe({ onglet: o, chanson, volet: v }) {
    if (o) onglet = o
    if (!chanson || !parId[chanson]) return
    if (v) await lireParoles(parId[chanson])
    ouvrir(parId[chanson])
    if (v && lues[chanson]) volet = v
  }

  onMount(async () => {
    const lu = lire()
    if (depart) lu.then(() => partirDe(depart))
    minuterie = setInterval(() => { lire(); if (estHote && onglet === 'invites' && !document.hidden) lireRegie() }, 3000)
    try {
      estHote = (await (await fetch('/api/session', { credentials: 'same-origin' })).json()).connecte === true
      if (estHote) lireRegie()
    } catch { estHote = false }
  })
  onDestroy(() => clearInterval(minuterie))

  async function choisir(p) {
    const d = await ecrire('POST', 'prenom', { participation_id: p.id })
    if (!d) return
    tel = d.jeton_telephone
    try { saisie ? sessionStorage.setItem(CLE_SAISIE, tel) : localStorage.setItem(CLE, tel) } catch { /* voir plus haut */ }
    await lire()
  }

  // 1.19 : « C'est moi » : le prénom (si pas encore pris), puis la photo de la carte (corps vide : celle de l'album).
  // C'est l'envoi de la photo qui fait sortir la carte du sachet sur la télé.
  async function arriver({ invite, photo }) {
    occupe++
    try {
      if (!e?.moi) {
        const d = await appel('POST', 'prenom', { participation_id: invite.id })
        tel = d.jeton_telephone
        try { saisie ? sessionStorage.setItem(CLE_SAISIE, tel) : localStorage.setItem(CLE, tel) } catch { /* voir plus haut */ }
      }
      const r = await fetch(`/invite/${jeton}/api/arrivee`, {
        method: 'PUT', headers: { 'Content-Type': 'application/octet-stream', 'X-Telephone': tel }, body: photo || undefined,
      })
      if (!r.ok) {
        let d = null; try { d = await r.json() } catch { /* sans contenu */ }
        throw new Error(d?.detail || `Le serveur a répondu ${r.status}.`)
      }
    } finally { occupe-- }
    await lire()
  }

  const image = (sorte) => (e?.images?.[sorte] ? `/invite/${jeton}/image/${sorte}?v=${e.images[sorte]}` : null)
  let chansons = $derived((e?.chansons || []).map(normaliser))
  let parId = $derived(Object.fromEntries(chansons.map((c) => [c.id, c])))
  let notes = $derived(e?.moi?.notes || {})
  let ordre = $derived(e?.moi?.classement || [])
  // 1.12 : notre pays se note et se classe, sans points ; les points du classement sautent par-dessus
  let hors = $derived(new Set(chansons.filter((c) => c.hors_points).map((c) => c.id)))
  let pointsMiens = $derived(pointsDuClassement(ordre, hors))
  let dixieme = $derived(ordre.filter((id) => pointsMiens[id] === BAREME[BAREME.length - 1])[0])
  let nbNotees = $derived(Object.keys(notes).length)
  let envoye = $derived(e?.moi?.etat === 'envoye')
  let ouverte = $derived(e?.etat === 'ouverte')
  // 1.6 : l'icône photo, de l'ouverture à l'archivage. Jamais sur l'appareil de l'hôte (connecté à la régie) :
  // c'est lui qui est recopié sur la télé, qui montrerait l'appareil photo et son selfie à tout le salon.
  let photos = $derived(!!(e?.photos?.actives && e?.moi && !estHote && !saisie && ['ouverte', 'devoilement', 'devoilee'].includes(e?.etat)))
  const photoRecue = (c) => { if (c && e) e.photos = c }
  async function relireResultats() { try { resultats = await appel('GET', 'resultats'); luResultats = Date.now() } catch { /* relu plus tard */ } }

  // 1.74 : paroles et informations de la chanson ouverte, lues une fois par chanson ; sans elles, l'écran de note est celui d'avant
  let lues = $state({})
  let volet = $state('note')
  let corpsFiche = $state()
  let aLire = $derived(fiche ? lues[fiche.id] ?? null : null)
  async function lireParoles(c) {
    if (!c || lues[c.id] !== undefined) return
    lues[c.id] = null
    try {
      const d = await appel('GET', 'paroles/' + c.id)
      const infosOk = !!(d.langues.length || Object.keys(d.infos).length || d.pays?.participations || Object.keys(d.ecoute).length)
      lues[c.id] = d.texte.length || infosOk ? { ...d, infosOk } : null
    } catch { delete lues[c.id] }           // réseau coupé : on redemandera à la prochaine ouverture
  }
  function allerVolet(id) { volet = id; corpsFiche?.scrollTo(0, 0) }

  function ouvrir(c) {
    fiche = c
    allerVolet('note')
    lireParoles(c)
    lireParoles(chansons[chansons.findIndex((x) => x.id === c.id) + 1])          // la suivante d'avance
    valeur = notes[c.id]?.valeur ?? 10
    commentaire = notes[c.id]?.commentaire ?? ''
    plus = notes[c.id]?.plus ?? null
    touche = false
    aConfirmer = false
  }
  // « Retour à la liste » et « Suivante » enregistrent d'abord ce qui a été modifié ; une chanson ouverte sans
  // rien toucher n'est pas notée par mégarde. Sur la dernière chanson, « Suivante » devient « Terminer ».
  let aConfirmer = $state(false)
  async function enregistrer(pas = 0, sansNoter = false) {
    const c = fiche
    // 1.46 (choix du propriétaire, 24/12/2026) : « Suivante » sans avoir bougé la note : le bouton demande de confirmer
    if (pas && !touche && !notes[c.id] && !sansNoter) {
      if (!aConfirmer) { aConfirmer = true; return }
      touche = true
    }
    if (touche) {
      await ecrire('PUT', 'note', { chanson_id: c.id, valeur, commentaire, plus })
      if (erreur) return
      faites = [...faites.filter((x) => x !== c.id), c.id]
    }
    const voisine = pas && chansons[chansons.findIndex((x) => x.id === c.id) + pas]
    if (voisine) ouvrir(voisine); else fiche = null
  }
  // 1.58 : le pays noté juste avant, rappelé en haut de l'écran de note ; page rechargée : la dernière chanson notée avant celle-ci
  let faites = $state([])
  let precedent = $derived(fiche ? parId[faites.findLast((x) => x !== fiche.id && notes[x])
    ?? chansons.findLast((c) => c.ordre < fiche.ordre && notes[c.id])?.id] ?? null : null)
  async function corriger(c) { await enregistrer(0); if (!erreur) ouvrir(c) }
  let explorer = $state(null)
  let rangFiche = $derived(fiche ? chansons.findIndex((x) => x.id === fiche.id) : -1)
  // 1.9 : les voisines de la note en cours parmi les chansons déjà notées (juste au-dessus, juste en dessous)
  let voisins = $derived.by(() => {
    if (!fiche) return { notees: 0, rang: 1 }
    const autres = chansons.filter((c) => c.id !== fiche.id && notes[c.id]).map((c) => ({ c, note: notes[c.id].valeur }))
    const mot = (x) => (notes[x.c.id].commentaire ? 1 : 0)      // 1.54.0 : à note égale, celle dont tu as dit quelque chose
    const haut = autres.filter((x) => x.note > valeur), bas = autres.filter((x) => x.note < valeur)
    return {
      notees: autres.length, rang: haut.length + 1,
      dessus: haut.sort((a, b) => a.note - b.note || mot(b) - mot(a) || a.c.ordre - b.c.ordre)[0] ?? null,
      dessous: bas.sort((a, b) => b.note - a.note || mot(b) - mot(a) || a.c.ordre - b.c.ordre)[0] ?? null,
      egale: autres.filter((x) => x.note === valeur).sort((a, b) => mot(b) - mot(a))[0] ?? null,
      plusHaut: Math.max(0, haut.length - 1), plusBas: Math.max(0, bas.length - 1),
    }
  })
  async function retirer() {
    await ecrire('PUT', 'note', { chanson_id: fiche.id, valeur: null })
    fiche = null
  }
  // 1.72 : les chansons que l'invité veut retrouver : à part des notes, possible aussi après le dévoilement
  let envies = $derived(e?.moi?.envies || [])
  async function vouloir(id, voulue) {
    const d = await ecrire('PUT', 'envie', { chanson_id: id, voulue })
    if (d?.envies && e?.moi) e.moi.envies = d.envies
  }
  let triees = $derived(tri === 'passage' ? chansons : chansons.filter((c) => notes[c.id])
    .sort((a, b) => notes[b.id].valeur - notes[a.id].valeur || !!notes[b.id].plus - !!notes[a.id].plus || a.ordre - b.ordre))
  const place = (id) => { const i = ordre.indexOf(id); return i < 0 ? '' : `${i + 1}${i ? 'e' : 'er'} de ton classement${pointsMiens[id] ? `, ${pointsMiens[id]} point${pointsMiens[id] > 1 ? 's' : ''}` : ''}` }
  // Le pas de la note : au quart de point (1.41 : plus de réglage)
  let cran = $derived(e?.pas_note || 0.25)
  const pas = (d) => { valeur = Math.max(0, Math.min(20, Math.round((valeur + d * cran) / cran) * cran)); touche = true; aConfirmer = false }

  // ---- classement : flèches, ou glisser par la poignée
  // 1.11 : 72 px (avant 56) pour la ligne du commentaire sous « 3e · noté 15 » ; la hauteur reste fixe (le glisser
  // compte en lignes de HAUTEUR).
  const HAUTEUR = 72
  // 1.11 : la feuille du bas avec le commentaire entier (toucher la ligne ; jamais la poignée ni les flèches)
  let feuille = $state(null)      // id de la chanson montrée
  function deplacer(id, vers) {
    const de = ordre.indexOf(id)
    vers = Math.max(0, Math.min(ordre.length - 1, vers))
    if (de === vers) return false
    const nouveau = ordre.filter((x) => x !== id)
    nouveau.splice(vers, 0, id)
    e.moi.classement = nouveau
    return true
  }
  const envoyerOrdre = () => ecrire('PUT', 'classement', { ordre: e.moi.classement })
  function fleche(id, d) { if (deplacer(id, ordre.indexOf(id) + d)) envoyerOrdre() }
  function saisir(ev, id) {
    ev.currentTarget.setPointerCapture(ev.pointerId)
    glisse = { id, depart: ordre.indexOf(id), y: ev.clientY, bouge: false }
  }
  function tirer(ev) {
    if (!glisse) return
    const vers = glisse.depart + Math.round((ev.clientY - glisse.y) / HAUTEUR)
    if (deplacer(glisse.id, vers)) glisse.bouge = true
  }
  function lacher() {
    const bouge = glisse?.bouge
    glisse = null
    if (bouge) envoyerOrdre()
  }
  const auto = () => ecrire('PUT', 'classement', { auto: true })

  async function envoyer() {
    confirmer = false
    if (await ecrire('POST', 'envoyer')) await lire()
  }
  async function modifier() { if (await ecrire('POST', 'modifier')) await lire() }
</script>

{#if e && e.etat !== 'brouillon' && !depart}<Ouverture />{/if}
<svelte:window onkeydown={(ev) => { if (ev.key === 'Escape' && feuille !== null) feuille = null }} />

<main class="mx-auto min-h-dvh max-w-lg px-4 pt-[calc(1rem+env(safe-area-inset-top))] pb-[calc(6.5rem+env(safe-area-inset-bottom))]">
  {#if ferme}
    <div class="grid min-h-[80dvh] place-items-center text-center">
      <div><p class="flex justify-center text-[clamp(4rem,12vw,8rem)]"><Embleme src={image('logo')} plaque={e?.images?.logo_plaque} /></p><p class="mt-4 text-intertitre">Cette soirée est terminée.</p><p class="text-secondaire text-muted-foreground">Le lien n'est plus valable.</p></div>
    </div>

  {:else if !e}
    <div class="grid min-h-[80dvh] place-items-center text-center">
      <div><p class="flex justify-center text-[clamp(4rem,12vw,8rem)]"><Embleme src={image('logo')} plaque={e?.images?.logo_plaque} /></p><p class="mt-4 text-secondaire text-muted-foreground" role="status">{erreur || 'Ouverture…'}</p></div>
    </div>

  {:else if e.etat === 'brouillon'}
    <Attente />

  {:else}
    {#if image('banniere')}<img src={image('banniere')} alt="" class="mb-3 block h-auto max-h-60 w-full rounded-2xl object-cover" data-banniere />{/if}
    <header class="mb-4 flex items-start gap-3">
      <div class="min-w-0 flex-1">
        <h1 class="text-grand font-light tracking-tight">{e.nom}</h1>
        <p class="text-secondaire text-muted-foreground">{e.concours} {e.annee}, {EMISSIONS[e.emission].toLowerCase()}{e.moi ? ` · ${e.moi.prenom}` : ''}{photos && e.photos.soiree ? ` · ${e.photos.soiree} photo${e.photos.soiree > 1 ? 's' : ''}` : ''}</p>
      </div>
      {#if e.decor && !saisie && e.etat !== 'devoilee'}<Clins {jeton} />{/if}
      {#if photos}<Photo {jeton} {tel} onenvoye={photoRecue} />{/if}
    </header>
    {#if erreur}<p class="mb-3 rounded-xl border border-destructive/60 px-4 py-2 text-secondaire" role="alert">{erreur}</p>{/if}
    {#if e.moi?.chanson_ajoutee && e.etat === 'ouverte'}
      <!-- 1.18 : l'hôte a ajouté une chanson après ton envoi : ton classement est rouvert -->
      <p class="mb-3 rounded-xl border border-primary/60 bg-card px-4 py-2 text-secondaire" role="status" data-chanson-ajoutee>
        <strong>Une chanson a été ajoutée</strong> : note-la, puis renvoie ton classement.
      </p>
    {/if}
    {#if saisie && e.moi && e.etat === 'ouverte'}
      <div class="mb-4 flex flex-wrap items-center gap-3 rounded-2xl border border-primary/60 bg-card p-4 text-secondaire" role="status">
        <p class="mr-auto"><strong>Grille papier de {e.moi.prenom}</strong> : tu recopies ses notes et son classement, puis tu envoies à sa place. Cet onglet est à part : ton propre prénom n'est pas touché.</p>
        <Button variant="outline" size="sm" onclick={finirSaisie}>Fermer la saisie</Button>
      </div>
    {/if}

    {#if e.etat === 'devoilement'}
      <Spectacle {appel} regie={estHote ? regie : null} />

    {:else if e.etat === 'devoilee'}
      {#if resultats}
        <!-- 1.58 : le reste de la soirée s'explore par les onglets du bas -->
        <Explorer bind:this={explorer} {appel} {resultats} {parId} moi={e.moi?.id ?? null} decor={!!e.decor} {envies} onvoulue={e.moi ? vouloir : null} portrait={(id) => `/invite/${jeton}/api/portrait/${id}`}>
        {@const monPodium = resultats.invites.find((i) => i.id === e.moi?.id)?.points.slice(-3).reverse() || []}
        {#if e.moi && !estHote && !saisie && resultats.jumeaux}
          <!-- 1.6.2 : le jumeau toujours, même sans Immich ; « Immortaliser » seulement si les photos sont actives -->
          <Jumeaux {jeton} {tel} moi={e.moi.id} jumeaux={resultats.jumeaux} {photos} onenvoye={(c) => { photoRecue(c); relireResultats() }} />
        {/if}
        <h2 class="text-intertitre font-semibold">Le podium de la soirée</h2>
        <Podium places={resultats.classement.slice(0, 3).map((l) => ({ c: parId[l.chanson], points: l.total }))} />
        {#each resultats.notre_pays || [] as b (b.chanson)}
          <!-- 1.12 : notre pays, après le podium -->
          <div class="mt-4"><NotrePays bilan={b} chanson={parId[b.chanson]} /></div>
        {/each}
        {#if monPodium.length}
          <p class="mt-4 text-center text-secondaire text-muted-foreground">Ton podium</p>
          <Podium petit places={monPodium.map((p) => ({ c: parId[p.chanson], points: p.points }))} />
        {/if}
        {#if e.moi}<Envies nom={e.nom} chansons={envies.map((id) => parId[id]).filter(Boolean)} onretirer={(id) => vouloir(id, false)} />{/if}
        <VraisVotes {resultats} {parId} soiree={estHote ? regie : null} onchange={async () => { resultats = await appel('GET', 'resultats'); luResultats = Date.now() }} />
        <h2 class="mt-6 text-intertitre font-semibold">Le classement de la soirée</h2>
        <ol class="mt-3 grid grid-cols-[minmax(0,1fr)] gap-1">
          {#each resultats.classement as l (l.chanson)}
            {@const c = parId[l.chanson]}
            <li><BoutonNu class="nu-invite-rang {l.rang === 1 ? 'bg-primary text-primary-foreground' : 'bg-card'}" onclick={() => explorer?.voirPays(l.chanson)}>
              <span class="w-6 text-right text-secondaire opacity-70">{l.rang}</span><span class="min-w-0 truncate"><Drapeau pays={c.pays} code={c.code_pays} />{c.pays}</span>
              <span class="chiffre ml-auto text-intertitre">{l.total}</span>
            </BoutonNu></li>
          {/each}
        </ol>
        {#if resultats.affinites}
          <h2 class="mt-6 mb-3 text-intertitre font-semibold">Écarts et affinités</h2>
          <Affinites compact affinites={resultats.affinites} chansons={parId}
                     prenoms={Object.fromEntries(resultats.invites.map((i) => [i.id, i.prenom]))} />
        {/if}
        </Explorer>
      {:else}<p class="text-secondaire text-muted-foreground">Lecture des résultats…</p>{/if}

    {:else if !e.moi}
      {#if e.etat === 'ouverte'}
        <!-- 1.19 : photos, puis choix de la photo de la carte -->
        <QuiEsTu {jeton} invites={e.invites} onchoisi={arriver} />
      {:else}
        <h2 class="text-intertitre font-light">Qui es-tu ?</h2>
        <ul class="mt-4 grid grid-cols-2 gap-2">
          {#each e.invites as p (p.id)}
            <li><BoutonNu class="nu-invite-prenom" disabled={p.pris} onclick={() => choisir(p)}>{p.prenom}{#if p.pris}<span class="block text-petit font-normal">déjà là</span>{/if}</BoutonNu></li>
          {/each}
        </ul>
        <p class="mt-4 text-secondaire text-muted-foreground">Ton prénom est grisé alors que ce n'est pas toi ? Demande à l'hôte de le libérer.</p>
      {/if}
      {#if estHote && regie}<div class="mt-6">{@render carteDevoiler()}</div>{/if}

    {:else if e.etat === 'ouverte' && !saisie && !e.moi.carte && !nbNotees}
      <!-- 1.19 : prénom pris, photo de la carte pas encore choisie (page rechargée entre les deux) -->
      <QuiEsTu {jeton} invites={e.invites} moi={{ id: e.moi.id, prenom: e.moi.prenom }} seulementPhoto onchoisi={arriver} />

    {:else}
      {#if nbNotees === 0 && !saisie}
        <p class="mb-4 rounded-2xl border bg-card p-4 text-justify text-secondaire hyphens-auto">Note chaque chanson sur 20. À la fin, range tes chansons : tes dix premières reçoivent 12, 10, 8, 7… 1 point. C'est ce classement qui compte.{#if hors.size}{' '}Comme au concours, notre pays se note et se classe, mais ne reçoit pas de points : ils passent à la chanson suivante.{/if}
          <BoutonNu class="mt-1 block text-muted-foreground underline" onclick={() => { e.moi = null; tel = ''; try { saisie ? sessionStorage.removeItem(CLE_SAISIE) : localStorage.removeItem(CLE) } catch { /* rien */ } }}>Ce n'est pas mon prénom</BoutonNu></p>
      {/if}

      {#if onglet === 'chansons' && saisie && ouverte && !envoye}
        <!-- 1.8 : grille papier recopiée par l'hôte, toute la liste d'un coup (note et mot), puis le classement -->
        <SaisieGrille bind:this={grille} {chansons} {notes} {cran} {ecrire} onclassement={() => { fiche = null; onglet = 'classement'; scrollTo(0, 0) }} />
      {:else if onglet === 'chansons'}
        {#if ouverte && nbNotees > 0}
          <!-- 1.46 (Conseil) : les consignes restent accessibles après le mode d'emploi de la télé -->
          <details class="mb-3 rounded-xl border bg-card px-4 py-3 text-secondaire" data-consignes>
            <summary class="cursor-pointer font-medium">Comment ça marche ?</summary>
            <ol class="mt-2 grid grid-cols-[minmax(0,1fr)] list-decimal gap-1 pl-5 text-muted-foreground">
              <li>Note chaque chanson sur 20 pendant l'émission.</li>
              <li>Range tes chansons dans « Mon classement » : tes dix premières reçoivent 12, 10, 8, 7… 1 point.</li>
              <li>Après la dernière chanson, touche « Envoyer mon classement ». Tu peux encore le modifier jusqu'au dévoilement.</li>
            </ol>
          </details>
        {/if}
        <ol class="grid grid-cols-[minmax(0,1fr)] gap-1.5">
          {#each chansons as c (c.id)}
            <li><BoutonNu class={['nu-invite-chanson', e.chanson_en_cours === c.id && 'en-cours']} onclick={() => ouvrir(c)}>
              <span class="w-6 shrink-0 text-right text-secondaire text-muted-foreground">{c.ordre}</span>
              <span class="shrink-0 text-grand"><Drapeau pays={c.pays} code={c.code_pays} seul /></span>
              <span class="min-w-0 flex-1 text-left"><span class="block truncate font-medium">{c.pays}</span>
                <span class="block truncate text-secondaire text-muted-foreground">{c.artiste}{c.titre ? ', ' + c.titre : ''}</span></span>
              {@render marques(c.id)}
              {#if notes[c.id]}<span class="chiffre text-grand">{note(notes[c.id].valeur)}</span>{:else}<span class="text-secondaire text-primary">Noter</span>{/if}
            </BoutonNu></li>
          {/each}
        </ol>

      {:else if onglet === 'classement'}
        {#if !ordre.length}
          <p class="rounded-2xl border bg-card p-4 text-secondaire text-muted-foreground">Ton classement apparaîtra ici dès ta première note.</p>
        {:else}
          <div class="mb-3 grid grid-cols-3 gap-1 rounded-xl border p-1" role="group" aria-label="Afficher par">
            {#each [['passage', 'Passage'], ['note', 'Note'], ['classement', 'Classement']] as [cle, nom] (cle)}
              <BoutonNu class="nu-invite-onglet" aria-pressed={tri === cle} onclick={() => (tri = cle)} data-tri={cle}>{nom}</BoutonNu>
            {/each}
          </div>
          {#if tri !== 'classement'}
          <ol class="grid grid-cols-[minmax(0,1fr)] gap-1.5" data-liste-triee={tri}>
            {#each triees as c (c.id)}
              <li><BoutonNu class="nu-invite-chanson" onclick={() => ouvrir(c)}>
                <span class="w-6 shrink-0 text-right text-secondaire text-muted-foreground">{c.ordre}</span>
                <span class="shrink-0 text-grand"><Drapeau pays={c.pays} code={c.code_pays} seul /></span>
                <span class="min-w-0 flex-1 text-left"><span class="block truncate font-medium">{c.pays}</span>
                  <span class="block truncate text-secondaire text-muted-foreground">{c.artiste}{c.titre ? ', ' + c.titre : ''}</span>
                  <span class="block truncate text-petit text-muted-foreground">{notes[c.id] ? [place(c.id), direPlus(notes[c.id].plus)].filter(Boolean).join(' · ') : 'Pas encore notée'}</span></span>
                {@render marques(c.id)}
                {#if notes[c.id]}<span class="chiffre text-grand">{note(notes[c.id].valeur)}</span>{:else}<span class="text-secondaire text-primary">Noter</span>{/if}
              </BoutonNu></li>
            {/each}
          </ol>
          <p class="mt-3 text-secondaire text-muted-foreground">Pour déplacer une chanson, reviens à « Classement ».</p>
          {:else}
          <p class="text-justify hyphens-auto mb-3 text-secondaire text-muted-foreground">Rangé d'après tes notes ; à égalité, le petit plus passe devant. Glisse une ligne par sa poignée, ou utilise les flèches : tes notes ne changent pas.</p>
          <ol class="grid" style="touch-action: pan-y; grid-template-columns: minmax(0, 1fr)">
            {#each ordre as id, i (id)}
              {@const c = parId[id]}
              <li animate:flip={{ duration: 180 }} class="rang" class:tenu={glisse?.id === id} class:dixieme={id === dixieme && i < ordre.length - 1} class:notre={hors.has(id)} style="height: {HAUTEUR}px">
                <span class="chiffre w-8 shrink-0 text-right text-intertitre {pointsMiens[id] ? 'text-primary' : 'text-muted-foreground'}" title={hors.has(id) ? 'notre pays : aucun point' : pointsMiens[id] ? `${pointsMiens[id]} points` : 'aucun point'}>{hors.has(id) ? '0' : pointsMiens[id] || '·'}</span>
                {#if notes[id]?.commentaire || notes[id]?.plus}
                  <!-- 1.11 : le début de son commentaire ; un toucher montre tout -->
                  <BoutonNu class="nu-invite-ligne-avis min-w-0 flex-1 text-left" aria-label="Voir {notes[id].commentaire ? 'le commentaire' : 'le petit plus'} sur {c.pays}" aria-haspopup="dialog" onclick={() => (feuille = id)}>
                    <span class="flex min-w-0 items-center gap-1.5"><span class="truncate"><Drapeau pays={c.pays} code={c.code_pays} />{c.pays}</span>{#if notes[id].plus}<ThumbsUp class="size-4 shrink-0 text-primary" aria-label="Petit plus" />{/if}</span>
                    <span class="block truncate text-petit text-muted-foreground">{i + 1}{i ? 'e' : 'er'} · noté {note(notes[id]?.valeur)}{#if hors.has(id)} · <span class="notre-marque">Notre pays · 0 pt</span>{/if}</span>
                    <span class="avis block truncate text-petit">{notes[id].commentaire ? `« ${notes[id].commentaire} »` : direPlus(notes[id].plus)}</span>
                  </BoutonNu>
                {:else}
                  <span class="min-w-0 flex-1"><span class="block truncate"><Drapeau pays={c.pays} code={c.code_pays} />{c.pays}</span>
                    <span class="block truncate text-petit text-muted-foreground">{i + 1}{i ? 'e' : 'er'} · noté {note(notes[id]?.valeur)}{#if hors.has(id)} · <span class="notre-marque">Notre pays · 0 pt</span>{/if}</span></span>
                {/if}
                {#if ouverte}
                  <BoutonNu class="nu-invite-fleche" aria-label="Monter {c.pays}" disabled={i === 0} onclick={() => fleche(id, -1)}><ChevronUp class="size-5" /></BoutonNu>
                  <BoutonNu class="nu-invite-fleche" aria-label="Descendre {c.pays}" disabled={i === ordre.length - 1} onclick={() => fleche(id, 1)}><ChevronDown class="size-5" /></BoutonNu>
                  <BoutonNu class="nu-invite-fleche nu-invite-poignee" aria-label="Glisser {c.pays}" onpointerdown={(ev) => saisir(ev, id)} onpointermove={tirer} onpointerup={lacher} onpointercancel={lacher}><Grip class="size-5" /></BoutonNu>
                {/if}
              </li>
            {/each}
          </ol>
          {#if e.moi.classement_main}<BoutonNu class="mt-3 text-secondaire text-muted-foreground underline" onclick={auto}>Reclasser d'après mes notes</BoutonNu>{/if}
          {/if}
        {/if}

      {:else}
        {#if regie}
          <!-- vue de l'hôte : où en est chacun, sans aucune note -->
          <p class="mb-3 flex items-center justify-between gap-3 text-secondaire">
            <span class="text-muted-foreground">{regie.participants.filter((p) => p.etat === 'envoye').length} classements envoyés sur {regie.participants.length}</span>
            <a class="underline" href="/">Retour à la régie</a>
          </p>
          {@render carteDevoiler()}
          <ul class="mb-4 grid grid-cols-[minmax(0,1fr)] gap-2" aria-label="Avancement des invités">
            {#each regie.participants as p (p.id)}
              <li class="flex items-center gap-3 rounded-xl border bg-card px-4 py-3">
                <span class="size-2.5 rounded-full {p.etat === 'envoye' ? 'bg-primary' : p.etat === 'en_cours' ? 'bg-foreground/50' : 'border border-muted-foreground'}"></span>
                <span class="font-medium">{p.prenom}</span>
                {#if p.jury}<span class="rounded-full border px-2 text-petit text-muted-foreground">jury</span>{/if}
                <span class="ml-auto text-secondaire text-muted-foreground">{p.etat === 'envoye' ? 'A envoyé' : p.etat === 'attendu' ? 'Pas arrivé' : `${p.notees} / ${chansons.length} notées`}</span>
              </li>
            {/each}
          </ul>
        {:else}
        <ul class="grid grid-cols-[minmax(0,1fr)] gap-2">
          {#each e.invites as p (p.id)}
            <li class="flex items-center gap-3 rounded-xl border bg-card px-4 py-3">
              <span class="size-2.5 rounded-full {p.envoye ? 'bg-primary' : p.pris ? 'bg-foreground/50' : 'border border-muted-foreground'}"></span>
              <span class="mr-auto font-medium">{p.prenom}</span>
              <span class="text-secondaire text-muted-foreground">{p.envoye ? 'A envoyé' : p.pris ? 'Note' : 'Pas arrivé'}</span>
            </li>
          {/each}
        </ul>
        {/if}
      {/if}

      <!-- Bas d'écran : l'envoi, puis les trois onglets -->
      <div class="fixed inset-x-0 bottom-0 z-10 border-t bg-background/95 px-4 pt-2 pb-[calc(0.5rem+env(safe-area-inset-bottom))] backdrop-blur">
        <div class="mx-auto max-w-lg">
          {#if envoye}
            <p class="flex items-center justify-between gap-3 text-secondaire"><span class="text-primary">Classement envoyé, tu n'as plus rien à faire.</span>
              <BoutonNu class="underline text-muted-foreground" onclick={modifier}>Modifier</BoutonNu></p>
          {:else if saisie && ouverte && onglet === 'chansons'}
            <!-- 1.8 : en saisie, le bouton attend la fin des enregistrements (SaisieGrille.passer) -->
            <Button class="w-full" size="lg" disabled={!nbNotees} onclick={() => grille?.passer()}>Passer au classement</Button>
          {:else if nbNotees && onglet === 'chansons'}
            <!-- d'abord les notes, puis le classement : le gros bouton mène à l'étape suivante -->
            {#if nbNotees < chansons.length}<p class="mb-1 text-center text-petit text-muted-foreground">{chansons.length - nbNotees} chanson{chansons.length - nbNotees > 1 ? 's' : ''} pas encore notée{chansons.length - nbNotees > 1 ? 's' : ''}</p>{/if}
            <Button class="w-full" size="lg" variant={nbNotees < chansons.length ? 'outline' : 'default'} onclick={() => { fiche = null; onglet = 'classement'; scrollTo(0, 0) }}>Passer au classement</Button>
          {:else if nbNotees && onglet === 'classement'}
            <Button class="w-full" size="lg" onclick={() => (confirmer = true)}>Envoyer mon classement</Button>
          {/if}
          <nav class="mt-2 grid grid-cols-3 gap-1" aria-label="Sections">
            {#each [['chansons', `Chansons ${nbNotees}/${chansons.length}`], ['classement', 'Mon classement'], ['invites', 'Les invités']] as [cle, nom]}
              <BoutonNu class="nu-invite-onglet" aria-current={onglet === cle ? 'page' : undefined} onclick={() => { onglet = cle; if (cle === 'invites' && estHote) lireRegie() }}>{nom}</BoutonNu>
            {/each}
          </nav>
        </div>
      </div>
    {/if}
  {/if}
</main>

{#snippet marques(id)}
  {#if notes[id]?.plus}<ThumbsUp class="size-4 shrink-0 text-primary" aria-label="Petit plus" />{/if}
  {#if envies.includes(id)}<Bookmark class="size-4 shrink-0 text-muted-foreground" aria-label="À télécharger" />{/if}
{/snippet}

{#snippet voisine(x)}
  <div class="voisine">
    <span class="text-grand leading-none"><Drapeau pays={x.c.pays} code={x.c.code_pays} seul /></span>
    <span class="min-w-0 flex-1"><span class="block truncate font-medium">{x.c.pays}</span>
      {#if x.c.titre}<span class={["reste block truncate text-petit text-muted-foreground", precedent && "serre", precedent && aLire && "hidden"]}>{x.c.titre}</span>{/if}
      <!-- 1.50 (demande du propriétaire du 25/12/2026) : ce que tu en avais dit, pour comparer -->
      {#if notes[x.c.id]?.commentaire}<span class="mot text-petit" data-mot>« {notes[x.c.id].commentaire} »</span>
      {:else}<span class="block text-petit text-muted-foreground" data-sans-mot>Tu n'as rien écrit</span>{/if}</span>
    <span class="chiffre text-intertitre">{note(x.note)}</span>
  </div>
{/snippet}

{#snippet carteDevoiler()}
{#if regie.etat === 'ouverte'}
  {@const restants = regie.participants.filter((p) => p.etat !== 'envoye').length}
  <div class="mb-4 rounded-xl border bg-card p-4">
    {#if restants && !forcerDevoiler}
      <p class="text-secondaire text-muted-foreground">{restants} invité{restants > 1 ? 's n\'ont' : ' n\'a'} pas encore envoyé.</p>
      <BoutonNu class="mt-2 text-secondaire underline" onclick={() => (forcerDevoiler = true)}>Dévoiler quand même…</BoutonNu>
    {:else}
      {#if restants}<p class="mb-2 text-secondaire">Ceux qui n'ont pas envoyé comptent avec leur classement du moment ; ceux qui n'ont rien noté sont écartés.</p>{/if}
      <BoutonNu class="nu-invite-suivante w-full" onclick={devoilerDepuisTelephone}>Dévoiler le classement</BoutonNu>
      <p class="mt-2 text-petit text-muted-foreground">Le classement s'affichera sur le téléphone de chacun ; c'est toi qui feras avancer.</p>
    {/if}
  </div>
{/if}
{/snippet}

{#if fiche}
  <!-- 1.74 (choix du propriétaire, maquette A du 31/12/2026) : trois onglets ; la note, le curseur et les boutons restent en bas quoi qu'on lise -->
  <div class="fixed inset-0 z-20 flex flex-col bg-background" role="dialog" aria-label="Noter {fiche.pays}">
    <div class="shrink-0 px-4 pt-[calc(1rem+env(safe-area-inset-top))]">
    <div class="flex items-start gap-3">
      <div class="min-w-0 flex-1">
        <p class="text-secondaire text-muted-foreground">Chanson {fiche.ordre} sur {chansons.length}</p>
        <h2 class="text-titre font-light tracking-tight wrap-anywhere"><Drapeau pays={fiche.pays} code={fiche.code_pays} />{fiche.pays}</h2>
      </div>
      <Plus pays={fiche.pays} {plus} voulue={envies.includes(fiche.id)} onplus={(v) => { plus = v; touche = true; aConfirmer = false }} onvoulue={(v) => vouloir(fiche.id, v)} />
    </div>
    <p class="wrap-anywhere text-muted-foreground">{fiche.artiste}{fiche.titre ? ', ' + fiche.titre : ''}</p>
    {#if aLire}
      <div class="volets" role="tablist" aria-label="Sur cette chanson">
        {#each [['note', 'Ma note'], ...(aLire.texte.length ? [['paroles', 'Paroles']] : []), ...(aLire.infosOk ? [['infos', 'Infos']] : [])] as [id, nom] (id)}
          <BoutonNu class="nu-volet" role="tab" aria-selected={volet === id} onclick={() => allerVolet(id)} data-volet={id}>{nom}</BoutonNu>
        {/each}
      </div>
    {/if}
    </div>
    <div class="flex min-h-0 flex-1 flex-col overflow-y-auto overscroll-contain px-4 py-3" bind:this={corpsFiche} data-corps={volet}>
    {#if volet === 'paroles' && aLire}<Paroles donnees={aLire} />
    {:else if volet === 'infos' && aLire}<Infos donnees={aLire} pays={fiche.pays} />
    {:else}
    {#if precedent}<Precedent chanson={precedent} valeur={notes[precedent.id].valeur} commentaire={notes[precedent.id].commentaire} corriger={() => corriger(precedent)} />{/if}
    <!-- 1.9 (choix du propriétaire, visuel 6b) : la chanson en grande carte, entre ses voisines déjà notées -->
    <div class="my-auto">
      <p class={["reste mb-1 text-center text-petit text-muted-foreground", precedent && "serre", precedent && aLire && "hidden"]}>{voisins.dessus ? (voisins.plusHaut ? `${voisins.plusHaut} autre${voisins.plusHaut > 1 ? 's' : ''} plus haut` : 'Rien plus haut') : (voisins.notees ? 'Ta meilleure note pour l\'instant' : '')}</p>
      {#if voisins.dessus}{@render voisine(voisins.dessus)}{/if}
      <div class="carte-note" aria-live="polite">
        <span class="text-titre leading-none"><Drapeau pays={fiche.pays} code={fiche.code_pays} seul /></span>
        <span class="min-w-0 flex-1"><span class="block truncate font-semibold">{fiche.pays}</span></span>
        <span class="chiffre" style="font-size: 3.6rem; line-height: 1">{note(valeur)}</span>
      </div>
      {#if voisins.egale}<p class="mt-1 text-center text-petit" style="color: #ffd84d">Même note que <Drapeau pays={voisins.egale.c.pays} code={voisins.egale.c.code_pays} />{voisins.egale.c.pays}{voisins.egale.c.titre ? ', ' + voisins.egale.c.titre : ''}{#if notes[voisins.egale.c.id].commentaire}<span class="mot egale" data-mot>« {notes[voisins.egale.c.id].commentaire} »</span>{/if}</p>{/if}
      {#if voisins.dessous}{@render voisine(voisins.dessous)}{/if}
      <p class={["reste mt-1 text-center text-petit text-muted-foreground", precedent && "serre", precedent && aLire && "hidden"]}>{voisins.dessous ? (voisins.plusBas ? `${voisins.plusBas} autre${voisins.plusBas > 1 ? 's' : ''} plus bas` : 'Rien plus bas') : (voisins.notees ? 'Ta plus petite note pour l\'instant' : '')}</p>
    </div>
    <label class="champ">Un mot sur cette chanson (signé, lu au dévoilement)
      <textarea bind:value={commentaire} oninput={() => (touche = true)} rows="2" maxlength="280"></textarea>
    </label>
    <p class="mt-2 flex min-h-5 items-center text-petit text-muted-foreground">
      {#if notes[fiche.id]}<BoutonNu class="underline" onclick={retirer}>Retirer ma note</BoutonNu>
      {:else if aConfirmer}Tu n'as pas bougé la note.&nbsp;<BoutonNu class="underline" onclick={() => enregistrer(1, true)}>Passer sans noter</BoutonNu>
      {:else if !touche}Pas encore notée : bouge le curseur.{/if}
    </p>
    {/if}
    </div>
    <div class="socle">
      <div class="flex items-center gap-3">
        <BoutonNu class="nu-invite-demi" aria-label="Un cran de moins" onclick={() => pas(-1)}>−</BoutonNu>
        <input type="range" min="0" max="20" step={cran} bind:value={valeur} style="--rempli: {valeur * 5}%" oninput={() => { touche = true; aConfirmer = false }} aria-label="Note sur 20" class="curseur min-w-0 flex-1" />
        <BoutonNu class="nu-invite-demi" aria-label="Un cran de plus" onclick={() => pas(1)}>+</BoutonNu>
        {#if volet !== 'note'}<span class="chiffre min-w-14 shrink-0 text-right text-titre leading-none" aria-live="polite" data-note-bas>{note(valeur)}</span>{/if}
      </div>
    {#if erreur}<p class="mt-2 text-secondaire text-destructive" role="alert">{erreur}</p>{/if}
      {#if volet !== 'note' && aConfirmer}<p class="mt-2 text-petit text-muted-foreground">Tu n'as pas bougé la note.&nbsp;<BoutonNu class="underline" onclick={() => enregistrer(1, true)}>Passer sans noter</BoutonNu></p>{/if}
    <div class="mt-2 grid grid-cols-2 gap-2">
      <Button variant="outline" size="lg" onclick={() => enregistrer(0)}>Retour à la liste</Button>
      <BoutonNu class="nu-invite-suivante" onclick={() => enregistrer(1)} data-suite>{aConfirmer ? `Laisser ${note(valeur)} ? Confirmer` : rangFiche >= chansons.length - 1 ? 'Terminer' : 'Suivante'}</BoutonNu>
    </div>
    </div>
  </div>
{/if}

{#if feuille !== null && parId[feuille]}
  {@const c = parId[feuille]}
  {@const r = ordre.indexOf(feuille)}
  <!-- 1.11 : la feuille du commentaire entier ; un toucher à côté, « Fermer » ou Échap la referment -->
  <BoutonNu class="fixed inset-0 z-20 cursor-default bg-black/50" aria-label="Fermer le commentaire" onclick={() => (feuille = null)}></BoutonNu>
  <div class="feuille fixed inset-x-0 bottom-0 z-30 mx-auto max-w-lg rounded-t-2xl border bg-card px-5 pt-4 pb-[calc(1rem+env(safe-area-inset-bottom))]"
       role="dialog" aria-modal="true" aria-label="Commentaire sur {c.pays}">
    <div class="flex items-start gap-3">
      <span class="text-titre leading-none"><Drapeau pays={c.pays} code={c.code_pays} seul /></span>
      <div class="min-w-0 flex-1">
        <p class="truncate text-intertitre font-medium">{c.pays}</p>
        <p class="truncate text-secondaire text-muted-foreground">{c.artiste}{c.titre ? ', ' + c.titre : ''}</p>
      </div>
      <span class="chiffre text-titre">{note(notes[feuille]?.valeur)}</span>
    </div>
    <p class="mt-1 text-petit text-muted-foreground">{r + 1}{r ? 'e' : 'er'} de ton classement · noté {note(notes[feuille]?.valeur)} sur 20</p>
    {#if notes[feuille]?.plus}<p class="mt-3 flex items-center gap-2 text-secondaire"><ThumbsUp class="size-4 shrink-0 text-primary" aria-hidden="true" />{direPlus(notes[feuille].plus)}</p>{/if}
    {#if notes[feuille]?.commentaire}<p class="mt-3 max-h-[40dvh] overflow-y-auto text-courant break-words whitespace-pre-line">« {notes[feuille].commentaire} »</p>{/if}
    <Button class="mt-4 w-full" variant="outline" size="lg" onclick={() => (feuille = null)}>Fermer</Button>
  </div>
{/if}

{#if confirmer}
  <div class="fixed inset-0 z-20 grid place-items-end bg-black/60 p-4 sm:place-items-center" role="alertdialog" aria-label="Envoyer mon classement">
    <div class="w-full max-w-md rounded-2xl border bg-card p-5">
      <h2 class="text-intertitre font-semibold">Envoyer mon classement ?</h2>
      {#if nbNotees < chansons.length}
        <p class="mt-2 text-secondaire">Tu n'as pas noté {chansons.length - nbNotees} chanson{chansons.length - nbNotees > 1 ? 's' : ''} : elles ne recevront aucun point de toi.</p>
      {/if}
      <p class="mt-2 text-secondaire text-muted-foreground">Tu pourras encore le modifier tant que le dévoilement n'a pas commencé.</p>
      <div class="mt-4 flex justify-end gap-2"><Button variant="outline" onclick={() => (confirmer = false)}>Pas encore</Button><Button onclick={envoyer}>Envoyer mon classement</Button></div>
    </div>
  </div>
{/if}

<style>
  /* 1.9 : écran de notation façon 6b */
  .carte-note { display: flex; align-items: center; gap: 0.8rem; margin: 0.4rem 0; border-radius: 1.1rem; padding: 0.8rem 1rem;
    background: color-mix(in oklab, var(--primary) 22%, var(--background)); border: 2px solid var(--primary);
    box-shadow: 0 0 1.8rem color-mix(in oklab, var(--primary) 25%, transparent); }
  .mot { display: block; max-height: 2.6em; overflow: hidden; margin-top: 0.1rem; line-height: 1.3; font-style: italic; color: #e4d8d1; overflow-wrap: anywhere; }
  @media (max-height: 700px) { .mot { max-height: 1.3em; } .carte-note { padding-block: 0.3rem; } .reste.serre, .mot.egale { display: none; } }      /* petit téléphone : les boutons restent à l'écran */
  .voisine { display: flex; align-items: center; gap: 0.7rem; min-height: 3.4rem; margin: 0.3rem 0; border-radius: 0.9rem; padding: 0.4rem 0.9rem;
    background: var(--card); border: 1px solid var(--border); }
  :global(.nu-invite-prenom) { width: 100%; min-height: 4rem; border-radius: 1rem; border: 1px solid var(--border); background: var(--card); font-size: 1.15rem; font-weight: 500; }
  :global(.nu-invite-prenom):disabled { opacity: 0.4; cursor: default; }
  :global(.nu-invite-chanson) { display: flex; width: 100%; min-height: 3.75rem; align-items: center; gap: 0.75rem; border-radius: 0.9rem; border: 1px solid var(--border); background: var(--card); padding: 0.4rem 0.9rem; }
  :global(.nu-invite-rang) { display: flex; width: 100%; min-height: 2.75rem; align-items: center; gap: 0.75rem; border-radius: 0.5rem; padding-inline: 0.75rem; text-align: left; }
  :global(.nu-invite-rang):focus-visible { outline: 2px solid var(--primary); outline-offset: 2px; }
  :global(.nu-invite-chanson.en-cours) { border-color: var(--primary); box-shadow: inset 3px 0 0 var(--primary); }
  .rang { display: flex; align-items: center; gap: 0.6rem; border-bottom: 1px solid var(--border); background: var(--background); }
  .rang.dixieme { border-bottom: 2px solid var(--primary); }
  /* 1.12 : notre pays, classé sans points */
  .notre-marque { color: var(--foreground); }
  .rang.tenu { position: relative; z-index: 1; background: var(--card); box-shadow: 0 6px 18px rgb(0 0 0 / 0.45); }
  :global(.nu-invite-fleche) { display: grid; width: 2.75rem; height: 2.75rem; place-items: center; border-radius: 0.6rem; color: var(--muted-foreground); }
  :global(.nu-invite-fleche):disabled { opacity: 0.25; cursor: default; }
  :global(.nu-invite-poignee) { touch-action: none; cursor: grab; }
  :global(.nu-invite-ligne-avis) { display: block; align-self: stretch; padding: 0.35rem 0; border-radius: 0.5rem; }
  :global(.nu-invite-ligne-avis):focus-visible { outline: 2px solid var(--primary); outline-offset: 2px; }
  :global(.nu-invite-ligne-avis) .avis { color: color-mix(in oklab, var(--foreground) 72%, var(--muted-foreground)); font-style: italic; }
  .feuille { animation: monter-feuille 0.22s cubic-bezier(0.2, 0.8, 0.2, 1) both; }
  @keyframes monter-feuille { from { transform: translateY(100%); } to { transform: none; } }
  @media (prefers-reduced-motion: reduce) { .feuille { animation: none; } }
  :global(.nu-invite-onglet) { min-height: 2.75rem; border-radius: 0.7rem; font-size: 0.85rem; color: var(--muted-foreground); }
  :global(.nu-invite-onglet[aria-current="page"]), :global(.nu-invite-onglet[aria-pressed="true"]) { background: var(--secondary); color: var(--foreground); }
  /* 1.74 : les onglets, et le bas qui ne bouge pas */
  .volets { display: grid; grid-auto-columns: minmax(0, 1fr); grid-auto-flow: column; gap: 0.25rem; margin-top: 0.75rem; border-radius: 0.9rem; background: var(--card); padding: 0.25rem; }
  :global(.nu-volet) { min-height: 2.75rem; border-radius: 0.7rem; font-size: 0.95rem; font-weight: 600; }
  :global(.nu-volet[aria-selected="true"]) { background: var(--primary); color: var(--primary-foreground); }
  :global(.nu-volet):focus-visible { outline: 2px solid var(--foreground); outline-offset: 2px; }
  .socle { flex: none; border-top: 1px solid var(--border); background: var(--background); padding: 0.75rem 1rem calc(1rem + env(safe-area-inset-bottom)); }
  :global(.nu-invite-demi) { width: 3.25rem; height: 3.25rem; border-radius: 999px; border: 1px solid var(--border); font-size: 1.6rem; font-weight: 300; }
  /* Le curseur de la note : une barre épaisse, remplie de rose jusqu'à la note, et un gros bouton facile à tenir */
  .curseur { height: 3rem; -webkit-appearance: none; appearance: none; background: transparent; touch-action: none; }
  .curseur::-webkit-slider-runnable-track { height: 1rem; border-radius: 999px;
    background: linear-gradient(to right, var(--primary) var(--rempli), var(--secondary) var(--rempli)); }
  .curseur::-moz-range-track { height: 1rem; border-radius: 999px; background: var(--secondary); }
  .curseur::-moz-range-progress { height: 1rem; border-radius: 999px; background: var(--primary); }
  .curseur::-webkit-slider-thumb { -webkit-appearance: none; width: 2.25rem; height: 2.25rem; margin-top: -0.625rem; border-radius: 999px;
    background: var(--foreground); border: 4px solid var(--primary); box-shadow: 0 2px 8px rgb(0 0 0 / 0.45); }
  .curseur::-moz-range-thumb { width: 2.25rem; height: 2.25rem; border-radius: 999px; background: var(--foreground);
    border: 4px solid var(--primary); box-shadow: 0 2px 8px rgb(0 0 0 / 0.45); }
  .curseur:focus-visible { outline: none; }
  .curseur:focus-visible::-webkit-slider-thumb { outline: 3px solid color-mix(in oklab, var(--primary) 55%, transparent); outline-offset: 2px; }
  :global(.nu-invite-suivante) { min-height: 2.75rem; border-radius: 0.6rem; background: #8f6ad8; color: #fff; font-size: 1rem; font-weight: 500; }
  :global(.nu-invite-suivante):active { transform: translateY(1px); }
  :global(.nu-invite-suivante):focus-visible { outline: 3px solid color-mix(in oklab, #8f6ad8 50%, transparent); outline-offset: 2px; }
</style>
