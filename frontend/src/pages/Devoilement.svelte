<script>
  import Drapeau from '$lib/Drapeau.svelte'
  import { Button } from '$lib/components/ui/button/index.js'
  import BoutonNu from '$lib/components/ui/button/bouton-nu.svelte'
  // Le dévoilement, joué sur le téléphone de l'hôte (en paysage, recopié sur la télé) à partir des points figés.
  // Toucher l'écran : pas suivant. Le pas est gardé côté serveur : après une coupure, on reprend où l'on était.
  import { onMount, onDestroy } from 'svelte'
  import { flip } from 'svelte/animate'
  import { cubicInOut } from 'svelte/easing'
  import { fade, scale } from 'svelte/transition'
  import { api } from '$lib/api.js'
  import { tenir } from '$lib/tenir.js'
  import { note, normaliser } from '$lib/pays.js'
  import Embleme from '$lib/Embleme.svelte'
  import Compteur from '$lib/Compteur.svelte'
  import EcranJumeaux from './EcranJumeaux.svelte'
  import DernierVote from '$lib/DernierVote.svelte'
  import Donneurs from '$lib/Donneurs.svelte'
  import CompteRebours from '$lib/CompteRebours.svelte'
  import StopVote from '$lib/StopVote.svelte'
  import Fond from '$lib/Fond.svelte'
  import Trame from '$lib/Trame.svelte'
  import Spectacle from '$lib/Spectacle.svelte'
  import VideoDevoilement from '$lib/VideoDevoilement.svelte'
  import { etat as volume } from '$lib/spectacles/direct.svelte.js'
  import { deDevoilement, notresDe } from '$lib/spectacles/donnees.js'
  import { estPlat, M } from '$lib/spectacles/index.js'
  import { momentDevoilement } from '$lib/spectacles/temps.js'
  import { planFond } from '$lib/fond.js'
  import { image as adresse } from '$lib/api.js'
  import { codePays } from '$lib/pays.js'
  import { MOTIF_SVG, MARCHES } from '$lib/coeurs.js'
  import { adopter, aVif, E, suivreServeur } from '$lib/habillage.js'
  import { poserDouze } from '$lib/douze.svelte.js'
  import { tuilePoints } from '$lib/decors.js'
  import BoutonSon from '$lib/BoutonSon.svelte'
  import NotrePays from '$lib/NotrePays.svelte'
  import { prefersReducedMotion } from 'svelte/motion'
  import * as sons from '$lib/sons.js'
  import Chant from '$lib/Chant.svelte'
  import { avant, partir as partirAvant } from '$lib/avant.svelte.js'
  // 1.20 : `tele` = 'ecran' (l'écran télé du PC, piloté par la télécommande : aucun bouton de régie, le clic et le
  // clavier du PC restent en secours) ou 'apercu' (la miniature de la télécommande : rien n'est écrit, aucun son,
  // aucun geste ; api.js refuse de toute façon les écritures). '' : le téléphone de l'hôte, comme avant.
  // 1.42 : `essai` : une soirée finie rejouée comme en direct (Réglages) ; l'état vit à part au serveur, rien n'est enregistré
  let { soiree, onferme = () => {}, tele = '', essai = false } = $props()
  const racine = $derived(essai ? `/api/devoilement/essai/${soiree}` : `/api/soirees/${soiree}`)
  const apercu = tele === 'apercu' || tele === 'visite'          // 1.53 : la visite, muette et en lecture seule comme l'aperçu

  let d = $state(null)
  let erreur = $state('')
  let pas = $state(0)
  // L'ordre du tableau suit le pas avec un temps de retard : d'abord les points s'additionnent dans la ligne,
  // puis la ligne glisse à sa nouvelle place.
  let pasTri = $state(0)
  let attenteTri
  const RETARD_TRI = 1300
  let hauteurEcran = $state(800)

  // Les pas (1.0), les mêmes que sur les téléphones des invités (le serveur les fixe : d.marche) :
  // tous les points du jury d'un coup, puis ceux du public chanson par chanson, de la plus mal placée par le jury à la mieux placée (1.6.1).
  let etapes = $derived.by(() => {
    if (!d) return []
    const jures = new Set(d.marche.jures)
    const parChanson = (jury) => {
      const lot = Object.fromEntries(d.chansons.map((c) => [c.id, []]))
      for (const inv of d.invites.filter((i) => jures.has(i.id) === jury))
        for (const p of inv.points) lot[p.chanson].push({ ...p, prenom: inv.prenom })
      return lot
    }
    const somme = (lot) => lot.reduce((t, p) => t + p.points, 0)
    const jury = parChanson(true), publicc = parChanson(false)
    const sortie = []
    if (jures.size) {
      const tous = Object.values(jury).flat()
      const top = [...d.chansons].sort((x, y) => somme(jury[y.id]) - somme(jury[x.id]) || x.ordre - y.ordre)
        .slice(0, 5).map((c) => ({ chanson: c.id, points: somme(jury[c.id]) }))
      sortie.push({ phase: 'top', jury: true, lot: tous, top })
    }
    for (const id of d.marche.public)
      sortie.push({ phase: 'public', chanson: id, lot: publicc[id], total: somme(publicc[id]), avant: somme(jury[id]) })
    return sortie
  })
  // pas 0 : l'attente ; pas 1 à N : les étapes ; pas N + 1 : le podium.
  let fin = $derived(etapes.length + 1)
  let fini = $derived(!!d && pas >= fin)
  let courant = $derived(pas > 0 && !fini ? etapes[pas - 1] : null)
  let chansons = $derived(d ? Object.fromEntries(d.chansons.map((c) => [c.id, c])) : {})
  let avecJury = $derived(!!d?.marche.jures.length)
  // 1.54.0 : ceux qui ont mis 12 points au pays appelé, jurés d'abord
  let donneurs = $derived(courant?.phase === 'public'
    ? d.invites.filter((i) => i.points.some((p) => p.chanson === courant.chanson && p.points === 12)).sort((a, b) => b.jury - a.jury) : [])

  // Le tableau : pendant le jeu, les totaux des pas déjà joués ; à la fin, le classement du serveur (égalités départagées).
  // Points reçus jusqu'à un pas donné, séparés jury / public (en mode « jury puis public »)
  function cumul(jusque) {
    const jury = Object.fromEntries(d.chansons.map((c) => [c.id, 0]))
    const pub = Object.fromEntries(d.chansons.map((c) => [c.id, 0]))
    for (const e of etapes.slice(0, jusque)) for (const p of e.lot) (e.jury ? jury : pub)[p.chanson] += p.points
    return { jury, pub }
  }
  let tableau = $derived.by(() => {
    if (!d) return []
    const affiche = cumul(Math.min(pas, etapes.length))
    const lignes = d.chansons.map((c) => ({ chanson: c.id, c, jury: affiche.jury[c.id], pub: affiche.pub[c.id],
                                           total: affiche.jury[c.id] + affiche.pub[c.id] }))
    if (pasTri >= fin) {          // le classement du serveur, avec ses égalités départagées
      const rang = Object.fromEntries(d.classement.map((l, i) => [l.chanson, { i, rang: l.rang }]))
      return lignes.map((l) => ({ ...l, rang: rang[l.chanson].rang })).sort((a, b) => rang[a.chanson].i - rang[b.chanson].i)
    }
    const tri = cumul(Math.min(pasTri, etapes.length))
    const t = (id) => tri.jury[id] + tri.pub[id]
    return lignes.sort((a, b) => t(b.chanson) - t(a.chanson) || a.c.ordre - b.c.ordre)
  })
  let plus = $derived(Math.max(1, ...tableau.map((l) => l.total)))
  // 1.14 : les pays dont les points du public sont déjà passés (pas courant compris) ont leur total dans un rond rose,
  // comme à l'Eurovision ; au podium, tous
  let faits = $derived(new Set(fini ? (d?.chansons || []).map((c) => c.id)
    : etapes.slice(0, pas).filter((e) => e.phase === 'public').map((e) => e.chanson)))
  let recu = $derived(new Set(courant ? (courant.chanson ? [courant.chanson] : courant.lot.map((p) => p.chanson)) : []))
  let teinte = $derived(courant?.jury ? 'jury' : 'public')
  // 1.7.0 : le dernier pas du public joue l'animation du dernier vote (lib/DernierVote.svelte) à la place du tableau.
  // Elle ne se joue que si l'on vient du pas d'avant (« Suivant », ou le téléphone de l'hôte) ; au rechargement ou en
  // revenant du podium, l'écran montre directement la fin.
  let dernierPas = $derived(!!courant && courant.phase === 'public' && pas === etapes.length)
  let animerDernier = $state(false)
  // 1.11.0 : le compte à rebours (lib/CompteRebours.svelte) avant la remontée, calé sur l'heure du serveur (`ecoule_ms`
  // du pas, d'après `pas_le`) : rechargée pendant le compte, la télé reprend au bon chiffre ; après 6 s, pas de compte.
  const COMPTE_MS = 6000
  let compte = $state(false)
  let compteDebut = $state(0)
  let voile = $state(false)          // le voile blanc après le 0 (jamais en mouvement réduit)
  let jouerPas = false               // ce pas vient d'un pas plus tôt vu ici : ses sons se jouent
  let totauxDernier = $derived.by(() => {
    if (!dernierPas) return {}
    const c = cumul(pas)
    return Object.fromEntries(d.chansons.map((x) => [x.id, c.jury[x.id] + c.pub[x.id]]))
  })

  // Cotillons du podium : une centaine de papiers, chacun avec sa place, sa couleur, sa durée et son retard.
  const COULEURS = ['#e5559f', '#f2ece2', '#a98fd8', '#7f9cc4', '#8fae6b', '#e0884a']
  const cotillons = Array.from({ length: 110 }, (_, i) => ({
    gauche: Math.random() * 100, retard: Math.random() * 2.5, duree: 2.8 + Math.random() * 2.6,
    couleur: COULEURS[i % COULEURS.length], largeur: 6 + Math.random() * 6, tourne: Math.random() * 360, rond: i % 4 === 0,
  }))

  let largeurEcran = $state(1280)
  function mesurer() { hauteurEcran = window.innerHeight; largeurEcran = window.innerWidth }
  const serre = $derived(!tele && (hauteurEcran <= 500 || largeurEcran < 1100))      // la régie sur un téléphone
  // Toutes les chansons tiennent dans la hauteur de l'écran : sur la télé les lignes gardent leur taille,
  // sur un iPhone elles rapetissent (quitte à devenir minuscules) plutôt que d'être coupées.
  let hauteurLigne = $derived(d ? Math.min(46, Math.max(6, (hauteurEcran * (grand ? 0.9 : 1) - (grand ? 0 : 44 + (avecJury || !tele ? 20 : 0))) / d.chansons.length - 2)) : 36)

  // Sur l'iPhone, un glissement du doigt de gauche à droite referme l'écran (les boutons deviennent petits).
  let depart = null
  function doigtPose(e) { const t = e.touches[0]; depart = { x: t.clientX, y: t.clientY } }
  function doigtLeve(e) {
    if (!depart) return
    const t = e.changedTouches[0], dx = t.clientX - depart.x, dy = Math.abs(t.clientY - depart.y)
    depart = null
    if (dx > 90 && dy < dx / 2 && !tele) onferme()
  }

  // 1.41 (choix du propriétaire du 23/12/2026) : la musique du dévoilement (Réglages › Sons) mène tout ; les temps des étapes sont
  // ses repères (Réglages › Calage), tenus par le serveur, qui dit à chaque lecture où elle doit en être (`musique_ms`).
  // Pendant qu'elle joue, les sons un par un se taisent ; restent les cloches des totaux. Sans fichier déposé : les sons de
  // l'appli, comme avant. Une archive rejouée au toucher n'a pas de musique non plus (rien ne la mène).
  const enDirect = $derived(d?.etat === 'devoilement')
  const enMusique = () => enDirect && sons.musiquePrete()
  function suivreMusique(lu) {
    if (d?.etat !== 'devoilement' || !lu.auto || !sons.musiquePrete()) return
    if (lu.auto.pause) { sons.suivreMusique(null); return }
    const ms = lu.auto.son_ms ?? lu.auto.musique_ms          // `son_ms` (1.75) : la visite, plus courte que la musique
    if (ms === null || ms === undefined) return
    if (!(attenteRevenue && lu.pas >= fin)) sons.suivreMusique(ms)      // la musique d'attente a pris la suite : on ne relance rien
    // 1.84.2 : le podium dure un peu plus que la musique : celle d'attente prend la suite sans attendre l'écran suivant
    if (lu.pas >= fin && d.musique_fin && d.musique_fin < d.bords.reperes.fin && ms >= Math.max(d.musique_fin, sons.dureeMusique() * 1000 - 300)) revenirAttente()
    if (lu.pas < fin && attenteRevenue) { attenteRevenue = false; sons.arreter('attente') }
  }
  // 1.59.1 (demande du propriétaire du 28/12/2026) : le triomphe reste tant que le podium est à l'écran ; la musique d'attente ne revient
  // qu'avec « Et notre pays ? », ou les jumeaux si notre pays ne chante pas (avant : 2,5 s avant la fin du morceau, sur le podium)
  let attenteRevenue = false
  function revenirAttente(couper = false) {
    if (couper) sons.taireMusique(2)             // l'écran suivant arrive : une musique plus longue que le podium s'efface
    if (attenteRevenue || tele === 'apercu') return
    attenteRevenue = true
    sons.boucle('attente', { montee: 2 })
  }

  // 1.8 : le pas est tenu par le serveur (conseil 1.8.0). Tout passe seul ; cet écran
  // n'envoie jamais un numéro de pas, seulement des actions (suivant, revenir, pause, reprendre, aller), et prend le pas
  // que le serveur lui rend. Il relit le serveur chaque seconde, et tout de suite à l'échéance d'un pays.
  let auto = $state(null)          // { actif, pause, prochain_dans, duree } tel que lu
  let luA = $state(0)              // heure de la lecture de `auto` (horloge de cet écran)
  let maintenantMs = $state(Date.now())
  let ecouleLu = 0                 // le temps déjà passé dans le pas, à la dernière lecture
  let charge = false               // le premier pas lu au chargement ne rejoue pas d'animation
  let gestes = 0                   // une lecture partie avant un geste est ignorée : elle date d'avant lui
  let echeance, aussi

  function appliquer(lu) {
    if (lu.pas === null || lu.pas === undefined) return
    auto = lu.auto || null
    luA = Date.now()
    clearTimeout(echeance)
    if (auto?.actif && !auto.pause && auto.prochain_dans !== null)
      echeance = setTimeout(relire, auto.prochain_dans + 60)     // le pays suivant, à l'heure du serveur
    // 1.43 : les lampes se mettent en place : relire à l'heure du départ ; et à la victoire, pour que le salon la suive
    clearTimeout(aussi)
    if (auto?.preparation_ms > 0) aussi = setTimeout(relire, auto.preparation_ms + 30)
    else if (lu.pas === etapes.length && auto?.musique_ms != null && auto.musique_ms < d.bords.reperes.victoire)
      aussi = setTimeout(relire, d.bords.reperes.victoire - auto.musique_ms + 30)
    // 1.41 : la révélation reprise du début (après un trou sans régie) se rejoue, avec sa musique
    const rejoue = lu.pas === pas && lu.pas === etapes.length && ecouleLu - (lu.auto?.ecoule_ms ?? 0) > 1500 && !lu.auto?.pause
    if (lu.pas !== pas || !charge || rejoue) aller(lu.pas, lu.auto?.ecoule_ms ?? null)
    ecouleLu = lu.auto?.ecoule_ms ?? 0
    charge = true
    suivreMusique(lu)
  }
  let parti = false                                // 1.82.1 : l'écran est fermé : une lecture encore en route ne relance pas la musique
  async function relire() {
    if (!d || document.hidden) return
    const g = gestes
    try {
      const lu = await api.get(`${racine}/devoilement`)
      if (parti) return
      if (g === gestes && lu.etat === 'devoilement') appliquer(lu)
      // 1.9 : le podium a eu son temps, le serveur a terminé le dévoilement : place aux jumeaux
      else if (lu.etat === 'devoilee' && d.etat === 'devoilement') { revenirAttente(true); d.etat = 'devoilee'; vientDeFinir = true; jumeaux = true }
    } catch { /* coupure passagère */ }
  }
  async function agir(action, extra = {}) {
    if (apercu) return                             // 1.20 : l'aperçu ne fait jamais avancer la télé
    if (compte && action === 'suivant') return     // 1.11.0 : pendant le compte à rebours, « suivant » est sans effet
    gestes++
    if (d?.etat !== 'devoilement') {             // on rejoue une archive : tout se passe ici
      if (action === 'suivant') aller(pas + 1)
      else if (action === 'revenir') aller(pas - 1)
      else if (action === 'aller') aller(extra.pas)
      return
    }
    try { appliquer(await api.post(`${racine}/pas`, { action, ...extra })) }
    catch (e) { erreur = e.message }
  }

  // 1.9 : le selfie en grand (Réglages)
  // 1.43 : où en est la musique, à l'instant (fond animé) ; null en pause ou pendant la mise en place des lampes
  const msMusique = () => (auto?.musique_ms == null || auto.pause ? null : auto.musique_ms + Date.now() - luA)
  let preparation = $derived(auto?.preparation_ms > 0 && pas === 0)
  // 1.43 : en direct, le drapeau du pays ondule sur tout l'écran (lib/Fond.svelte) et le contenu tient sur des panneaux
  // sombres, à l'écart du pourtour que la Hue Sync Box recopie sur les lampes. Une archive garde le fond noir.
  let surFond = $derived(enDirect && !preparation)
  // 1.72 : « On veut les notes ! » continue pendant que les lampes se placent, et s'arrête quand le dévoilement part
  const chant = $derived(enDirect && preparation)
  // 1.75 : la vidéo avant le dévoilement, si elle joue, tient la place du chant ; elle s'efface au départ
  $effect(() => { if (!d || tele === 'apercu') return; sons.chanter(chant && !avant.visible); if (!chant) partirAvant() })
  // 1.48 : la télé (et la régie sur un PC, recopiée comme elle) : tout en cœurs, sans panneau. Le téléphone garde les siens.
  let grand = $derived(surFond && !serre)
  // 1.59 : un habillage à photo joue tout le dévoilement en volume, par-dessus l'écran habituel, qui reste dessous et reprend en cas de panne
  const plat = estPlat(E.decor.scene), ouvertA = performance.now()
  let debutNotre = 0
  const vueVolume = $derived.by(() => {
    if (!d || !enDirect || serre || tele === 'apercu' || !E.decor.scene) return null          // dès la mise en place des lampes : les scènes ont le temps de se préparer
    const donnees = deDevoilement(d, (c) => codePays(c.pays, c.code_pays)), plan = planFond(d)
    // 1.69 : un décor dessiné à plat joue aussi « Et notre pays ? », et la mise en place des lampes
    if (plat) Object.assign(donnees, { variante: 'devoilement', notres: notresDe((d.notre_pays ?? []).map((b) => { const c = d.notres.find((x) => x.id === b.chanson) ?? {}; return { ...b, pays: c.pays, code: codePays(c.pays, c.code_pays) } })) })
    return { donnees, quand: () => { if (plat && vueNotre) return { m: M.notre, t: (performance.now() - debutNotre) / 1000 }
               const ms = msMusique(); if (ms === null) return plat && preparation ? { m: M.preparation, t: (performance.now() - ouvertA) / 1000 } : null
               return momentDevoilement(ms / 1000, plan, donnees) },
             portraits: d.invites.map((v) => ({ id: v.id, portrait: adresse(`/api/soirees/${soiree}/invites/${v.id}/portrait`) })) }
  })
  let enVolume = $state(false)
  // 1.70 : la vidéo préparée pendant l'émission (`d.film` : le serveur a vérifié qu'elle porte ces points-là) ; sans elle, ou au moindre
  // ennui, l'écran en direct, comme avant. Il reste monté dessous : textes, sons et pas suivent le serveur.
  let videoPanne = $state(false), videoJoue = $state(false)
  const enVideo = $derived(!!d?.film && enDirect && !essai && !serre && !apercu && !videoPanne && !jumeaux && !vueNotre)
  $effect(() => { if (!enVideo) videoJoue = false })
  const joue = $derived(!!vueVolume && !volume.panne && !jumeaux && (!vueNotre || plat) && !videoJoue)
  $effect(() => { if (!joue) enVolume = false })
  let jauge = $state(null)                // où en est la remontée (DernierVote), pour le fond
  const COEURS = $derived((d?.pas, `url("data:image/svg+xml,${encodeURIComponent(`<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'>${tuilePoints() || `<path d='${MOTIF_SVG}'/>`}</svg>`)}")`))
  // un cœur pour `parCoeur` points, 24 au plus sur une ligne
  let parCoeur = $derived(Math.max(1, plus / 24))
  const enCoeurs = (l) => { const tout = Math.min(24, Math.ceil(l.total / parCoeur)), jury = Math.min(tout, Math.ceil(l.jury / parCoeur)); return [jury, tout - jury] }
  let reglages = $state({})
  function finRevelation() {
    // 1.11.0 : le gagnant : le tambour s'arrête, la fanfare puis les applaudissements (sur l'horloge audio). 1.41 : avec la
    // musique du dévoilement, rien : elle est déjà sur sa victoire. Le podium suit à son repère, au serveur.
    sons.arreter('tambour')
    gagnantA = performance.now()
    if (!enMusique()) sons.enchainer(['fanfare', 'applaudissements'])
  }
  let finDemandee = false
  $effect(() => {
    // le podium a eu son temps : la télé termine elle-même (le serveur le fait aussi, au prochain « je regarde »)
    if (d?.etat === 'devoilement' && fini && auto?.actif && !enPause && resteMs === 0 && !finDemandee) {
      finDemandee = true
      terminer()
    }
  })

  onMount(async () => {
    mesurer()
    api.get('/api/reglages').then(({ reglages: r }) => { reglages = { ...reglages, ...r }; sons.regler(r) })      // 1.41 : dans `reglages` depuis la 1.33
     .catch(() => {})
    try {
      const lu = await api.get(`${racine}/devoilement`)
      if (parti) return
      // 1.12 : notre pays n'est ni dans le tableau, ni appelé, ni au podium ; « Et notre pays ? » suit le podium
      if (!tele) { poserDouze(lu.douze); sons.pourEmission(lu.emission) }
      if (!tele) suivreServeur(lu.habillage)              // 1.51 : la régie et l'essai ; l'écran télé le tient de /api/tele
      d = { ...lu, chansons: lu.chansons.filter((c) => !c.hors_points).map(normaliser),
            notres: lu.chansons.filter((c) => c.hors_points).map(normaliser), nbChansons: lu.chansons.length }
      pas = pasTri = Math.min(d.pas, fin)
      auto = lu.auto || null
      luA = Date.now()
      if (lu.etat === 'devoilement') appliquer(lu)
      charge = true
    } catch (e) { erreur = e.message }
    garderEcran()
  })

  const suivi = setInterval(relire, 1000)
  const horlogeEcran = setInterval(() => (maintenantMs = Date.now()), 100)
  // 1.8 : « je regarde » toutes les 2 s : sans régie devant l'écran, le serveur arrête le défilement (iPhone verrouillé)
  const regard = setInterval(() => {
    if (d?.etat === 'devoilement' && !document.hidden && !apercu) api.post(`${racine}/regard`).catch(() => {})
  }, 2000)
  // 1.8 : l'écran reste allumé pendant le dévoilement (sinon l'iPhone se verrouille et la recopie AirPlay s'arrête)
  let verrou = null
  async function garderEcran() {
    if (apercu) return
    try { if ('wakeLock' in navigator && !document.hidden) verrou = await navigator.wakeLock.request('screen') } catch { /* refusé : tant pis */ }
  }
  function visibilite() {
    if (!document.hidden) { garderEcran(); relire(); if (d?.etat === 'devoilement' && !apercu) api.post(`${racine}/regard`).catch(() => {}) }
  }
  onDestroy(() => { parti = true; if (!tele) { adopter('', null); poserDouze(null) } sons.arreterTout(); clearTimeout(attenteVoile); clearInterval(suivi); clearInterval(horlogeEcran); clearInterval(regard); clearTimeout(echeance); clearTimeout(aussi); if (essai) api.post(`${racine}/terminer`).catch(() => {}); try { verrou?.release() } catch { /* rien */ } })

  // Le temps qui reste avant le pays suivant (barre rose sous l'addition)
  let resteMs = $derived(auto?.actif && !auto.pause && auto.prochain_dans !== null ? Math.max(0, auto.prochain_dans - (maintenantMs - luA)) : null)
  let enPause = $derived(!!auto?.actif && auto.pause)
  let avantDernier = $derived(pas === etapes.length - 1)

  // 1.86 : le nom du vainqueur s'affiche toujours avant le podium. Sur un ordinateur lent, la remontée pouvait encore courir quand la musique
  // arrivait au podium : elle s'arrête, le vainqueur tient `VAINQUEUR_MS`, puis le podium vient.
  const VAINQUEUR_MS = 1800
  let gagnantA = 0, finirVote = $state(false), attentePodium = null
  function attendreVainqueur(n) {
    if (n !== fin || pas !== etapes.length || !animerDernier || d?.etat !== 'devoilement') { clearTimeout(attentePodium); attentePodium = null; return false }
    if (attentePodium) return true
    const reste = gagnantA ? VAINQUEUR_MS - (performance.now() - gagnantA) : VAINQUEUR_MS
    if (reste <= 0) return false
    compte = false; finirVote = true
    attentePodium = setTimeout(() => { animerDernier = false; attentePodium = null; aller(fin) }, reste)
    return true
  }
  onDestroy(() => clearTimeout(attentePodium))
  function aller(n, ecoule = null) {
    n = Math.max(0, Math.min(fin, n))
    if (attendreVainqueur(n)) return
    gagnantA = 0; finirVote = false
    // 1.8 : les pays en lice se jouent dès qu'on entre dans le dernier pas depuis un pas plus tôt vu sur cet écran
    // (pas seulement le pas juste avant) ; au chargement ou en revenant du podium : la fin tout de suite.
    // 1.11.0 : chargée pendant le compte à rebours (d'après le serveur), la télé reprend le compte et joue la remontée.
    const versDernier = n === etapes.length && etapes[n - 1]?.phase === 'public'
    const dansLeCompte = d?.etat === 'devoilement' && ecoule !== null && ecoule < COMPTE_MS
    animerDernier = versDernier && ((charge && pas < n) || dansLeCompte)
    jouerPas = charge && n > pas
    if (animerDernier) compteDebut = Date.now() - Math.max(0, ecoule ?? 0)
    compte = animerDernier && (ecoule === null || ecoule < COMPTE_MS)
    if (animerDernier && !enMusique()) sons.boucle('tambour')       // un seul roulement : du compte à rebours jusqu'à la fanfare
    else sons.arreter('tambour')
    if (jouerPas && n >= 1 && n <= etapes.length) sonsDuPas(etapes[n - 1], n, ecoule ?? 0)
    clearTimeout(attenteTri)
    if (n === pas + 1 && n <= etapes.length) {
      // un pas en avant : les points s'ajoutent sur place, puis la ligne prend sa nouvelle place
      attenteTri = setTimeout(() => (pasTri = n), RETARD_TRI)
    } else pasTri = n               // retour, « Tout afficher » ou podium : tout de suite
    pas = n
  }
  // 1.6 : « Terminer » ouvre les résultats sur les téléphones (avec les jumeaux de chacun) et passe la télé à
  // l'écran des jumeaux de vote ; « Fermer » y revient à la régie.
  let jumeaux = $state(false)
  let vientDeFinir = $state(false)              // 1.50 : le podium vient de finir (« Tout le monde debout ! » avant les duos)
  async function terminer() {
    if (apercu) return                             // 1.20 : l'aperçu attend que la télé passe aux jumeaux
    try { await api.post(`${racine}/terminer`) } catch { /* déjà terminée : on rejoue une archive */ }
    revenirAttente(true)
    vientDeFinir = d?.etat === 'devoilement'
    jumeaux = true
  }
  // 1.11.0 : les sons des points. Public : un son par pays, plus haut avec plus de points ; « douze » s'il a reçu un
  // 12. 1.40 (demande du propriétaire du 23/12/2026) : un seul son pour le jury, dont les
  // points arrivent ensemble (avant : un son par ligne du top 5).
  const aUnDouze = (lot) => lot.some((p) => p.points === 12)
  // 1.41 : avec la musique du dévoilement, une cloche quand le total s'affiche (1,35 s après le début du pays), rien d'autre
  const TOTAL_POSE = 1350
  function sonsDuPas(e, n, ecoule = 0) {
    if (enMusique()) {
      if (e?.phase === 'public' && n < etapes.length && ecoule < TOTAL_POSE) sons.cloche(e.total, { douze: aUnDouze(e.lot), dans: (TOTAL_POSE - ecoule) / 1000 })
      return
    }
    if (e?.phase === 'top') sons.jouer('jury')
    else if (e?.phase === 'public' && n < etapes.length) sons.jouer(aUnDouze(e.lot) ? 'douze' : 'point', { points: e.total })
  }
  let attenteVoile
  function finCompte() {
    compte = false
    if (prefersReducedMotion.current) return
    voile = true
    clearTimeout(attenteVoile)
    attenteVoile = setTimeout(() => (voile = false), 700)
  }

  // 1.12 : « Et notre pays ? » après le podium, seul au bout du temps du podium (Réglages), en manuel comme en
  // automatique (jamais au toucher : un toucher de trop sauterait le podium). Le serveur allonge d'autant le temps du
  // podium en automatique (NOTRE_PAYS_S).
  let vueNotre = $state(false)
  let attenteNotre
  const aNotre = () => !!d?.notre_pays?.length
  function voirNotre() { if (!aNotre()) return; vueNotre = true; debutNotre = performance.now(); if (enDirect) revenirAttente(true) }
  $effect(() => {
    clearTimeout(attenteNotre)
    if (!fini) { vueNotre = false; return }
    if (aNotre() && !vueNotre) attenteNotre = setTimeout(voirNotre, d.podium_ms ?? 13000)
  })
  onDestroy(() => clearTimeout(attenteNotre))

  function touche(e) {
    if (apercu) return
    if (e.key === 'ArrowRight' || e.key === ' ') agir('suivant')
    if (e.key === 'ArrowLeft') agir('revenir')
  }
</script>

{#snippet reperes()}
  {#if auto?.actif && courant?.phase !== 'public'}
    <!-- 1.9 : les autres étapes passent seules aussi : le temps qui reste, discret -->
    <span role="timer">{enPause ? 'En pause' : `Suite dans ${Math.max(1, Math.ceil((resteMs ?? 0) / 1000))} s`}</span>
  {/if}
  <span class="landscape:hidden">Tourne le téléphone en paysage.</span>
  <span class="geste hidden min-w-0 truncate portrait:hidden">Glisse vers la droite pour sortir</span>
{/snippet}

<svelte:window onresize={mesurer} onkeydown={touche} />
<svelte:document onvisibilitychange={visibilite} />

<div class="fixed inset-0 z-30 bg-background" class:sur-fond={surFond} class:en-volume={((joue && enVolume) || videoJoue) && surFond} class:grand class:serre data-tele-devoilement={tele || 'regie'} style={grand ? `--jury: var(--e-jury, #ff9cc9); --public: var(--e-or,#ffc93c); --coeur: ${COEURS}` : '--jury: #7aa2e3; --public: var(--primary)'}
     ontouchstart={doigtPose} ontouchend={doigtLeve}>
  {#if erreur}
    <div class="grid h-full place-items-center p-6 text-center">
      <div><p role="alert">{erreur}</p>{#if !tele}<Button variant="outline" class="pastille mt-4" onclick={onferme}>Fermer</Button>{/if}</div>
    </div>
  {:else if d}
    {#if enVideo}<VideoDevoilement {soiree} film={d.film} ms={msMusique} onpret={() => (videoJoue = true)} onpanne={() => (videoPanne = true)} />{/if}
    {#if surFond && !jumeaux && !enVolume && !videoJoue}<Fond {d} ms={msMusique} jauge={() => (dernierPas && !compte ? jauge : null)} marches={fini && !vueNotre ? tableau.slice(0, 3).map((l) => l.chanson) : null} leger={tele === 'apercu' || serre} />{/if}
    {#if joue}<Spectacle donnees={vueVolume.donnees} portraits={vueVolume.portraits} quand={vueVolume.quand} scenes={[6, 7, 8, 9, 10, 11]} onpret={() => (enVolume = true)} nom="devoilement" />{/if}
    <!-- Toute la surface avance d'un pas ; les trois commandes discrètes sont posées par-dessus -->
    <BoutonNu class="absolute inset-0 cursor-default" aria-label="Pas suivant" onclick={() => (fini ? null : agir('suivant'))}></BoutonNu>

    {#if dernierPas}
      {#key pas}
        {#if compte}
          <CompteRebours fond={surFond} coeurs={surFond && auto?.musique_ms != null && !auto.pause} debut={compteDebut} duree={COMPTE_MS} onfin={finCompte} />
        {:else}
        <div class:remontee={!grand} class:pleine={grand} class="pointer-events-none relative h-full px-[max(1rem,env(safe-area-inset-left))] pt-12 pb-[max(0.5rem,env(safe-area-inset-bottom))]">
          <DernierVote chansons={d.chansons} totaux={totauxDernier} dernier={courant.chanson} gain={courant.total} coeurs={grand} {donneurs} soireeId={soiree} bind:jauge
                       ordre={d.classement.map((l) => l.chanson)} gagnant={d.classement[0]?.chanson} anime={animerDernier}
                       debut={compteDebut ? compteDebut + COMPTE_MS : 0} finir={finirVote} entreeMs={d.revelation.entree_ms} remonteeMs={d.revelation.remontee_ms} onfini={finRevelation}
                       ondepasse={() => { if (!enMusique()) sons.jouer('depasse') }} />
        </div>
        {/if}
      {/key}
      {#if voile}<div class="voile" aria-hidden="true"></div>{/if}
    {:else if grand && fini}
      <!-- 1.48 : le podium est dessiné dans les cœurs (lib/Fond.svelte) ; ici, les noms posés sur les marches -->
      <div class="fin-soiree pointer-events-none" class:ton-vif={aVif() && !vueNotre}>
        {#if vueNotre}
          <div class="notre" data-trou in:fade={{ duration: 400 }}>
            {#each d.notre_pays as b (b.chanson)}<NotrePays bilan={b} chanson={d.notres.find((c) => c.id === b.chanson)} grand />{/each}
          </div>
        {:else}
          <ol aria-label="Podium">
            {#each tableau.slice(0, 3) as l, k (l.chanson)}
              <li class="marche m{k + 1}" style="left: {MARCHES[k].x * 100}%; bottom: {(1 - MARCHES[k].haut) * 100 + 3.6}%; animation-delay: {MARCHES[k].dans + 0.3}s" data-trou>
                <span class="titre-tele pays" use:tenir>{l.c.pays}</span><span class="points" class:or-tele={k === 0}>{l.total} points</span>
              </li>
            {/each}
          </ol>
        {/if}
        {#if !tele}
          <div class="apres"><Button variant="outline" class="nu-devoilement-bouton-jumeaux pointer-events-auto" onclick={terminer}>Voir les jumeaux de vote</Button></div>
        {/if}
      </div>
    {:else}
    <div data-attente={surFond && pas === 0} class="tableau pointer-events-none relative grid h-full gap-x-8 p-[max(1rem,env(safe-area-inset-top))] landscape:grid-cols-[minmax(0,1.15fr)_minmax(0,1fr)]">
      <div class="panneau min-w-0" data-trou={grand && pas > 0 ? 'droit' : null}>
        {#if (avecJury || !tele) && !grand}
          <!-- 1.42.1 : la légende et le temps qui reste sur une seule ligne (avant : l'un par-dessus l'autre) -->
          <div class="legende mb-1 flex h-4 items-center gap-4 overflow-hidden px-3 text-petit whitespace-nowrap text-muted-foreground" data-ligne-haut>
            {#if avecJury}<span><i class="pastille-jury"></i>Jury</span><span><i class="pastille-public"></i>Public</span>{/if}
            {#if !tele}{@render reperes()}{/if}
          </div>
        {/if}
        <ol class="classement grid content-start overflow-hidden" aria-label="Classement du groupe" style="--h: {hauteurLigne}px">
          {#each tableau as l, i (l.chanson)}
            <li animate:flip={{ duration: 900, easing: cubicInOut }}
                class="rangee {recu.has(l.chanson) ? 'recu recu-' + teinte : i === 0 && pas > 0 ? 'en-tete' : ''}">
              <span class="rang shrink-0 text-right opacity-60">{l.rang ?? i + 1}</span>
              <span class="drapeau shrink-0"><Drapeau pays={l.c.pays} code={l.c.code_pays} seul /></span>
              <span class="min-w-0 flex-1 truncate">{l.c.pays}</span>
              {#if grand}{@const [nj, np] = enCoeurs(l)}<span class="ligne-coeurs" aria-hidden="true"><i style="--n: {nj}; background: var(--jury)"></i><i style="--n: {np}; background: var(--public)"></i></span>{/if}
              <span class="total chiffre shrink-0 text-right" class:fait={faits.has(l.chanson)}><span class="nombre"><Compteur valeur={l.total} retard={recu.has(l.chanson) ? 250 : 0} /></span></span>
              {#if avecJury && !grand}
                <span class="barre" aria-hidden="true">
                  <i style="width: {(l.jury / plus) * 100}%; background: var(--jury)"></i><i style="width: {(l.pub / plus) * 100}%; background: var(--public)"></i>
                </span>
              {/if}
            </li>
          {/each}
        </ol>
      </div>

      <div data-trou={grand && pas > 0 ? '' : null} class="panneau cote-carte grid min-w-0 content-center justify-items-center overflow-hidden pt-14 text-center portrait:hidden">
        {#if pas === 0}
          {#if !enDirect}      <!-- en direct : « Stop voting » couvre tout l'écran (plus bas) -->
          <p style="font-size: 30vh; line-height: 1"><Embleme src={d.images.logo ? `/api/soirees/${soiree}/image/logo?v=${d.images.logo}` : null} plaque={d.images.logo_plaque} /></p>
          <p class="mt-2 text-grand font-light">Le classement de la soirée</p>
          <p class="mt-3 text-muted-foreground">{d.invites.length} classements. Touche l'écran pour commencer.</p>
          {/if}
        {:else if fini && vueNotre}
          <!-- 1.12 : après le podium, « Et notre pays ? » (moyenne du groupe, place aux notes) -->
          <div class="w-full min-w-0" in:fade={{ duration: 400 }}>
            {#each d.notre_pays as b (b.chanson)}
              <NotrePays bilan={b} chanson={d.notres.find((c) => c.id === b.chanson)} grand />
            {/each}
          </div>
          {#if !tele}
          <Button variant="outline" class="nu-devoilement-bouton-jumeaux pointer-events-auto mt-4" onclick={terminer}>Voir les jumeaux de vote</Button>
          <p class="mt-1.5 text-petit text-muted-foreground">{essai ? "Essai : rien n'est enregistré." : 'Termine la soirée et ouvre les résultats sur les téléphones.'}</p>
          {/if}
        {:else if fini}
          {@const podium = tableau.slice(0, 3)}
          <p class="text-intertitre font-light text-muted-foreground">Le podium de la soirée</p>
          <!-- le podium : la deuxième à gauche, la première au milieu et plus haut, la troisième à droite -->
          <ol class="podium mt-1" aria-label="Podium">
            {#each [1, 0, 2] as place}
              {#if podium[place]}
                <li class="marche m{place + 1}" style="order: {[1, 0, 2].indexOf(place)}">
                  <span class="drap"><Drapeau pays={podium[place].c.pays} code={podium[place].c.code_pays} seul /></span>
                  <span class="pays">{podium[place].c.pays}</span>
                  <span class="chiffre points">{podium[place].total}</span>
                  <span class="socle"><span class="chiffre">{place + 1}</span></span>
                </li>
              {/if}
            {/each}
          </ol>
          <p class="mt-1 text-secondaire text-muted-foreground">{podium[0].c.artiste}{podium[0].c.titre ? ', ' + podium[0].c.titre : ''}</p>
          <!-- 1.8 : le bouton des jumeaux sous le podium (avant : en haut à droite) -->
          {#if !tele}
          <Button variant="outline" class="nu-devoilement-bouton-jumeaux pointer-events-auto mt-4" onclick={terminer}>Voir les jumeaux de vote</Button>
          <p class="mt-1.5 text-petit text-muted-foreground">{essai ? "Essai : rien n'est enregistré." : 'Termine la soirée et ouvre les résultats sur les téléphones.'}</p>
          {/if}
        {:else}
          {#key pas}
            {#if courant.phase === 'top'}
              <div class="w-full min-w-0" in:fade={{ duration: 250 }}>
                <p class={grand ? 'titre-tele annonce' : 'text-intertitre font-light'} style={grand ? '' : 'color: var(--jury)'}>{grand ? 'Le jury a parlé' : 'Les points du jury : le top 5'}</p>
                <ol class="top mx-auto mt-3" aria-label="Top 5 du jury">
                  {#each courant.top as t, i (t.chanson)}
                    {@const c = chansons[t.chanson]}
                    <!-- du cinquième au premier, l'un après l'autre -->
                    <li class:premier={i === 0} style="animation-delay: {(courant.top.length - 1 - i) * 0.45}s">
                      <span class="chiffre rang">{i + 1}</span>
                      <span class="shrink-0"><Drapeau pays={c.pays} code={c.code_pays} seul /></span>
                      <span class="min-w-0 flex-1 truncate text-left">{c.pays}</span>
                      <span class="chiffre points">{t.points}</span>
                    </li>
                  {/each}
                </ol>
                {#if !grand}<p class="mt-3 text-secondaire text-muted-foreground">Puis le public, chanson par chanson.</p>{/if}
              </div>
            {:else if grand && courant.phase === 'public'}
              {@const c = chansons[courant.chanson]}
              <!-- 1.48 : le pays, son total, et d'où il vient -->
              <div class="w-full min-w-0 pays-public" class:avec-donneurs={donneurs.length > 0} class:nombreux={donneurs.length > 5} in:fade={{ duration: 200 }}>
                <p class="titre-tele nom-pays" style="--l: {Math.max(8, c.pays.length)}">{c.pays}</p>
                {#if c.artiste || c.titre}<p class="truncate artiste">{c.artiste}{c.titre ? ' – ' + c.titre : ''}</p>{/if}
                <p class="titre-tele nombre"><Compteur valeur={courant.avant + courant.total} depart={courant.avant} retard={450} duree={1000} /></p>
                <p class="addition-tele" aria-label="{courant.avant} points du jury, plus {courant.total} du public">{#if avecJury}<span style="color: var(--jury)">{courant.avant} du jury</span> +{' '}{/if}<span class="or-tele">{courant.total} du public</span></p>
                {#key courant.chanson}<Donneurs gens={donneurs} soireeId={soiree} />{/key}
                {#if auto?.actif && !tele}<p class="artiste" role="timer">{enPause ? 'En pause' : `${avantDernier ? 'Le dernier vote du public' : 'Pays suivant'} dans ${Math.max(1, Math.ceil((resteMs ?? 0) / 1000))} s`}</p>{/if}
              </div>
            {:else if courant.phase}
              {@const c = chansons[courant.chanson]}
              <div class="w-full min-w-0" in:fade={{ duration: 200 }}>
                <p class="text-intertitre font-light" style="color: var(--{courant.phase})">{courant.phase === 'jury' ? 'Les points du jury' : 'Les points du public'}</p>
                <p class="mt-1 truncate font-light tracking-tight" style="font-size: clamp(1.3rem, 7vh, 2.6rem); line-height: 1.15"><Drapeau pays={c.pays} code={c.code_pays} />{c.pays}</p>
                {#if c.artiste || c.titre}<p class="truncate text-secondaire text-muted-foreground">{c.artiste}{c.titre ? ' – ' + c.titre : ''}</p>{/if}
                {#if courant.phase === 'jury'}
                  <p class="chiffre mt-1" style="font-size: 18vh; line-height: 1.05; color: var(--jury)" in:scale={{ start: 0.7, duration: 350 }}>{courant.total}</p>
                  <p class="text-courant text-muted-foreground">{courant.total > 1 ? 'points' : 'point'}</p>
                  {#if courant.lot.length}
                    <p class="mx-auto mt-1 line-clamp-1 max-w-md text-secondaire text-muted-foreground">{[...courant.lot].sort((x, y) => y.points - x.points).map((p) => `${p.points} de ${p.prenom}`).join(', ')}</p>
                  {/if}
                {:else}
                  <!-- les points du public s'ajoutent à ceux du jury : 14 + 9 = 23 -->
                  <p class="addition mt-2" aria-label="{courant.avant} points du jury, plus {courant.total} du public">
                    <span style="color: var(--jury)">{courant.avant}</span><span class="signe">+</span><span class="arrive" style="color: var(--public)">{courant.total}</span>
                  </p>
                  <p class="chiffre" style="font-size: 16vh; line-height: 1.05"><Compteur valeur={courant.avant + courant.total} depart={courant.avant} retard={450} duree={1000} /></p>
                  <p class="text-courant text-muted-foreground">points en tout</p>
                  {#if auto?.actif}
                    <!-- 1.8 : le temps avant le pays suivant -->
                    <div class="temps mx-auto mt-3" role="timer" aria-label={enPause ? 'Défilement en pause' : `Pays suivant dans ${Math.ceil((resteMs ?? 0) / 1000)} secondes`}>
                      <span class="barre-temps"><i style="width: {enPause ? 0 : 100 - ((resteMs ?? 0) / auto.duree) * 100}%"></i></span>
                      <span class="text-secondaire text-muted-foreground">{enPause ? 'En pause' : `${avantDernier ? 'Le dernier vote du public' : 'Pays suivant'} dans ${Math.max(1, Math.ceil((resteMs ?? 0) / 1000))} s`}</span>
                    </div>
                  {/if}
                {/if}
              </div>
            {:else}
            <div in:fade={{ duration: 200 }}>
              <p class="text-titre font-light">{courant.invite.prenom}</p>
              {#if !courant.invite.envoye || courant.invite.notees < d.nbChansons}
                <p class="text-secondaire text-muted-foreground">{courant.invite.notees} chansons sur {d.nbChansons}</p>
              {/if}
              {#if courant.annonce}
                {@const c = chansons[courant.annonce.chanson]}
                <p class="chiffre mt-1 text-primary" style="font-size: 18vh; line-height: 1.05" in:scale={{ start: 0.7, duration: 350 }}>{courant.annonce.points}</p>
                <p class="text-intertitre text-muted-foreground">{courant.annonce.points === 12 ? 'Douze points' : 'points'}</p>
                <p class="mt-1 max-w-full truncate font-light tracking-tight" style="font-size: clamp(1.3rem, 7vh, 2.6rem); line-height: 1.15"><Drapeau pays={c.pays} code={c.code_pays} />{c.pays}</p>
                <p class="text-courant text-muted-foreground">noté {note(courant.annonce.note)} sur 20</p>
                {#if courant.annonce.commentaire}<p class="mx-auto mt-1 line-clamp-2 max-w-md text-intertitre">« {courant.annonce.commentaire} »</p>{/if}
              {:else}
                <p class="mt-6 text-grand text-muted-foreground">Ses points de 1 à 7</p>
              {/if}
            </div>
            {/if}
          {/key}
        {/if}
      </div>
    </div>

    {/if}

    {#if pas === 0 && enDirect && preparation}
      <div class="pointer-events-none absolute inset-0 z-40" data-preparation out:fade={{ duration: 250 }}>{#if !avant.visible}<Chant leger={tele === 'apercu' || serre} />{/if}</div>
    {:else if pas === 0 && enDirect}
      <StopVote fond={surFond} ecoule={auto?.ecoule_ms ?? 0} jury={avecJury} />
    {/if}

    {#if fini && !grand}
      <div class="cotillons" aria-hidden="true">
        {#each cotillons as k}
          <i style="left: {k.gauche}%; width: {k.largeur}px; height: {k.rond ? k.largeur : k.largeur * 1.8}px; background: {k.couleur}; border-radius: {k.rond ? '50%' : '1px'}; animation-duration: {k.duree}s; animation-delay: {k.retard}s; --tourne: {k.tourne}deg"></i>
        {/each}
      </div>
    {/if}

    {#if !tele}
    <div class="commandes absolute inset-x-0 top-[max(0.5rem,env(safe-area-inset-top))] z-50 flex items-start justify-end gap-2 px-4 text-petit">
      <!-- sur « Stop voting » et la révélation, pas de tableau : les repères sont ici, à gauche des boutons -->
      {#if (pas === 0 && enDirect) || dernierPas}<div class="mr-auto flex items-center gap-4 self-center text-muted-foreground">{@render reperes()}</div>{/if}
      {#if pas > 0}<Button variant="outline" class="nu-devoilement-commande" onclick={() => agir('revenir')}>Revenir</Button>{/if}
      {#if auto?.actif}<Button variant="outline" class="nu-devoilement-commande" onclick={() => agir(enPause ? 'reprendre' : 'pause')}>{enPause ? 'Reprendre' : 'Pause'}</Button>{/if}
      {#if !fini}<Button variant="outline" class="nu-devoilement-commande" onclick={() => agir('aller', { pas: fin })}>Tout afficher</Button>{/if}
      {#if !fini}<Button variant="outline" class="nu-devoilement-commande" onclick={onferme}>Fermer</Button>{/if}
      <BoutonSon />
    </div>
    {/if}
  {/if}
</div>
{#if jumeaux}<EcranJumeaux {soiree} {onferme} {tele} {essai} debout={vientDeFinir ? 10 : 0} />{/if}

<style>
  /* 1.59 : la scène en volume dit tout : l'écran habituel reste monté dessous (il tient les sons et les temps), sans se voir */
  .en-volume > :global(:not([data-spectacle], [data-video-devoilement])) { visibility: hidden; }
  /* 1.43 : sur le fond animé, des panneaux sombres ; 10 % libres à gauche, 5 % en haut et en bas, davantage autour de la carte */
  .sur-fond .panneau, .sur-fond .remontee { border-radius: 1.6vh; background: rgba(10, 8, 12, 0.84); }
  .sur-fond .rangee:not(.recu, .en-tete) { background: transparent; }
  .sur-fond .rangee.en-tete { background: color-mix(in oklab, var(--foreground) 10%, transparent); }
  @media (orientation: landscape) {
    .sur-fond .tableau { padding: 4.6vh 6.5vw 4.6vh max(10vw, env(safe-area-inset-left)); gap: 1.4vw; grid-template-columns: minmax(0, 1.3fr) minmax(0, 1fr); }
    .sur-fond .tableau .panneau { align-self: center; padding: 0.8vh 0.7vw; }
    .sur-fond .tableau .cote-carte { align-self: center; min-height: 52vh; max-height: 84vh; padding: 3vh 1.6vw; }
    .sur-fond:not(.serre) .podium .marche { width: 9.4vw; }
    .sur-fond .remontee { position: absolute; inset: 7.5vh 13vw 5.5vh; height: auto; padding: 0.6vh 1vw; }
  }
  @media (orientation: portrait) {
    .sur-fond .tableau { padding: max(4vh, env(safe-area-inset-top)) 5vw 4vh; }
    .sur-fond .remontee { position: absolute; inset: max(4rem, 7vh) 4vw 5vh; height: auto; padding: 0.5rem 0.2rem; }
  }
  .sur-fond .tableau[data-attente='true'] { visibility: hidden; }                /* rien derrière « Stop voting » */
  /* la régie d'un téléphone (`serre`) : ses boutons sont posés en haut, la carte et la remontée passent dessous. Sur un PC, la
     régie et l'essai gardent les marges de la télé (1.43.1) : c'est leur image qui est recopiée, et les lampes en dépendent. */
  .sur-fond[data-tele-devoilement='regie'] .remontee { top: max(3.9rem, 7.5vh); }
  .sur-fond.serre .remontee { left: max(1rem, env(safe-area-inset-left)); right: 1rem; }
  @media (orientation: landscape) {
    .sur-fond.serre .tableau { padding: 0.7rem 1rem 0.7rem max(1rem, env(safe-area-inset-left)); gap: 0.8rem; grid-template-columns: minmax(0, 1.15fr) minmax(0, 1fr); }
    .sur-fond.serre .tableau .panneau { align-self: stretch; }
    .sur-fond.serre .tableau .cote-carte { align-self: end; max-height: calc(100vh - 5rem); min-height: calc(100vh - 5rem); }
  }
  @media (orientation: portrait) { .sur-fond.serre .tableau { padding-top: 4.2rem; } }
  .sur-fond .commandes > div { color: #fff; text-shadow: 0 0 0.4rem #000, 0 0 0.2rem #000; }
  /* 1.48 : la télé, tout en cœurs : pas de panneau, les cœurs s'écartent (lib/Trame.svelte) */
  .grand { --t: 0.56; --tmax: 2rem; }
  .grand .panneau { background: none; border-radius: 0; }
  .grand .pleine { position: absolute; inset: 0; padding: 0; }
  @media (orientation: landscape) {
    .grand .tableau { height: 100%; padding: 4.6vh 7vw 4.6vh 10vw; gap: 4vw; grid-template-columns: minmax(0, 1.4fr) minmax(0, 1fr); }
    .grand .tableau .panneau { padding: 0; }
    .grand .tableau .cote-carte { min-height: 0; max-height: none; padding: 1vh 0; overflow: visible; }
  }
  .grand .rangee { gap: 0.8vw; background: transparent; padding: 0 0.8vw; box-shadow: none; transition: background-color 0.3s, color 0.3s; }
  .grand .rangee.recu-jury { background: transparent; box-shadow: none; }
  .grand .rangee.en-tete { background: transparent; }
  .grand .rangee > span:nth-child(3) { flex: 0 0 11vw; }
  .grand .rangee.recu-public { background: var(--e-texte,#fffaf2); color: var(--e-encre-recu, #1a1210); font-weight: 650; box-shadow: none; }
  .grand .rangee.recu-public .ligne-coeurs i { filter: brightness(0.82) saturate(1.3); }
  .grand .rangee .total.fait .nombre { min-width: 0; height: auto; padding: 0; background: none; color: inherit; font-size: 1em; }
  .ligne-coeurs { display: flex; min-width: 0; flex: 1; height: calc(var(--h) * 0.4); }
  .ligne-coeurs i { --l: calc(100% / 24); display: block; flex: none; width: calc(var(--n) * var(--l)); height: 100%; transition: width 0.9s cubic-bezier(0.2, 0.8, 0.2, 1);
    -webkit-mask: var(--coeur) 0 50% / auto 100% repeat-x; mask: var(--coeur) 0 50% / auto 100% repeat-x; -webkit-mask-repeat: round; mask-repeat: round; }
  .annonce { font-size: min(9.4vh, 5.2vw); }
  .grand .top { max-width: 26vw; margin-top: 2vh; }
  .grand .top li, .grand .top li.premier { background: none; box-shadow: none; font-size: clamp(1rem, 4.2vh, 2.6rem); padding: 0.2vh 0; }
  .grand .top .points, .grand .top li.premier .points { color: var(--jury); }
  .nom-pays { white-space: nowrap; font-size: min(12vh, calc(58vw / var(--l))); }
  .artiste { font-size: clamp(0.85rem, 2.8vh, 1.7rem); color: var(--e-doux,#e4d8d1); }
  .pays-public .nombre { font-size: 29vh; line-height: 1.08; font-variant-numeric: tabular-nums; }
  .pays-public.avec-donneurs .nombre { font-size: 22vh; line-height: 1; }
  .pays-public.nombreux .nombre { font-size: 18vh; }
  .addition-tele { font-size: clamp(0.95rem, 3.6vh, 2.3rem); }
  .fin-soiree { position: absolute; inset: 0; }
  /* 1.67 : « Et notre pays ? » est posé sur le drapeau du vainqueur, pas sur un fond vif : textes clairs */
  .fin-soiree .notre { color: var(--e-texte, #fffaf2); position: absolute; left: 50%; top: 50%; width: 60vw; transform: translate(-50%, -50%); text-align: center; }
  .fin-soiree .marche { position: absolute; display: grid; width: 23vw; min-width: 0; margin-left: -11.5vw; justify-items: center; text-align: center; animation-duration: 0.5s; }
  .fin-soiree .marche .pays { display: block; width: 100%; margin: 0; font-size: min(7.4vh, 4vw); line-height: 1.15; }
  .fin-soiree .marche.m1 .pays { font-size: min(9.4vh, 5vw); }
  .fin-soiree .marche .points { color: var(--e-texte,#fffaf2); font-size: clamp(0.9rem, 4vh, 2.6rem); }
  .fin-soiree .marche .points.or-tele { color: var(--e-or,#ffc93c); }
  .apres { position: absolute; left: 0; right: 0; bottom: 2vh; text-align: center; }
  /* La hauteur d'une ligne (--h) dépend du nombre de chansons et de la hauteur de l'écran ; le texte suit. */
  .classement { gap: min(4px, calc(var(--h) * 0.08)); }
  .rangee { position: relative; display: flex; height: var(--h); align-items: center; gap: calc(var(--h) * 0.25); overflow: hidden;
    border-radius: min(0.5rem, calc(var(--h) * 0.2)); padding: 0 min(0.75rem, calc(var(--h) * 0.3)); font-size: clamp(5px, calc(var(--h) * var(--t, 0.44)), var(--tmax, 1.25rem)); background: var(--background);
    transition: background-color 0.5s, box-shadow 0.5s; }
  .rangee.en-tete { background: var(--card); }
  .rangee.recu { z-index: 1; }
  .rangee.recu-jury { background: color-mix(in oklab, var(--jury) 30%, var(--background)); box-shadow: inset 4px 0 0 var(--jury); }
  .rangee.recu-public { background: color-mix(in oklab, var(--public) 30%, var(--background)); box-shadow: inset 4px 0 0 var(--public); }
  .rangee .rang { width: 1.4em; font-size: 0.75em; }
  .rangee .drapeau { font-size: 1.15em; line-height: 1; }
  .rangee .total { width: 2.6em; font-size: 1.25em; }
  /* 1.14 : total d'un pays déjà passé : chiffre blanc dans un rond rose (couleur du public) */
  .rangee .total.fait { display: flex; justify-content: flex-end; }
  .rangee .total.fait .nombre { display: inline-grid; min-width: calc(var(--h) * 0.82); height: calc(var(--h) * 0.82); place-items: center;
    border-radius: 999px; padding: 0 0.3em; background: var(--public); color: #fff; font-size: 0.85em; }
  @media (pointer: coarse) { .geste { display: block; } }
  .barre { position: absolute; left: 0.75rem; right: 0.75rem; bottom: 0; display: flex; height: 3px; overflow: hidden; border-radius: 2px; opacity: 0.9; }
  .barre i { display: block; height: 100%; transition: width 0.9s cubic-bezier(0.2, 0.8, 0.2, 1); }
  .legende i { display: inline-block; width: 0.6rem; height: 0.6rem; margin-right: 0.35rem; border-radius: 999px; vertical-align: -1px; }
  .pastille-jury { background: var(--jury); }
  .pastille-public { background: var(--public); }
  .addition { display: flex; align-items: baseline; justify-content: center; gap: 0.6rem; font-size: 7vh; font-weight: 300; line-height: 1; font-variant-numeric: tabular-nums; }
  .addition .signe { color: var(--muted-foreground); }
  .addition .arrive { animation: arriver 0.5s cubic-bezier(0.2, 0.8, 0.2, 1) 0.15s both; }
  @keyframes arriver { from { opacity: 0; transform: translateY(-2vh) scale(1.3); } to { opacity: 1; transform: none; } }

  .top { display: grid; max-width: 26rem; gap: 0.4rem; }
  .top li { display: flex; align-items: center; gap: 0.7rem; border-radius: 0.6rem; padding: 0.35rem 0.8rem; font-size: clamp(1rem, 4.6vh, 1.6rem);
    background: color-mix(in oklab, var(--jury) 14%, var(--background)); animation: entrer-top 0.55s cubic-bezier(0.2, 0.8, 0.2, 1) both; }
  .top li.premier { background: color-mix(in oklab, var(--jury) 38%, var(--background)); box-shadow: inset 4px 0 0 var(--jury); }
  .top .rang { width: 1.4rem; text-align: right; color: var(--muted-foreground); }
  .top .points { color: var(--jury); }
  .top li.premier .points { color: #fff; }
  @keyframes entrer-top { from { opacity: 0; transform: translateX(3rem); } to { opacity: 1; transform: none; } }

  :global(.nu-devoilement-commande) { min-height: 2.75rem; border-radius: 999px; border: 1px solid var(--border); background: var(--background); padding: 0 1rem; color: var(--muted-foreground); }
  /* 1.42.1 : sur un téléphone en paysage, commandes plus étroites : elles tiennent au-dessus de la colonne de droite */
  @media (max-height: 500px) and (orientation: landscape) { :global(.nu-devoilement-commande.nu-devoilement-commande) { padding: 0 0.55rem; } .commandes { gap: 0.3rem; } }
  :global(.nu-devoilement-commande.plein) { background: var(--primary); color: var(--primary-foreground); border-color: var(--primary); }
  :global(.nu-devoilement-bouton-jumeaux) { min-height: 3.2rem; border-radius: 999px; background: var(--primary); color: var(--primary-foreground); padding: 0 1.8rem;
    font-size: clamp(1rem, 3.4vh, 1.3rem); font-weight: 600; }
  :global(.nu-devoilement-bouton-jumeaux):focus-visible { outline: 3px solid var(--foreground); outline-offset: 3px; }
  .temps { display: grid; width: min(22rem, 90%); gap: 0.4rem; justify-items: center; }
  .barre-temps { display: block; width: 100%; height: 6px; overflow: hidden; border-radius: 3px; background: var(--muted); }
  .barre-temps i { display: block; height: 100%; background: var(--public); transition: width 0.1s linear; }

  .podium { display: flex; align-items: flex-end; justify-content: center; gap: 1.2vw; }
  .marche { display: flex; width: 11vw; min-width: 4.5rem; flex-direction: column; align-items: center; animation: monter 0.7s cubic-bezier(0.2, 0.8, 0.2, 1) both; }
  .marche .drap { font-size: 7vh; line-height: 1.1; }
  .marche .pays { margin-top: 0.2rem; max-width: 100%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: clamp(0.85rem, 3.8vh, 1.4rem); line-height: 1.2; }
  .marche .points { font-size: 5vh; line-height: 1.1; color: var(--primary); }
  .marche .socle { display: grid; width: 100%; place-items: start center; border-radius: 0.5rem 0.5rem 0 0; background: var(--card); border: 1px solid var(--border); border-bottom: 0; padding-top: 0.3vh; font-size: 3.6vh; line-height: 1.2; color: var(--muted-foreground); }
  .m1 .socle { height: 15vh; background: var(--primary); color: var(--primary-foreground); border-color: var(--primary); }
  .m2 .socle { height: 10vh; }
  .m3 .socle { height: 6vh; }
  .m3 { animation-delay: 0.15s; } .m2 { animation-delay: 0.45s; } .m1 { animation-delay: 0.8s; }
  @keyframes monter { from { opacity: 0; transform: translateY(8vh); } to { opacity: 1; transform: none; } }

  /* 1.11.0 : après le 0, un voile blanc à 50 % au plus, une fois */
  .voile { pointer-events: none; position: fixed; inset: 0; z-index: 46; background: #fff; opacity: 0; animation: voile 0.6s ease-out both; }
  @keyframes voile { 0% { opacity: 0; } 25% { opacity: 0.5; } 100% { opacity: 0; } }
  .cotillons { pointer-events: none; position: absolute; inset: 0; overflow: hidden; }
  .cotillons i { position: absolute; top: -4vh; opacity: 0; animation: tomber linear infinite; }
  @keyframes tomber {
    0% { opacity: 1; transform: translateY(0) rotate(var(--tourne)); }
    100% { opacity: 1; transform: translateY(108vh) rotate(calc(var(--tourne) + 540deg)); }
  }
  @media (prefers-reduced-motion: reduce) {
    .cotillons { display: none; }
    .marche, .addition .arrive, .top li { animation: none; }
  }
</style>
