<script>
  // 1.82 (demande et maquette validées par le propriétaire le 01/01/2027) : Habillage › Le déroulé. Tout ce qui se voit et s'entend pendant une
  // soirée, dans l'ordre, pour chaque émission et dans un décor ; en orange, ce qui manque. Né de « Habillage des émissions » (1.75, Réglages).
  // Le serveur dit d'où vient chaque élément et ce qui manque (GET /api/emissions) ; rien n'est recalculé ici.
  import { onDestroy, onMount, tick } from 'svelte'
  import ArrowDown from '@lucide/svelte/icons/arrow-down'
  import ChevronDown from '@lucide/svelte/icons/chevron-down'
  import Music from '@lucide/svelte/icons/music'
  import Play from '@lucide/svelte/icons/play'
  import Tv from '@lucide/svelte/icons/tv'
  import Video from '@lucide/svelte/icons/video'
  import { api } from '../api.js'
  import * as sons from '../sons.js'
  import { Button } from '../components/ui/button/index.js'
  import BoutonMaintenu from '../components/BoutonMaintenu.svelte'
  import MontrerAppli, { amorcer } from '../MontrerAppli.svelte'
  import GrilleHabillages from '../GrilleHabillages.svelte'
  import { arriveeDe } from '../arrivees/temps.js'
  import { CARTES } from '../arrivees/cartes.js'
  import { srcDouze } from '../douze.svelte.js'
  import BoutonFichier from './BoutonFichier.svelte'
  import FilmsEmploi from './FilmsEmploi.svelte'
  import ChoixDouze from '../ChoixDouze.svelte'
  import DouzeVille from './DouzeVille.svelte'
  import Vignette from './Vignette.svelte'
  import { PAVES, carte, ditManques, image, imageTelephone } from './moments.js'
  import { FILMS, SONS, annoncer, decrit, deposer, duree, ranger } from './deposer.js'

  const VUS = ['film', 'coeurs', 'assemblage']          // ce qui manque à l'image (les autres : au son)
  const ETATS = { propre: "Propre à l'émission", repli: 'Vient du repli', appli: "Son de l'appli", vide: 'Rien de déposé' }
  const CALAGES = { fait: ['Calage fait', 'Revoir le calage'], a_refaire: ['Calage à refaire : la musique a changé', 'Refaire le calage'],
    herite: ['Calage hérité du repli, pas encore réglé pour cette musique', 'Caler'], repli: ['Calage du repli, avec sa musique', 'Voir le calage du repli'],
    appli: ["Repères de l'appli, pas encore calé", 'Caler'] }
  const COURT = { fait: 'Calage fait', a_refaire: 'Calage à refaire', herite: 'Pas encore calé', repli: 'Calage du repli', appli: "Repères de l'appli" }
  const garde = (cle, defaut) => { try { return JSON.parse(localStorage.getItem(cle)) ?? defaut } catch { return defaut } }
  const garder = (cle, v) => { try { localStorage.setItem(cle, JSON.stringify(v)) } catch { /* stockage fermé : le temps de la visite */ } }

  let villes = $state.raw([]), telephones = $state.raw(null), villeOuverte = $state('')
  let base = $state([]), autres = $state.raw({}), essai = $state(null), erreur = $state(''), racine = $state(null), reglages = $state.raw({})
  let sur = $state(demande() ?? garde('douze-points:deroule-emission', 'demi1'))
  let dit = $state({}), envoi = $state(null), vue = $state(''), ecouteDe = $state(''), montre = $state(null), essaiDit = $state(''), ouvert = $state('')
  // les pavés à plusieurs moments sont dépliés au départ ; ce qu'on replie reste replié sur cet appareil
  const PLIABLES = PAVES.filter((p) => p.scenes.length > 1).map((p) => p.cle), CLE_PLIS = 'douze-points:deroule-plies'
  let plies = $state(garde(CLE_PLIS, []))
  const toutPlie = $derived(PLIABLES.every((c) => plies.includes(c)))
  const plier = (v) => { plies = v; garder(CLE_PLIS, v) }

  // ---- le décor dans lequel on regarde : celui de la prochaine soirée de l'émission, sinon Cœurs ; un autre, pour voir (aucune soirée ne change).
  // Sans soirée, l'appareil retient ce choix ; avec une soirée, il ne dure que la visite : on revient toujours au vrai décor.
  const CLE_VUS = 'douze-points:deroule-decors'
  let habillages = $state.raw([]), lieux = $state.raw([]), vus = $state(garde(CLE_VUS, {})), choisir = $state(false)
  const soireeDe = (cle) => base.find((x) => x.cle === cle)?.decor.soiree ?? null
  const vuDans = (o) => (vus[o.cle] !== undefined && autres[vus[o.cle]] ? autres[vus[o.cle]].find((x) => x.cle === o.cle) ?? o : o)
  const toutes = $derived(base.map(vuDans)), e = $derived(toutes.find((x) => x.cle === sur)), soiree = $derived(soireeDe(sur))
  const decor = $derived(habillages.find((h) => h.id === e?.decor.id) ?? { id: e?.decor.id ?? '', nom: e?.decor.nom ?? 'Cœurs' })
  const repli = $derived(sur === 'repli'), change = $derived(!!soiree && vus[sur] !== undefined)
  const element = (cle) => e?.elements.find((x) => x.cle === cle)
  const arrivee = $derived.by(() => { const a = arriveeDe(reglages, decor.id, !!decor.donnees?.decor?.scene); return a === 'decor' ? 'Arrivée du décor' : CARTES.find((c) => c.cle === a)?.nom ?? 'Carte' })
  const charges = api.get('/api/habillages?donnees=1').then((r) => { habillages = r.habillages; lieux = r.lieux }).catch((x) => (erreur = x.message))
  async function prendre(h) {
    choisir = false; taire(); vue = ''
    if (h) vus = { ...vus, [sur]: h.id }; else { const { [sur]: _, ...reste } = vus; vus = reste }
    garder(CLE_VUS, Object.fromEntries(Object.entries(vus).filter(([cle]) => !soireeDe(cle))))
    await lire(); await tick()
    racine?.querySelector('[data-changer-decor]')?.focus()
  }

  async function lire() {
    try {
      const r = await api.get('/api/emissions')
      const voulus = [...new Set(Object.values(vus))], lus = await Promise.all(voulus.map((id) => api.get(`/api/emissions?habillage=${encodeURIComponent(id)}`).then((x) => [id, x.emissions]).catch(() => null)))
      autres = Object.fromEntries(lus.filter(Boolean)); base = r.emissions; villes = r.villes; telephones = r.telephones; essai = r.essai; erreur = ''
    } catch (x) { erreur = x.message }
  }

  let logoPart = $state(false), logoDit = $state('')
  async function deposerLogo(cle, f) {
    logoPart = true; logoDit = ''
    try {
      const r = await fetch(`/api/logos-editions/${cle}`, { method: 'PUT', body: f, credentials: 'same-origin' })
      if (!r.ok) throw new Error((await r.json().catch(() => null))?.detail || `Le serveur a répondu ${r.status}.`)
      await lire()
    } catch (x) { logoDit = x.message } finally { logoPart = false }
  }

  // ---- l'émission : « #/habillage?emission=demi1 » l'ouvre (la soirée, les pages de calage)
  function demande() { return location.hash.match(/^#\/habillage\?(?:.*&)?emission=(demi1|demi2|finale|repli)/)?.[1] ?? null }
  function suivre() { const d = demande(); if (d) aller(d) }
  function aller(cle) { if (cle !== sur) { taire(); vue = ''; dit = {}; essaiDit = ''; ouvert = ''; choisir = false } sur = cle; garder('douze-points:deroule-emission', cle) }

  async function renommer(ev) {
    const c = ev.currentTarget
    try { await api.put('/api/reglages', { noms_habillages: { [sur]: c.value } }); await lire(); c.value = e.nom } catch (x) { erreur = x.message }
  }

  // ---- déposer, retirer, choisir un fichier gardé
  const dire = (cle, texte, souci = false) => (dit = { ...dit, [cle]: { texte, souci } })
  async function changeFichier(...noms) { for (const n of noms) sons.oublier(n); await Promise.all([lire(), sons.chargerFichiers()]) }
  /** `places` : { video?, son? } ; `cible` : l'endroit qui montre la part envoyée. */
  async function envoyer(l, places, fichier, cible) {
    if (envoi) return
    taire(); vue = ''
    envoi = { cible, part: 0 }
    try {
      const { sorte, nom } = await deposer(places, fichier, (part) => { envoi = { cible, part } })
      await changeFichier(nom)
      const sous = sorte === 'son' && l.places.video && element(l.cle)?.fichier?.sorte === 'video'
      dire(l.cle, `« ${fichier.name} » est déposé.${sous ? ' La vidéo passe devant : ce son sert si tu la retires.' : ''}`)
      if (l.cle === 'avant' && sorte === 'video' && decor.id && !nom.includes('--')) { ouvert = 'avant'; dire('avant', `« ${fichier.name} » est déposé. Dis dans quel décor elle est filmée.`) }
    } catch (x) { dire(l.cle, x.message, true) } finally { envoi = null }
  }
  /** 1.84 : la vidéo de l'écran du téléphone qui manque à un film : son étiquette la range. */
  async function envoyerEcran(l, fichier, cible) {
    if (envoi) return
    envoi = { cible, part: 0 }
    try { const r = await annoncer(fichier); await ranger(fichier, (part) => { envoi = { cible, part } }); await lire(); dire(l.cle, `${r.dit} : déposé.`) } catch (x) { dire(l.cle, x.message, true) } finally { envoi = null }
  }
  async function retirer(l, f = l.fichier) {
    taire(); vue = ''
    try {
      await api.del(`/api/${f.sorte === 'video' ? 'videos' : 'sons'}/${f.nom}`)
      await changeFichier(f.nom)
      dire(l.cle, f.sorte === 'video' ? `« ${f.titre} » est retiré.` : `« ${f.titre} » ne joue plus. Il reste dans les fichiers gardés.`)
    } catch (x) { dire(l.cle, x.message, true) }
  }
  async function surGarde(l, g, supprimer) {
    const adresse = `/api/sons/${l.places.son}/gardes/${g.id}`
    taire()
    try {
      if (supprimer) await api.del(adresse); else await api.post(`${adresse}/choisir`, {})
      await changeFichier(l.places.son)
      dire(l.cle, supprimer ? `« ${g.titre} » est supprimé.` : `« ${g.titre} » est maintenant déposé ici.`)
    } catch (x) { dire(l.cle, x.message, true) }
  }
  async function direDecor(l, ev) {
    const c = ev.currentTarget
    try { await api.put(`/api/videos/${l.fichier.nom}/decor`, { decor: c.value }); await lire(); dire(l.cle, 'Enregistré.') } catch (x) { dire(l.cle, x.message, true) }
  }

  // ---- écouter, voir : un seul à la fois
  let lecteur = null
  function taire() { lecteur?.pause(); lecteur = null; ecouteDe = '' }
  function ecouter(l, adresse, cle) {
    const meme = ecouteDe === cle
    taire()
    if (meme) return
    if (!adresse) { sons.ecouterSon(l.places.son.replace(/_(demi1|demi2|finale)$/, '')); return }          // le son de l'appli
    const a = (lecteur = new Audio(adresse))
    a.volume = (reglages.volume_sons ?? 70) / 100
    a.onended = taire
    ecouteDe = cle
    a.play().catch(() => { if (lecteur === a) { taire(); dire(l.cle, 'Ce fichier ne se lit pas dans ce navigateur.', true) } })
  }

  // ---- « Essayer »
  async function essayer() {
    essaiDit = ''
    try { await api.post(`/api/emissions/${sur}/essai`, {}); essaiDit = "L'essai passe à la télé : un court extrait de chaque moment." } catch (x) { essaiDit = x.message }
    lire()
  }
  async function arreterEssai() { try { await api.post('/api/tele/essai-fini', {}); essaiDit = '' } catch (x) { essaiDit = x.message } lire() }
  /** Le lecteur s'ouvre à ce moment-là. `amorcer` d'abord : le son veut le geste. */
  async function ici(depart = '') { taire(); amorcer(); await charges; montre = { emission: repli ? 'unique' : sur, depart } }
  // un moment sans fichier n'est pas dans le lecteur : rien à toucher
  const jouable = (p) => !['generique', 'hymne'].includes(p.cle) || !!element(p.cle)?.fichier

  /** L'image d'un moment : l'écran dans ce décor ; pour les trois vidéos, une image du fichier qui passerait. */
  function vignette(p, scene) {
    if (p.telephone) return imageTelephone(scene[1])
    if (!p.video) return image(decor, scene[1])
    const l = element(p.cle), f = l?.film?.fichier ?? (l?.fichier?.sorte === 'video' ? l.fichier : null)
    return f ? `/api/videos/${f.nom}/image?${f.adresse.split('?')[1]}` : ''
  }
  function vu(p, l) {
    if (p.cle === 'mode_emploi') return l.film?.fichier ? ['Filmé dans ce décor', decor.nom] : l.fichier ? ['La vidéo en cœurs', l.fichier.titre] : ["Le mode d'emploi dessiné", decor.nom]
    if (p.cle === 'generique') return l.fichier ? ['Ta vidéo', l.fichier.titre] : ['Rien', "L'hymne commence tout de suite"]
    if (p.cle === 'avant' && l.fichier?.sorte === 'video') return [l.fichier.nom?.includes('--') ? 'Filmé dans ce décor' : l.decor === 'tous' ? 'Va avec tous les décors' : l.decor ? habillages.find((h) => h.id === l.decor)?.nom ?? 'Un autre décor' : 'En cœurs', l.fichier.titre]
    if (p.cle === 'ouverture') return [arrivee, decor.nom]
    return p.telephone ? ["L'écran de chaque invité", 'Le même dans tous les décors'] : ['Le décor de la soirée', decor.nom]
  }
  function entendu(p, l) {
    if (!l) return ['Sans son', '']
    const film = l.film?.fichier ?? (l.fichier?.sorte === 'video' ? l.fichier : null)
    if (film) return ['Dans la vidéo', duree(film.duree)]
    if (!l.fichier) return [l.etat === 'appli' ? l.dit : 'Rien de déposé', '']
    return [l.fichier.titre, [duree(l.fichier.duree), l.calage && COURT[l.calage.etat]].filter(Boolean).join(', ')]
  }

  let minuterie = 0
  onMount(async () => {
    api.get('/api/reglages').then((r) => (reglages = r.reglages ?? r)).catch(() => {})
    await lire()
    // la télé s'allume, une soirée s'ouvre : le bouton d'essai suit
    minuterie = setInterval(async () => { if (!document.hidden && !montre) try { { const r = await api.get('/api/emissions'), bouge = JSON.stringify(r.telephones) !== JSON.stringify(telephones); essai = r.essai; if (bouge) await lire() } } catch { /* au prochain tour */ } }, 5000)
  })
  onDestroy(() => { clearInterval(minuterie); taire() })
</script>

<svelte:window onhashchange={suivre} />

<div bind:this={racine} data-habillage-emissions>
  {#if erreur}<p class="mb-3 text-secondaire text-destructive" role="alert">{erreur}</p>{/if}
  {#if e}
    <section class="tete" aria-label="Ce que tu regardes">
      <div class="onglets" role="group" aria-label="Émission">
        {#each toutes as o (o.cle)}
          <Button variant="outline" class="h-auto min-h-24 w-full min-w-0 flex-col items-start justify-between gap-1 rounded-xl p-3 text-left whitespace-normal {o.cle === sur ? 'border-primary! bg-primary/22!' : 'border-border! bg-card!'} text-foreground!"
                  aria-pressed={o.cle === sur} onclick={() => aller(o.cle)} data-onglet-emission={o.cle} data-manques={o.manques}>
            <span class="max-w-full"><span class="block text-petit font-normal {o.cle === sur ? '' : 'text-muted-foreground'}">{o.emission}</span><span class="block font-semibold break-words">{o.nom}</span></span>
            <span class="text-petit" class:alerte={o.manques > 0}>{ditManques(o)}</span>
          </Button>
        {/each}
      </div>
      <div class="decor" data-decor-essai={decor.id || 'coeurs'}>
        <div class="w-34 shrink-0"><Vignette src={carte(decor, lieux)} habillage={decor} /></div>
        <p class="min-w-0 flex-1 basis-24"><span class="block text-petit text-muted-foreground">Vu dans le décor</span><span class="block font-semibold">{decor.nom}</span>
          <span class="block text-petit text-muted-foreground">{change ? 'Pour voir : la soirée ne change pas' : soiree ? soiree.nom : repli ? '' : 'Aucune soirée prévue'}</span></p>
        <div class="choisir">
          {#if soiree}<Button variant="outline" href={`#/habillage/importer?soiree=${soiree.id}`} data-decor-soiree>Changer</Button>{/if}
          {#if change}<Button variant="ghost" onclick={() => prendre(null)} data-decor-revenir>Revenir au sien</Button>
          {:else}<Button variant={soiree ? 'ghost' : 'outline'} aria-expanded={choisir} disabled={!habillages.length} onclick={() => (choisir = !choisir)} data-changer-decor>{choisir ? 'Fermer' : soiree ? 'Voir un autre' : 'Changer'}</Button>{/if}
        </div>
      </div>
    </section>
    {#if choisir}<div class="mt-3 rounded-2xl border bg-card p-4">
      <p class="text-secondaire text-muted-foreground">Regarder « {e.nom} » dans un autre décor. Aucune soirée ne change.</p>
      <GrilleHabillages tous={habillages} {lieux} choisi={decor.id} onprendre={prendre} /></div>{/if}

    <div class="mt-5 flex flex-wrap items-center gap-3">
      {#if essai?.en_cours}<Button variant="outline" onclick={arreterEssai} data-arreter-essai>Arrêter l'essai à la télé</Button>
      {:else}<Button disabled={!essai?.possible} aria-describedby={essai?.possible ? undefined : 'essai-raison'} onclick={essayer} data-essayer-emission>Essayer à la télé</Button>{/if}
      <Button variant="outline" onclick={() => ici()} data-essayer-ici>Essayer sur cet appareil</Button>
      <p class="min-w-0 flex-1 basis-40 text-secondaire text-muted-foreground" data-prets={e.prets}>{repli ? "Ce qui sert quand une émission n'a pas son fichier." : 'En orange : ce qui manque.'}</p>
      <Button variant="link" class="px-0" onclick={() => plier(toutPlie ? [] : [...PLIABLES])} data-plier-tout>{toutPlie ? 'Tout déplier' : 'Tout replier'}</Button>
      {#if essai && !essai.possible}<p id="essai-raison" class="basis-full text-secondaire text-muted-foreground" data-essai-raison>Essai à la télé impossible. {essai.raison}</p>
      {:else if essaiDit}<p class="basis-full text-secondaire text-muted-foreground" role="status">{essaiDit}</p>{/if}
    </div>

    <ol class="mt-4 grid gap-2" aria-label="Les moments de la soirée : {e.nom}">
      {#if e.decor.logo}{@const o = e.decor.logo}
        <li class="pave" data-element="logo" data-logo-officiel={o.version ? o.cle : ''}>
          <div class="image grid justify-items-center">{#if o.version}{#key o.version}<span class="grid h-18 place-items-center rounded-lg bg-[#f4f1f6] p-2"><img src={`/api/logos-editions/${o.cle}?v=${o.version}`} alt="" class="max-h-14 max-w-26 object-contain" /></span>{/key}{:else}<span class="text-petit text-muted-foreground">Aucun</span>{/if}</div>
          <div class="nom"><h2 class="font-semibold">Logo officiel</h2><p class="text-petit text-muted-foreground">Celui de l'édition {o.cle.slice(-4)}</p></div>
          <p class="min-w-0 flex-[2_1_17rem] text-petit text-muted-foreground">{o.version ? "En place. Une nouvelle soirée de cette édition le met sur ses écrans." : 'Facultatif. Sans lui, les écrans gardent le 12.'}</p>
          <div class="gestes"><BoutonFichier nom={o.version ? 'Remplacer' : 'Déposer'} aide={`Déposer le logo officiel de ${o.cle.slice(-4)}`} accept="image/png,image/jpeg,image/webp" part={null} occupe={logoPart} onfichier={(f) => deposerLogo(o.cle, f)} data-deposer-logo /></div>
          {#if logoDit}<p class="basis-full text-secondaire text-destructive" role="alert">{logoDit}</p>{/if}
        </li>
      {/if}
      {#if soiree?.ville}{@const d = e.decor.douze}
        <li class="pave" class:manque={d.manque} data-element="douze" data-manque={d.manque ? 'douze' : ''}>
          <div class="image grid justify-items-center">{#if d.montre}<img src={srcDouze(d.montre.id, true)} alt="" class="h-18 w-auto" />{:else}<span class="text-grand font-light text-muted-foreground">12</span>{/if}</div>
          <div class="nom"><h2 class="font-semibold">Le 12 de la soirée</h2><p class="text-petit text-muted-foreground">Sur tous les écrans, dès le lancement</p></div>
          <p class="min-w-0 flex-[2_1_17rem]"><span class="block text-secondaire">{soiree.ville}</span>
            <span class="block text-petit {d.manque ? 'alerte' : 'text-muted-foreground'}">{d.manque ? (d.manque.de ? `Manque : ${d.manque.de} prête le sien` : 'Manque : celui de l\'appli sert') : { ville: 'En place', pays: `12 du pays : ${d.montre?.de ?? d.montre?.ville ?? ''}`, decor: `12 du décor : ${d.montre ? d.montre.de ?? d.montre.ville : "celui de l'appli"}` }[d.choix]}</span></p>
          <div class="gestes"><Button variant={d.manque ? 'default' : 'outline'} class={d.manque ? 'bouton-manque' : ''} aria-expanded={ouvert === 'douze'} onclick={() => { taire(); vue = ''; ouvert = ouvert === 'douze' ? '' : 'douze' }} data-ouvrir="douze">{ouvert === 'douze' ? 'Fermer' : d.manque ? 'Le faire' : 'Ouvrir'}</Button></div>
          {#if ouvert === 'douze'}<ChoixDouze soiree={soiree.id} version={`${d.montre?.id}-${d.choix}`} onchange={lire} />{#if d.choix === 'ville'}<DouzeVille douze={d} ville={soiree.ville} onchange={lire} />{/if}{/if}
        </li>
      {/if}
      {#each PAVES as p (p.cle)}
        {@const l = element(p.cle)}
        {@const m = l?.manque}
        {@const voir = vu(p, l ?? {})}
        {@const son = entendu(p, l)}
        {@const plie = plies.includes(p.cle)}
        <li class="pave" class:manque={m} data-element={p.cle} data-etat={l?.etat ?? 'appli'} data-manque={m?.cause ?? ''}>
          <div class="image" class:tel={p.telephone}><Vignette src={vignette(p, p.scenes[p.cle === 'hymne' ? 1 : p.cle === 'devoilement' ? 6 : 0])} habillage={p.telephone ? null : decor} haute={p.telephone} /></div>
          <div class="nom"><h2 class="font-semibold">{p.nom}</h2><p class="text-petit text-muted-foreground">{p.quand}</p></div>
          <div class="fait"><Tv class="size-5 shrink-0 text-muted-foreground" aria-hidden="true" /><p class="min-w-0"><span class="sr-only">À l'écran : </span><span class="block text-secondaire break-words">{voir[0]}</span>
            <span class="block text-petit break-words {m && VUS.includes(m.cause) ? 'alerte' : 'text-muted-foreground'}">{m && VUS.includes(m.cause) ? m.dit : voir[1]}</span></p></div>
          <div class="fait"><Music class="size-5 shrink-0 text-muted-foreground" aria-hidden="true" /><p class="min-w-0"><span class="sr-only">Le son : </span><span class="block text-secondaire break-words">{son[0]}</span>
            <span class="block text-petit break-words {m && ['fichier', 'calage'].includes(m.cause) ? 'alerte' : 'text-muted-foreground'}" data-dit-manque>{m && ['fichier', 'calage'].includes(m.cause) ? m.dit : son[1]}</span></p></div>
          <div class="gestes">
            {#if p.scenes.length > 1}<Button variant="ghost" size="icon" class="w-auto gap-1 px-2" aria-expanded={!plie} aria-label={`${p.scenes.length} moments : ${p.nom}`} onclick={() => plier(plie ? plies.filter((c) => c !== p.cle) : [...plies, p.cle])} data-deplier={p.cle}>{p.scenes.length}<ChevronDown class="size-4 transition-transform {plie ? '' : 'rotate-180'}" aria-hidden="true" /></Button>{/if}
            <Button variant="outline" size="icon" disabled={!jouable(p)} aria-label={`Lire : ${p.nom}`} onclick={() => ici(p.scenes[0][0])} data-lire={p.cle}><Play class="size-4" aria-hidden="true" /></Button>
            {#if m?.cause === 'calage'}<Button class="bouton-manque" href={l.calage.page} data-caler-vite={p.cle}>Caler</Button>
            {:else if m?.geste}<BoutonFichier plein nom={m.geste} aide={`${m.geste} : ${p.nom}`} accept={VUS.includes(m.cause) ? FILMS : [l.places.video && FILMS, l.places.son && SONS].filter(Boolean).join(',')}
              part={envoi?.cible === `vite-${p.cle}` ? envoi.part : null} occupe={!!envoi} onfichier={(f) => m.cause === 'assemblage' ? envoyerEcran(l, f, `vite-${p.cle}`) : envoyer(l, m.cause === 'film' ? { video: l.film.place } : l.places, f, `vite-${p.cle}`)} data-deposer-vite={p.cle} />{/if}
            {#if l}<Button variant="outline" aria-expanded={ouvert === p.cle} aria-label={`${ouvert === p.cle ? 'Fermer' : 'Ouvrir'} : ${p.nom}`} onclick={() => { taire(); vue = ''; ouvert = ouvert === p.cle ? '' : p.cle }} data-ouvrir={p.cle}>{ouvert === p.cle ? 'Fermer' : 'Ouvrir'}</Button>{/if}
          </div>

          {#if p.scenes.length > 1 && !plie}
            <ul class="scenes" class:tels={p.telephone} aria-label={`Les moments : ${p.nom}`}>
              {#each p.scenes as s (s[0])}
                <li><Button variant="ghost" class="h-auto w-full flex-col items-stretch gap-1.5 justify-start rounded-lg border-transparent! p-1 text-left font-normal whitespace-normal" disabled={!jouable(p)} aria-label={`Lire : ${s[2]}`} onclick={() => ici(s[0])} data-moment={s[0]}>
                  <Vignette src={vignette(p, s)} habillage={p.telephone ? null : decor} haute={p.telephone} /><span class="text-petit">{s[2]}</span></Button></li>
              {/each}
            </ul>
          {/if}

          {#if l && ouvert === p.cle}
            {@const film = l.fichier?.sorte === 'video'}
            {@const sien = l.etat === 'propre' && !(film && l.fichier.nom !== l.places.video)}
            <div class="detail" data-detail={p.cle}>
              <div class="icones">
                {#each ['video', 'son'].filter((s) => s in l.places) as s (s)}
                  {@const f = l.fichiers[s]}
                  {@const Icone = s === 'video' ? Video : Music}
                  {#if f}<a class="icone" class:propre={l.etat === 'propre'} href={f.recuperer} download={f.titre} aria-label={`Récupérer ${s === 'video' ? 'la vidéo' : 'le son'} : ${f.titre}`} data-recuperer={s}>
                    <Icone class="size-6" aria-hidden="true" /><span class="fleche" aria-hidden="true"><ArrowDown class="size-3" strokeWidth={3} /></span></a>
                  {:else}<span class="icone" role="img" aria-label={s === 'video' ? 'Une vidéo, pas déposée' : 'Un son, pas déposé'}><Icone class="size-6" aria-hidden="true" /></span>{/if}
                {/each}
              </div>
              <div class="texte">
                <p><span class="font-semibold">{p.cle === 'mode_emploi' ? 'La vidéo en cœurs' : l.titre}</span> <span class="text-petit text-muted-foreground">{p.cle === 'mode_emploi' && !repli ? "Elle sert dans tous les décors qui n'ont pas leur film" : l.genre}</span></p>
                <p class="text-secondaire break-words" data-fichier>{l.fichier ? decrit(l.fichier) : l.dit}</p>
                <p class="text-petit text-muted-foreground">{l.etat === 'propre' && repli ? 'Fichier du repli' : ETATS[l.etat]}</p>
              </div>
              <div class="gestes">
                {#if film}<Button variant="outline" aria-expanded={vue === l.cle} aria-label={`${vue === l.cle ? 'Fermer' : 'Voir'} : ${l.titre}`} onclick={() => { taire(); vue = vue === l.cle ? '' : l.cle }}>{vue === l.cle ? 'Fermer' : 'Voir'}</Button>
                {:else if l.fichier || l.etat === 'appli'}<Button variant="outline" aria-label={`${ecouteDe === l.cle ? 'Arrêter' : 'Écouter'} : ${l.titre}`} onclick={() => ecouter(l, l.fichier?.adresse, l.cle)}>{ecouteDe === l.cle ? 'Arrêter' : 'Écouter'}</Button>{/if}
                <BoutonFichier nom={sien ? 'Remplacer' : l.places.video?.includes('--') ? 'Déposer pour ce décor' : 'Déposer'} aide={`${sien ? 'Remplacer' : 'Déposer'} : ${l.titre}`} remplace={sien && film ? l.fichier.titre : ''} accept={[l.places.video && FILMS, l.places.son && SONS].filter(Boolean).join(',')}
                  part={envoi?.cible === l.cle ? envoi.part : null} occupe={!!envoi} onfichier={(f) => envoyer(l, l.places, f, l.cle)} data-deposer={l.cle} />
                {#if l.etat === 'propre'}
                  {#if film}<BoutonMaintenu forme="bouton" nom="Retirer" onconfirme={() => retirer(l)} />
                  {:else}<Button variant="outline" aria-label={`Retirer : ${l.titre}`} onclick={() => retirer(l)}>Retirer</Button>{/if}
                {/if}
              </div>
              {#if l.calage}
                <div class="calage" data-calage-de={l.calage.etat}>
                  <span class="min-w-0 flex-1 basis-56 text-secondaire" class:alerte={l.calage.etat === 'a_refaire'}>{CALAGES[l.calage.etat][0]}{l.calage.etat === 'a_refaire' ? (repli ? ", l'ancien sert en attendant" : ', celui du repli sert en attendant') : ''}</span>
                  <a class="caler" href={l.calage.page} data-caler={l.cle}>{CALAGES[l.calage.etat][1]}</a>
                </div>
              {/if}
              {#if vue === l.cle && film}
                <!-- svelte-ignore a11y_media_has_caption : l'hôte la fabrique -->
                <video class="w-full rounded-xl bg-black" src={l.fichier.adresse} controls autoplay playsinline></video>
              {/if}
              {#if p.cle === 'avant' && film && 'decor' in l && !repli}
                <label class="grid basis-full gap-1 text-secondaire">Le décor de cette vidéo
                  <select class="saisie w-full max-w-md" value={l.decor} onchange={(ev) => direDecor(l, ev)} data-decor-video>
                    <option value="">Cœurs</option><option value="tous">Aucun : elle va avec tous les décors</option>
                    {#each habillages.filter((h) => h.id) as h (h.id)}<option value={h.id}>{h.nom}</option>{/each}
                  </select></label>
              {/if}
              {#if p.cle === 'mode_emploi' && !repli}
                <div class="grid basis-full gap-2" data-films>
                  <h3 class="text-secondaire font-medium">Ses films, décor par décor</h3>
                  {#if l.film && !l.film.fichier}
                    <div class="film"><span class="min-w-0 flex-1 basis-40 text-secondaire">{decor.nom}<span class="block text-petit alerte">Pas encore de film : la vidéo en cœurs passe</span></span>
                      <BoutonFichier nom="Déposer le film" aide={`Déposer le film : ${decor.nom}`} accept={FILMS} part={envoi?.cible === 'film' ? envoi.part : null} occupe={!!envoi} onfichier={(f) => envoyer(l, { video: l.film.place }, f, 'film')} data-deposer-film={l.film.place} /></div>
                  {:else if !l.film && decor.id}<p class="text-secondaire text-muted-foreground">{decor.nom} n'a pas de version graphique : la vidéo en cœurs y passe toujours.</p>{/if}
                  {#each l.films as f (f.nom)}
                    {@const nom = habillages.find((h) => h.id === f.habillage)?.nom ?? f.habillage}
                    <div class="film" data-film-decor={f.habillage}>
                      <span class="min-w-0 flex-1 basis-40 text-secondaire break-words">{nom}<span class="block text-petit text-muted-foreground">{decrit(f)}</span>{#if f.assemblage}<span class="block text-petit {['telephone', 'echec'].includes(f.assemblage.etat) ? 'alerte' : 'text-muted-foreground'}" data-assemblage={f.assemblage.etat}>{f.assemblage.dit}</span>{/if}</span>
                      <Button variant="outline" aria-label={`${vue === f.nom ? 'Fermer' : 'Voir'} : ${nom}`} onclick={() => { taire(); vue = vue === f.nom ? '' : f.nom }}>{vue === f.nom ? 'Fermer' : 'Voir'}</Button>
                      <a class="caler" href={f.recuperer} download={f.titre} aria-label={`Récupérer : ${nom}`}>Récupérer</a>
                      <BoutonFichier nom="Remplacer" remplace={f.titre} aide={`Remplacer : ${nom}`} accept={FILMS} part={envoi?.cible === f.nom ? envoi.part : null} occupe={!!envoi} onfichier={(x) => envoyer(l, { video: f.nom }, x, f.nom)} />
                      <BoutonMaintenu forme="bouton" nom="Retirer" onconfirme={() => retirer(l, f)} />
                      {#if vue === f.nom}
                        <!-- svelte-ignore a11y_media_has_caption : l'hôte la fabrique -->
                        <video class="w-full rounded-xl bg-black" src={f.adresse} controls autoplay playsinline></video>
                      {/if}
                    </div>
                  {/each}
                </div>
              {/if}
              {#if l.gardes.length}
                <details class="basis-full" data-gardes={l.places.son}>
                  <summary class="cursor-pointer text-secondaire text-muted-foreground">Autres sons gardés ({l.gardes.length})</summary>
                  <ul class="mt-2 grid gap-1">
                    {#each l.gardes as g (g.id)}
                      <li class="flex flex-wrap items-center gap-2 text-secondaire">
                        <span class="min-w-0 flex-1 basis-40 break-words">{g.titre}</span>
                        <Button variant="ghost" size="sm" aria-label={`${ecouteDe === g.id ? 'Arrêter' : 'Écouter'} : ${g.titre}`} onclick={() => ecouter(l, `/api/sons/${l.places.son}/gardes/${g.id}`, g.id)}>{ecouteDe === g.id ? 'Arrêter' : 'Écouter'}</Button>
                        <Button variant="outline" size="sm" aria-label={`Utiliser : ${g.titre}`} onclick={() => surGarde(l, g, false)}>Utiliser</Button>
                        <BoutonMaintenu nom={`Supprimer ${g.titre}`} onconfirme={() => surGarde(l, g, true)} />
                      </li>
                    {/each}
                  </ul>
                </details>
              {/if}
            </div>
          {/if}
          {#if dit[p.cle]}<p class="basis-full text-secondaire {dit[p.cle].souci ? 'text-destructive' : 'text-muted-foreground'}" role={dit[p.cle].souci ? 'alert' : 'status'} data-dit>{dit[p.cle].texte}</p>{/if}
        </li>
      {/each}
    </ol>

    {#if villes.length}
      <section class="mt-6" aria-labelledby="villes-sans-12" data-villes-sans-12>
        <h2 id="villes-sans-12" class="font-semibold">D'autres villes attendent leur 12</h2>
        <ul class="mt-2 grid gap-2">
          {#each villes as v (v.douze.manque.cle)}{@const c = v.douze.manque.cle}
            <li class="pave manque" data-ville={c}>
              <div class="image grid justify-items-center">{#if v.douze.montre}<img src={srcDouze(v.douze.montre.id, true)} alt="" class="h-18 w-auto" />{:else}<span class="text-grand font-light text-muted-foreground">12</span>{/if}</div>
              <div class="nom"><h3 class="font-semibold">{v.soiree.ville}</h3><p class="text-petit text-muted-foreground">{v.soiree.nom}</p></div>
              <p class="alerte min-w-0 flex-[2_1_17rem] text-petit">{v.douze.manque.de ? `Manque : ${v.douze.manque.de} prête le sien` : "Manque : celui de l'appli sert"}</p>
              <div class="gestes"><Button class="bouton-manque" aria-expanded={villeOuverte === c} onclick={() => (villeOuverte = villeOuverte === c ? '' : c)}>{villeOuverte === c ? 'Fermer' : 'Le faire'}</Button></div>
              {#if villeOuverte === c}<DouzeVille douze={v.douze} ville={v.soiree.ville} onchange={lire} />{/if}
            </li>
          {/each}
        </ul>
      </section>
    {/if}

    {#if telephones}<FilmsEmploi {telephones} onchange={lire} />{/if}

    <label class="mt-6 grid max-w-sm gap-1 text-secondaire">Nom de cet habillage
      {#key sur}<input class="saisie w-full" value={e.nom} maxlength="40" onchange={renommer} data-nom-habillage />{/key}</label>
    <p class="mt-3 text-secondaire text-muted-foreground">Les sons et les vidéos d'une émission sont les mêmes chaque année ; seul le décor change d'une soirée à l'autre. Sons : 5 Mo au plus. Vidéos : 400 Mo au plus, gardées sur le NAS.</p>
  {/if}
</div>

{#if montre}<MontrerAppli entier habillage={decor.donnees ? { id: decor.id, donnees: decor.donnees } : null} emission={montre.emission} depart={montre.depart} onferme={() => { montre = null; lire() }} />{/if}

<style>
  .alerte { color: var(--relancer); }
  .tete { display: flex; flex-wrap: wrap; gap: 1rem; }
  .onglets { display: grid; flex: 3 1 26rem; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 0.5rem; }
  .decor { display: flex; flex: 2 1 20rem; align-items: center; gap: 0.9rem; border: 1px solid var(--border); border-radius: 0.75rem; background: var(--card); padding: 0.65rem; }
  .choisir { display: grid; gap: 0.5rem; }
  .pave { display: flex; flex-wrap: wrap; align-items: center; gap: 0.75rem 1rem; border: 2px solid var(--border); border-radius: 0.9rem; background: var(--card); padding: 0.75rem 1rem; }
  .pave.manque { border-color: var(--relancer); background: color-mix(in oklab, var(--relancer) 20%, var(--card)); }
  .pave.manque .text-muted-foreground, .pave.manque :global(.text-muted-foreground) { color: color-mix(in oklab, var(--foreground) 78%, transparent); }
  .image { width: 8rem; flex: none; }
  .image.tel { display: grid; width: 8rem; justify-items: center; }
  .image.tel :global(img) { width: 2.5rem; border-radius: 0.3rem; }
  .nom { flex: 1 1 8rem; min-width: 0; }
  .fait { display: flex; flex: 1 1 8.5rem; min-width: 0; align-items: center; gap: 0.6rem; }
  .gestes { display: flex; flex-wrap: wrap; align-items: center; justify-content: flex-end; gap: 0.5rem; margin-left: auto; }
  .gestes :global(.bouton-manque) { border-color: var(--relancer); background: var(--relancer); color: var(--relancer-foreground); font-weight: 600; }
  .scenes { display: grid; flex: 1 1 100%; grid-template-columns: repeat(auto-fill, minmax(8.5rem, 1fr)); gap: 0.25rem; }
  .scenes.tels { grid-template-columns: repeat(auto-fill, minmax(6rem, 1fr)); }
  .detail { display: flex; flex: 1 1 100%; flex-wrap: wrap; align-items: center; gap: 0.75rem 1rem; border-radius: 0.75rem; background: var(--background); padding: 0.9rem; }
  .icones { display: flex; gap: 0.75rem; }
  .icone { position: relative; display: grid; width: 3.25rem; height: 3.25rem; place-items: center; border: 1px dashed var(--muted-foreground); border-radius: 0.85rem; color: var(--muted-foreground); }
  a.icone { color: var(--foreground); }
  .icone.propre { border: 1px solid var(--primary); background: color-mix(in oklab, var(--primary) 25%, transparent); }
  .icone:focus-visible, .caler:focus-visible { outline: 3px solid color-mix(in oklab, var(--primary) 55%, transparent); outline-offset: 2px; }
  .fleche { position: absolute; right: -0.35rem; bottom: -0.35rem; display: grid; width: 1.25rem; height: 1.25rem; place-items: center; border-radius: 1rem; background: var(--primary); color: var(--primary-foreground); }
  .texte { flex: 1 1 12rem; min-width: 0; }
  .caler { display: inline-flex; min-height: var(--hauteur-bouton); align-items: center; border: 1px solid var(--primary); border-radius: 0.5rem; padding: 0 0.75rem; font-size: var(--text-secondaire); white-space: nowrap; }
  .calage, .film { display: flex; flex: 1 1 100%; flex-wrap: wrap; align-items: center; gap: 0.5rem 0.9rem; border-radius: 0.75rem; background: var(--card); padding: 0.5rem 0.5rem 0.5rem 0.9rem; }
  @media (max-width: 40rem) {
    .onglets { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .decor { flex-wrap: wrap; }
    .choisir { display: flex; flex: 1 1 100%; flex-wrap: wrap; }
    .pave { padding: 0.75rem; }
    .image { width: 6rem; }
    .nom { flex-basis: calc(100% - 8rem); }
    .fait { flex-basis: 100%; }
    .gestes { justify-content: flex-start; margin-left: 0; }
  }
</style>
