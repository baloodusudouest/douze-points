<script>
  import Drapeau from '$lib/Drapeau.svelte'
  import BoutonNu from '$lib/components/ui/button/bouton-nu.svelte'
  // Le téléphone d'un invité : choisir son prénom, noter chaque chanson sur 20, ranger son classement, l'envoyer.
  // Tout passe par /invite/<jeton>/api/… ; le serveur ne rend jamais rien des autres avant la fin du dévoilement.
  import { onMount, onDestroy } from 'svelte'
  import { EMISSIONS, note, normaliser, pointsDuClassement } from '$lib/pays.js'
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
  import Envies from './Envies.svelte'
  import ThumbsUp from '@lucide/svelte/icons/thumbs-up'
  import Download from '@lucide/svelte/icons/download'
  import EcranNote from './EcranNote.svelte'
  import Classement from './Classement.svelte'
  import NoteOnglets from './anciens/NoteOnglets.svelte'
  import ClassementOnglets from './anciens/ClassementOnglets.svelte'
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
  let tri = $state('classement')   // 1.83 : « Mon classement » : 'classement' (ses notes, ou son ordre) ou 'passage'
  let ecran = $state('fusion')     // 1.83 : l'écran de note choisi dans les Réglages ('fusion', 'onglets', 'historique')
  let maListe = $state(false)      // 1.83 : la liste des chansons ne montre que celles à télécharger
  let rouvrir = $state(false)      // 1.83 : toucher à un vote parti demande d'abord de le rouvrir
  let confirmer = $state(false)
  let resultats = $state(null)
  let luResultats = 0
  let occupe = 0                   // demandes en cours : la relecture n'écrase pas ce qu'on est en train de faire
  let glisse = false               // une ligne du classement est tenue : pas de relecture
  let minuterie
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
      if (!fiche) ecran = d.ecran_note ?? 'fusion'          // jamais pendant qu'on note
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
    ouvrir(parId[chanson], v && lues[chanson] ? v : null)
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

  // 1.83 : l'écran de note (EcranNote.svelte) tient la note, le mot et le petit plus ; il les envoie en partant.
  let lecture = $state(null)                                    // le volet ouvert dès l'arrivée (la démo)
  const brouillons = {}                                         // un mot écrit sans note : rendu si l'invité revient sur la chanson
  function ouvrir(c, volet = null) {
    lecture = volet
    fiche = c
    lireParoles(c)
    lireParoles(chansons[chansons.findIndex((x) => x.id === c.id) + 1])          // la suivante d'avance
  }
  async function ecrireNote(c, n, corrige = false) {
    const d = await ecrire('PUT', 'note', { chanson_id: c.id, ...n })
    if (d && !corrige) faites = [...faites.filter((x) => x !== c.id), c.id]
    return !!d
  }
  async function retirer() { if (await ecrire('PUT', 'note', { chanson_id: fiche.id, valeur: null })) fiche = null }          // les anciens écrans
  function partir(ou, brouillon = null) {
    if (typeof ou === 'number') return ouvrir(parId[ou])
    brouillons[fiche.id] = brouillon
    const suivante = ou === 'suivante' && chansons[chansons.findIndex((x) => x.id === fiche.id) + 1]
    if (suivante) return ouvrir(suivante)
    fiche = null
    if (ou === 'suivante') { onglet = 'classement'; scrollTo(0, 0) }
  }
  const permis = () => { if (!envoye) return true; rouvrir = true; return false }
  // 1.58 : le pays noté juste avant ; page rechargée : la dernière chanson notée avant celle-ci
  let faites = $state([])
  let precedent = $derived(fiche ? parId[faites.findLast((x) => x !== fiche.id && notes[x])
    ?? chansons.findLast((c) => c.ordre < fiche.ordre && notes[c.id])?.id] ?? null : null)
  let explorer = $state(null)
  // 1.72 : les chansons que l'invité veut retrouver : à part des notes, possible aussi après le dévoilement
  let envies = $derived(e?.moi?.envies || [])
  async function vouloir(id, voulue) {
    const d = await ecrire('PUT', 'envie', { chanson_id: id, voulue })
    if (d?.envies && e?.moi) e.moi.envies = d.envies
    return !!d
  }
  let cran = $derived(e?.pas_note || 0.25)          // au quart de point (1.41 : plus de réglage)
  function ranger(ordre) { e.moi.classement = ordre; return ecrire('PUT', 'classement', { ordre }) }
  const auto = () => ecrire('PUT', 'classement', { auto: true })

  async function envoyer() {
    confirmer = false
    if (await ecrire('POST', 'envoyer')) await lire()
  }
  // 1.83 (choix du propriétaire, 02/01/2027) : une chanson ratée n'empêche pas d'envoyer, mais l'appli prévient d'abord
  let manquantes = $derived(chansons.filter((c) => !notes[c.id]))
  let douze = $derived(parId[ordre.find((id) => pointsMiens[id] === 12)])
  async function modifier() { rouvrir = false; if (await ecrire('POST', 'modifier')) await lire() }
</script>

{#if e && e.etat !== 'brouillon' && !depart}<Ouverture />{/if}
<svelte:window onkeydown={(ev) => { if (ev.key === 'Escape') confirmer = rouvrir = false }} />

<main class="mx-auto min-h-dvh max-w-lg px-4 pt-[calc(1rem+env(safe-area-inset-top))] pb-[calc(8.5rem+env(safe-area-inset-bottom))]">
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
        {#if ecran === 'fusion' && (envies.length || maListe)}
          <div class="mb-3 flex justify-end"><BoutonNu class="nu-invite-filtre" aria-pressed={maListe} onclick={() => (maListe = !maListe)} data-ma-liste><Download class="size-4.5" aria-hidden="true" />Ma liste {envies.length}</BoutonNu></div>
        {/if}
        {#if maListe && !envies.length}<p class="py-8 text-center text-secondaire text-muted-foreground">Ta liste est vide. En notant une chanson, touche l'icône de téléchargement pour la retrouver ici.</p>{/if}
        <ol class="grid grid-cols-[minmax(0,1fr)] gap-1.5">
          {#each maListe ? chansons.filter((c) => envies.includes(c.id)) : chansons as c (c.id)}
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
          {#if ecran !== 'fusion'}
          <ClassementOnglets {chansons} {parId} {notes} {ordre} {hors} {envies} {envoye} main={e.moi.classement_main} historique={ecran === 'historique'} bind:tri
                             onordre={ranger} onauto={auto} onouvrir={(c) => ouvrir(c)} onglisse={(oui) => (glisse = oui)} />
          {:else}
          <Classement {chansons} {parId} {notes} {ordre} points={pointsMiens} {hors} {cran} {envoye} main={e.moi.classement_main} bind:tri {permis}
                      onordre={ranger} onauto={auto} onouvrir={(c) => ouvrir(c)} onecrire={(c, n) => ecrireNote(c, n, true)} onglisse={(oui) => (glisse = oui)} />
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
            <div class="flex items-center gap-3 rounded-xl bg-card px-3 py-2" data-envoye>
              <span class="neige" aria-hidden="true">{#each [22, 34, 14, 30, 10, 26] as h, i (i)}<i style="height: {h}px; animation-delay: -{i * 0.23}s"></i>{/each}</span>
              <p class="min-w-0 flex-1 text-petit"><b class="block text-courant">Vote envoyé, et brouillé</b>Personne ne le voit avant le dévoilement.</p>
              <BoutonNu class="nu-invite-rouvrir" aria-label="Rouvrir pour modifier" onclick={modifier}>Rouvrir</BoutonNu></div>
          {:else if saisie && ouverte && onglet === 'chansons'}
            <!-- 1.8 : en saisie, le bouton attend la fin des enregistrements (SaisieGrille.passer) -->
            <Button class="w-full" size="lg" disabled={!nbNotees} onclick={() => grille?.passer()}>Passer au classement</Button>
          {:else if nbNotees && onglet === 'chansons'}
            <!-- d'abord les notes, puis le classement : le gros bouton mène à l'étape suivante -->
            {#if nbNotees < chansons.length}<p class="mb-1 text-center text-petit text-muted-foreground">{chansons.length - nbNotees} chanson{chansons.length - nbNotees > 1 ? 's' : ''} pas encore notée{chansons.length - nbNotees > 1 ? 's' : ''}</p>{/if}
            <Button class="w-full" size="lg" variant={nbNotees < chansons.length ? 'outline' : 'default'} onclick={() => { fiche = null; onglet = 'classement'; scrollTo(0, 0) }}>Passer au classement</Button>
          {:else if nbNotees && onglet === 'classement'}
            <Button class="w-full" size="lg" variant={manquantes.length ? 'outline' : 'default'} onclick={() => (confirmer = true)}>Envoyer mon classement</Button>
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
  {#if envies.includes(id) && ecran !== 'historique'}<Download class="size-4 shrink-0 text-muted-foreground" aria-label="À télécharger" />{/if}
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
  {#key fiche.id}
    {#if ecran !== 'fusion'}
    <NoteOnglets chanson={parId[fiche.id] ?? fiche} {chansons} {notes} {cran} historique={ecran === 'historique'} {precedent} {aLire} {lecture} voulue={envies.includes(fiche.id)} {erreur}
                 onecrire={ecrireNote} onretirer={retirer} onvouloir={(v) => vouloir(fiche.id, v)} onpartir={partir} />
    {:else}
    <EcranNote chanson={parId[fiche.id] ?? fiche} {chansons} {notes} {cran} {precedent} {aLire} {lecture} voulue={envies.includes(fiche.id)} brouillon={brouillons[fiche.id]} {erreur} {permis}
               onecrire={ecrireNote} onvouloir={(v) => vouloir(fiche.id, v)} onpartir={partir} />
    {/if}
  {/key}
{/if}

{#if rouvrir}
  <div class="fixed inset-0 z-50 grid place-items-end bg-black/60 p-4 sm:place-items-center" role="alertdialog" aria-label="Ton classement est envoyé">
    <div class="w-full max-w-md rounded-2xl border bg-card p-5">
      <h2 class="text-intertitre font-semibold">Ton classement est envoyé</h2>
      <p class="mt-2 text-secondaire text-muted-foreground">Rouvre-le pour changer une note, un mot, un petit plus ou l'ordre. Tu le renverras ensuite.</p>
      <div class="mt-4 grid gap-2"><Button size="lg" onclick={modifier}>Rouvrir mon classement</Button><Button size="lg" variant="outline" onclick={() => (rouvrir = false)}>Le laisser comme ça</Button></div>
    </div>
  </div>
{/if}

{#if confirmer}
  <div class="fixed inset-0 z-20 grid place-items-end bg-black/60 p-4 sm:place-items-center" role="alertdialog" aria-label="Envoyer mon classement">
    <div class="w-full max-w-md rounded-2xl border bg-card p-5">
      {#if manquantes.length}
        {@const une = manquantes.length === 1}
        <h2 class="text-intertitre font-semibold" data-manquantes={manquantes.length}>Il te manque {une ? 'une note' : `${manquantes.length} notes`}</h2>
        <ul class="mt-3 flex max-h-[30dvh] flex-wrap gap-x-4 gap-y-1 overflow-y-auto font-medium">{#each manquantes as c (c.id)}<li><Drapeau pays={c.pays} code={c.code_pays} />{c.pays}</li>{/each}</ul>
        <p class="mt-3 text-secondaire">Si tu envoies quand même, {une ? 'elle sera indiquée « Non notée », en dernière position' : 'elles seront indiquées « Non notée », en dernières positions'} de ton classement, sans aucun point de toi.</p>
        <div class="mt-4 grid gap-2"><Button size="lg" onclick={() => { confirmer = false; ouvrir(manquantes[0]) }} data-noter-manquante>Noter {manquantes[0].pays}</Button>
          <Button size="lg" variant="outline" onclick={envoyer} data-envoyer-quand-meme>Envoyer sans {une ? 'cette note' : 'ces notes'}</Button></div>
      {:else}
        <h2 class="text-intertitre font-semibold">À toi l'antenne</h2>
        {#if douze}<p class="mt-2">« Bonsoir l'Europe, ici le canapé. Nos douze points vont à… <span class="whitespace-nowrap"><Drapeau pays={douze.pays} code={douze.code_pays} />{douze.pays}&nbsp;!</span> »</p>{/if}
        <p class="mt-2 text-secondaire text-muted-foreground">Ton vote reste secret, et tu peux le rouvrir jusqu'au dévoilement.</p>
        <div class="mt-4 grid gap-2"><Button size="lg" onclick={envoyer}>Envoyer mon classement</Button><Button size="lg" variant="outline" onclick={() => (confirmer = false)}>Pas encore</Button></div>
      {/if}
    </div>
  </div>
{/if}

<style>
  :global(.nu-invite-prenom) { width: 100%; min-height: 4rem; border-radius: 1rem; border: 1px solid var(--border); background: var(--card); font-size: 1.15rem; font-weight: 500; }
  :global(.nu-invite-prenom):disabled { opacity: 0.4; cursor: default; }
  :global(.nu-invite-chanson) { display: flex; width: 100%; min-height: 3.75rem; align-items: center; gap: 0.75rem; border-radius: 0.9rem; border: 1px solid var(--border); background: var(--card); padding: 0.4rem 0.9rem; }
  :global(.nu-invite-rang) { display: flex; width: 100%; min-height: 2.75rem; align-items: center; gap: 0.75rem; border-radius: 0.5rem; padding-inline: 0.75rem; text-align: left; }
  :global(.nu-invite-rang):focus-visible { outline: 2px solid var(--primary); outline-offset: 2px; }
  :global(.nu-invite-chanson.en-cours) { border-color: var(--primary); box-shadow: inset 3px 0 0 var(--primary); }
  :global(.nu-invite-onglet) { min-height: 2.75rem; border-radius: 0.7rem; font-size: 0.85rem; color: var(--muted-foreground); }
  :global(.nu-invite-onglet[aria-current="page"]), :global(.nu-invite-onglet[aria-pressed="true"]) { background: var(--secondary); color: var(--foreground); }
  :global(.nu-invite-filtre) { display: flex; height: 2.75rem; align-items: center; gap: 0.45rem; border-radius: 0.75rem; background: var(--card); padding: 0 0.8rem; font-size: 0.875rem; font-weight: 600; }
  :global(.nu-invite-filtre[aria-pressed="true"]) { box-shadow: inset 0 0 0 1.5px var(--ambre); color: var(--ambre); }
  :global(.nu-invite-rouvrir) { height: 2.75rem; flex: none; border-radius: 0.75rem; border: 1px solid #6b6259; padding: 0 0.9rem; font-weight: 600; }
  :global(.nu-invite-filtre):focus-visible, :global(.nu-invite-rouvrir):focus-visible { outline: 2px solid var(--primary); outline-offset: 2px; }
  /* 1.83 : le vote parti, brouillé jusqu'au dévoilement */
  .neige { display: flex; height: 36px; flex: none; align-items: center; gap: 3px; } .neige i { width: 3px; border-radius: 2px; background: var(--primary); animation: brouiller 0.9s infinite alternate steps(4); }
  @keyframes brouiller { to { transform: scaleY(0.25); } }
  @media (prefers-reduced-motion: reduce) { .neige i { animation: none; } }
  :global(.nu-invite-suivante) { min-height: 2.75rem; border-radius: 0.6rem; background: #8f6ad8; color: #fff; font-size: 1rem; font-weight: 500; }
  :global(.nu-invite-suivante):active { transform: translateY(1px); }
  :global(.nu-invite-suivante):focus-visible { outline: 3px solid color-mix(in oklab, #8f6ad8 50%, transparent); outline-offset: 2px; }
</style>
