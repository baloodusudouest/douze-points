<script>
  // 1.34 : « Inviter » (demande du propriétaire du 21/12/2026). À gauche, UN message pour tous (un groupe de conversation) qui dit
  // qui est au jury et qui est dans le public, la date et le lien des invités ; rédigé par l'IA du PC si elle répond,
  // sinon dix messages tout prêts par ton (le serveur décide : POST /api/soirees/<id>/invitation). À droite, le billet
  // nominatif d'un invité attendu, une image à envoyer à part (lib/billet.js). Côte à côte sur PC, une colonne sur
  // iPhone. Rien n'est écrit dans la base ; le seul jeton du texte est le lien des invités.
  import { onDestroy, onMount, untrack } from 'svelte'
  import ChevronLeft from '@lucide/svelte/icons/chevron-left'
  import { api } from '$lib/api.js'
  import { Button } from '$lib/components/ui/button/index.js'
  import Attente from '$lib/components/Attente.svelte'
  import { dessinerBillet, chargerImage, enPng, quandBillet, LARGEUR_BILLET, HAUTEUR_BILLET } from '$lib/billet.js'

  let { soiree, onferme } = $props()

  const TONS = ['Chaleureux', 'Drôle', 'Court', 'Chic']
  const DELAI_GARDE = 40000            // ms : le serveur s'arrête à ~30 s ; au-delà, l'écran rend la main
  let ton = $state('Chaleureux')
  let version = $state(0)
  let texte = $state('')
  let source = $state('')              // 'ia' | 'modele'
  let raison = $state('')              // pourquoi pas l'IA (affiché si elle est réglée mais muette)
  let iaReglee = $state(false)
  let enCours = $state(true)
  let modifie = $state(false)          // le texte a été retouché à la main
  let enAttente = $state(null)         // le geste qui remplacerait le texte retouché, en attente de « Remplacer »
  let message = $state('')
  let erreur = $state('')
  let champ = $state()
  const cache = {}                     // par ton : le dernier texte fabriqué, gardé tant que l'écran est ouvert
  let demande = 0
  // un invité écarté de la soirée, ou retiré de la liste, n'a ni billet ni place dans le message
  let invites = $derived(soiree.participants.filter((p) => p.etat !== 'ecarte' && p.actif !== false))
  let choisi = $state(soiree.participants.find((p) => p.etat !== 'ecarte' && p.actif !== false)?.id ?? null)
  let invite = $derived(invites.find((p) => p.id === choisi) ?? null)
  // l'image ne se redessine que si l'invité choisi, son prénom ou son rôle changent (la soirée est relue toutes les 3 s)
  // 1.35 : une soirée dont le jour est passé (date du navigateur, AAAA-MM-JJ)
  let passee = $derived(!!soiree.date && soiree.date < new Date().toLocaleDateString('sv-SE'))
  let cle = $derived(invite ? `${invite.id}|${invite.prenom}|${invite.jury}` : '')
  let toile = $state()
  let peutPartager = $state(false)
  let pret = $state(false)
  let fichierPret = $state(null)       // { cle, fichier } : le PNG du billet affiché, fabriqué dès qu'il est dessiné
  let images = { logo: null, qr: null }
  let sequence = 0

  function afficher(r) {
    texte = r.texte; source = r.source; iaReglee = r.ia_reglee; version = r.version
    raison = r.source === 'modele' && r.ia_reglee ? r.raison : ''
    modifie = false
  }
  async function composer(nouveauTon = ton, nouvelleVersion = 0) {
    const mien = ++demande
    enCours = true; erreur = ''; message = ''
    let minuterie
    try {
      const garde = new Promise((_, ko) => { minuterie = setTimeout(() => ko(new Error("L'IA du PC tarde trop : réessaie, ou garde le texte actuel.")), DELAI_GARDE) })
      const r = await Promise.race([api.post(`/api/soirees/${soiree.id}/invitation`, { ton: nouveauTon, version: nouvelleVersion }), garde])
      if (mien !== demande) return
      ton = nouveauTon
      const fait = { texte: r.texte, source: r.source, ia_reglee: r.ia_reglee, raison: r.raison, version: nouvelleVersion }
      cache[nouveauTon] = fait
      afficher(fait)
    } catch (e) { if (mien === demande) erreur = e.message || "Le message n'a pas pu être fabriqué." }
    clearTimeout(minuterie)
    if (mien === demande) enCours = false
  }
  // Retoucher le texte puis changer de ton ou d'avis : on demande avant d'écraser (dans la page, pas de confirm())
  function demander(geste) {
    if (modifie) enAttente = geste
    else geste()
  }
  const choisirTon = (t) => demander(() => {
    if (t === ton && !erreur) return
    if (cache[t]) { demande++; ton = t; enCours = false; erreur = ''; message = ''; afficher(cache[t]) }     // déjà fabriqué : pas de nouvelle demande à l'IA
    else composer(t, 0)
  })
  const autreVersion = () => demander(() => composer(ton, version + 1))
  const remplacer = () => { const g = enAttente; enAttente = null; modifie = false; g() }

  async function copierTexte(valeur, ok) {
    try { await navigator.clipboard.writeText(valeur); message = ok }
    catch {      // en http, le presse-papiers n'est pas ouvert aux pages : on sélectionne, il reste à copier
      const c = champ
      if (valeur === texte && c) { c.focus(); c.select(); message = document.execCommand?.('copy') ? ok : 'Texte sélectionné : copie-le.' }
      else message = 'Copie le lien affiché sous le message.'
    }
  }
  const copierMessage = () => copierTexte(texte, 'Message copié.')
  const copierLien = () => copierTexte(soiree.lien, 'Lien copié.')

  // le billet
  const urlImage = (sorte) => (soiree.images[sorte] ? `/api/soirees/${soiree.id}/image/${sorte}?v=${soiree.images[sorte]}` : null)
  async function dessiner(pourCle) {
    const mien = ++sequence
    const i = invite
    if (!toile || !i) return
    try {
      await dessinerBillet(toile, {
        titreLignes: soiree.titre_lignes?.length ? soiree.titre_lignes : [soiree.nom], date: quandBillet(soiree.date, soiree.heure),
        prenom: i.prenom, jury: i.jury, logo: images.logo, plaque: soiree.images.logo_plaque || '', qr: images.qr,
      })
      if (mien !== sequence) return
      toile.dataset.billet = i.prenom
      const nom = `invitation-${i.prenom.replace(/[^\p{L}\p{N}]+/gu, '-').toLowerCase()}.png`
      const fichier = new File([await enPng(toile)], nom, { type: 'image/png' })
      if (mien === sequence) { fichierPret = { cle: pourCle, fichier }; erreur = '' }
    } catch (e) { if (mien === sequence) erreur = e.message || "L'image n'a pas pu être fabriquée." }
  }
  $effect(() => { const k = cle; if (pret && toile && k) { fichierPret = null; untrack(() => dessiner(k)) } })
  let billetPret = $derived(fichierPret?.cle === cle && !!cle)

  function telecharger() {
    if (!billetPret) return
    const f = fichierPret.fichier
    const url = URL.createObjectURL(f)
    const a = Object.assign(document.createElement('a'), { href: url, download: f.name })
    document.body.append(a); a.click(); a.remove()
    setTimeout(() => URL.revokeObjectURL(url), 10000)
    message = `Image de ${invite.prenom} enregistrée.`
  }
  // Safari exige que navigator.share soit appelé dans le geste, sans attente avant : le fichier est déjà prêt, et le texte
  // est copié (sans attendre) au cas où l'application choisie ne garde que l'image.
  function partager() {
    if (!billetPret) return
    const f = fichierPret.fichier
    if (!navigator.canShare?.({ files: [f] })) { message = "Le partage n'est pas possible ici : utilise « Télécharger l'image »."; return }
    try { navigator.clipboard?.writeText(texte)?.catch(() => {}) } catch { /* presse-papiers fermé */ }
    navigator.share({ files: [f], text: texte }).catch((e) => { if (e.name !== 'AbortError') erreur = "L'image n'a pas pu être partagée." })
  }

  // 1.85 (demande du propriétaire du 02/01/2027) : les écrans des invités en une vidéo, à envoyer avec l'invitation. Comme le billet, le fichier est
  // lu d'avance : Safari n'ouvre le partage que dans le geste.
  let video = $state.raw(null), videoUrl = $state(''), videoDit = $state('')
  async function lireVideo() {
    videoDit = ''
    try {
      const r = await fetch(`/api/soirees/${soiree.id}/invitation/video`, { credentials: 'same-origin' })
      if (!r.ok) throw new Error((await r.json().catch(() => null))?.detail || `Le serveur a répondu ${r.status}.`)
      video = new File([await r.blob()], '12 points - sur ton telephone.mp4', { type: 'video/mp4' })
      videoUrl = URL.createObjectURL(video)
    } catch (e) { videoDit = e.message || "La vidéo n'a pas pu être lue." }
  }
  onDestroy(() => { if (videoUrl) URL.revokeObjectURL(videoUrl) })
  function partagerVideo() {
    if (!navigator.canShare?.({ files: [video] })) { videoDit = "Le partage n'est pas possible ici : utilise « Télécharger la vidéo »."; return }
    try { navigator.clipboard?.writeText(texte)?.catch(() => {}) } catch { /* presse-papiers fermé */ }
    navigator.share({ files: [video], text: texte }).catch((e) => { if (e.name !== 'AbortError') videoDit = "La vidéo n'a pas pu être partagée." })
  }

  onMount(async () => {
    lireVideo()
    peutPartager = typeof navigator.share === 'function' && !!navigator.canShare?.({ files: [new File([''], 'a.png', { type: 'image/png' })] })
    composer()
    const [logo, qr] = await Promise.all([urlImage('logo') ? chargerImage(urlImage('logo')) : null,
      soiree.lien ? chargerImage(`/api/soirees/${soiree.id}/qr.svg`) : null])
    images = { logo, qr }
    pret = true
  })
</script>

<header class="mb-5">
  <Button variant="outline" class="mb-3" onclick={onferme}><ChevronLeft aria-hidden="true" /> La soirée</Button>
  <h1 class="titre">Inviter</h1>
  <p class="mt-1 text-secondaire text-muted-foreground">{soiree.nom} · {invites.length} invité{invites.length > 1 ? 's' : ''} attendu{invites.length > 1 ? 's' : ''}</p>
</header>

{#if passee}<p class="mb-4 rounded-xl border border-destructive/60 px-4 py-2 text-secondaire" role="status" data-date-passee>La date de la soirée est passée : corrige-la avant d'envoyer l'invitation.</p>{/if}
{#if erreur}<p class="mb-4 rounded-xl border border-destructive/60 px-4 py-2 text-secondaire" role="alert">{erreur}</p>{/if}

<div class="grid items-start gap-5 lg:grid-cols-2" data-inviter>
  <section class="min-w-0 rounded-2xl border bg-card p-5" aria-labelledby="titre-message">
    <h2 class="text-intertitre font-semibold" id="titre-message">Le message</h2>
    <p class="mt-1 text-secondaire text-muted-foreground">Un seul pour tous, pour le groupe de la soirée : il dit qui est au jury et qui est dans le public, et donne le lien pour noter.</p>

    <p class="mt-4 text-secondaire font-medium" id="intitule-ton">Ton</p>
    <ul class="mt-1 flex flex-wrap gap-2" aria-labelledby="intitule-ton">
      {#each TONS as t}
        <li><Button variant="outline" class="rounded-full" aria-pressed={ton === t} onclick={() => choisirTon(t)} data-ton={t}>{t}</Button></li>
      {/each}
    </ul>

    <label class="mt-4 block text-secondaire font-medium" for="texte-invitation">Texte, modifiable</label>
    {#if enCours && !texte}
      <div class="mt-1"><Attente forme="liste" nombre={3} libelle="Rédaction du message…" /></div>
    {:else}
      <textarea id="texte-invitation" class="saisie mt-1 w-full" rows="12" bind:value={texte} bind:this={champ} oninput={() => (modifie = true)} data-message-invitation></textarea>
    {/if}
    <p class="mt-1 text-petit text-muted-foreground" role="status" data-source={source}>
      {#if enCours}Rédaction en cours…
      {:else if source === 'ia'}Rédigé par l'IA du PC.
      {:else if raison}{raison} Message tout prêt à la place.
      {:else}Message tout prêt{iaReglee ? '' : " (l'IA du PC n'est pas réglée)"}.{/if}
    </p>
    {#if !soiree.lien}<p class="mt-1 text-petit text-muted-foreground">L'adresse de l'appli n'est pas connue de l'Anneau : [LIEN] reste à remplacer dans le texte.</p>{/if}

    {#if enAttente}
      <div class="mt-3 rounded-xl border border-primary/50 p-3 text-secondaire" role="alertdialog" aria-label="Remplacer le texte retouché" data-confirmer-remplacer>
        <p class="font-medium">Tu as retouché le texte.</p>
        <p class="mt-1 text-muted-foreground">Un nouveau message le remplacerait.</p>
        <div class="mt-2 flex flex-wrap gap-2"><Button onclick={remplacer}>Remplacer</Button><Button variant="outline" onclick={() => (enAttente = null)}>Garder mon texte</Button></div>
      </div>
    {/if}

    <div class="mt-4 flex flex-wrap gap-2">
      <Button onclick={copierMessage} disabled={enCours || !texte} data-copier-message>Copier le message</Button>
      <Button variant="outline" onclick={autreVersion} data-autre-version>Autre version</Button>
      <Button variant="outline" onclick={copierLien} disabled={!soiree.lien} data-copier-lien>Copier le lien</Button>
    </div>
    {#if soiree.lien}
      <label class="mt-4 block text-secondaire font-medium" for="lien-invites">Lien des invités</label>
      <input id="lien-invites" class="saisie mt-1 w-full" readonly value={soiree.lien} onfocus={(e) => e.currentTarget.select()} onclick={(e) => e.currentTarget.select()} data-lien-invites />
    {/if}
    {#if message}<p class="mt-3 text-secondaire" role="status" data-message-copie>{message}</p>{/if}
  </section>

  <section class="min-w-0 rounded-2xl border bg-card p-5" aria-labelledby="titre-image">
    <h2 class="text-intertitre font-semibold" id="titre-image">L'image</h2>
    <p class="mt-1 text-secondaire text-muted-foreground">Un billet au prénom de chaque invité, avec le code QR du lien. Choisis l'invité, puis envoie-lui son image.</p>

    <p class="mt-4 text-secondaire font-medium" id="intitule-invite">Invité</p>
    {#if invites.length}
      <ul class="mt-1 flex flex-wrap gap-2" aria-labelledby="intitule-invite">
        {#each invites as p (p.id)}
          <li><Button variant="outline" class="rounded-full" aria-pressed={choisi === p.id} onclick={() => (choisi = p.id)} data-invite-billet={p.prenom}>{p.prenom}</Button></li>
        {/each}
      </ul>
    {:else}
      <p class="mt-1 text-secondaire text-muted-foreground">Aucun invité attendu : choisis-les d'abord dans la soirée.</p>
    {/if}

    <div class="mt-4 flex justify-center">
      <canvas bind:this={toile} width={LARGEUR_BILLET} height={HAUTEUR_BILLET} class="h-auto w-full max-w-sm rounded-2xl border"
              role="img" aria-label={invite ? `Billet d'invitation de ${invite.prenom}, ${invite.jury ? 'jury' : 'public'}` : 'Billet'} data-billet-toile></canvas>
    </div>

    <div class="mt-4 flex flex-wrap gap-2">
      <Button onclick={telecharger} disabled={!billetPret} data-telecharger-image>Télécharger l'image</Button>
      {#if peutPartager}<Button variant="outline" onclick={partager} disabled={!billetPret} data-partager-image>Partager</Button>{/if}
    </div>
  </section>

  <section class="min-w-0 rounded-2xl border bg-card p-5 lg:col-span-2" aria-labelledby="titre-video" data-video-invitation={video ? 'prete' : ''}>
    <div class="flex flex-wrap items-start gap-6">
      <div class="w-44 shrink-0">
        {#if videoUrl}<!-- svelte-ignore a11y_media_has_caption : tout est écrit à l'image -->
          <video class="aspect-9/16 w-full rounded-2xl border bg-black" src={`${videoUrl}#t=0.5`} controls playsinline preload="metadata"></video>
        {:else if videoDit}<div class="aspect-9/16 w-full rounded-2xl border"></div>
        {:else}<Attente forme="liste" nombre={4} libelle="Préparation de la vidéo…" />{/if}
      </div>
      <div class="min-w-0 flex-1 basis-60">
        <h2 class="text-intertitre font-semibold" id="titre-video">La vidéo</h2>
        <p class="mt-1 text-secondaire text-muted-foreground">Ce que chacun fera sur son téléphone, en une minute et demie, avec ta musique d'attente. Invités et votes inventés. Envoie-la en même temps que l'invitation.</p>
        <div class="mt-4 flex flex-wrap gap-2">
          <Button href={videoUrl || undefined} download="12 points - sur ton telephone.mp4" disabled={!video} data-telecharger-video>Télécharger la vidéo</Button>
          {#if peutPartager}<Button variant="outline" onclick={partagerVideo} disabled={!video} data-partager-video>Partager la vidéo et le message</Button>{/if}
        </div>
        {#if videoDit}<p class="mt-3 text-secondaire" role="status">{videoDit}</p>{/if}
      </div>
    </div>
  </section>
</div>
