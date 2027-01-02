<script>
  // 1.69.1, refait en 1.82 (Habillage › Les décors) : un décor ouvert, et tout ce qui en dépend : « Voir animé », l'arrivée d'un invité (une par
  // habillage), ses films du mode d'emploi, et les trois essais (arrivée, ouverture, dévoilement) joués avec lui, quel que soit celui des soirées.
  import { tick } from 'svelte'
  import { api } from '../api.js'
  import { adopter, suivreServeur } from '../habillage.js'
  import { poserDouze } from '../douze.svelte.js'
  import { arriveeDe, genreDe } from '../arrivees/temps.js'
  import { CARTES, DECOR } from '../arrivees/cartes.js'
  import { etat as volume } from '../spectacles/direct.svelte.js'
  import * as sons from '../sons.js'
  import * as generique from '../generique.js'
  import Arrivee from '../Arrivee.svelte'
  import ArriveeSpectacle from '../ArriveeSpectacle.svelte'
  import OuvertureSoiree from '../OuvertureSoiree.svelte'
  import Sachet from '../Sachet.svelte'
  import VisiteHabillage from '../VisiteHabillage.svelte'
  import Devoilement from '../../pages/Devoilement.svelte'
  import BoutonMaintenu from '../components/BoutonMaintenu.svelte'
  import { Button } from '../components/ui/button/index.js'
  import BoutonFichier from './BoutonFichier.svelte'
  import Vignette from './Vignette.svelte'
  import { FILMS, decrit, deposer } from './deposer.js'
  import { carte, situer } from './moments.js'
  // `h` : l'habillage ouvert ; `reglages` : ceux du serveur ; `soirees` : toutes (GET /api/soirees) ; `hymneManque` : pas de fichier d'hymne
  let { h, lieux = [], reglages = {}, charges = false, soirees = [], lireSoirees = () => {}, hymneManque = false, terreEnChoix = false, onenregistre = () => {}, onsupprimer = () => {} } = $props()

  const id = $derived(h.id)
  const place = $derived(situer(h, lieux)), titre = $derived(place.vue?.nom || h.nom), lieu = $derived(place.lieu && place.vue?.nom ? [place.lieu.ville, place.lieu.annee].filter(Boolean).join(' ') : '')
  const aVenir = $derived(soirees.filter((x) => ['brouillon', 'ouverte'].includes(x.etat)))
  const finies = $derived(soirees.filter((x) => ['devoilee', 'archivee'].includes(x.etat)))
  const scene = $derived(!!h.donnees?.decor?.scene)
  let anime = $state(false), erreur = $state('')

  // l'arrivée : un choix gardé par habillage ; un brouillon tant qu'on n'a pas enregistré
  let brouillons = $state({}), enCours = $state(false), message = $state('')
  const choix = $derived([...(scene ? [DECOR] : []), ...CARTES])
  const gardee = $derived(arriveeDe(reglages, id, scene)), arrivee = $derived(brouillons[id] ?? gardee)
  async function enregistrer() {
    enCours = true; message = ''
    try { onenregistre(await api.put('/api/reglages', { arrivees: { [id]: arrivee } })); delete brouillons[id]; message = 'Enregistré.' }
    catch (x) { message = x.message } finally { enCours = false }
  }

  // les films du mode d'emploi dans ce décor, un par émission (GET /api/emissions?habillage=)
  let films = $state.raw([]), envoi = $state(null), ditFilm = $state('')
  async function lireFilms() {
    const moi = id
    try {
      const r = (await api.get(`/api/emissions?habillage=${encodeURIComponent(moi)}`)).emissions
      if (moi === id) films = r.filter((e) => e.cle !== 'repli').map((e) => ({ cle: e.cle, emission: e.emission, nom: e.nom, film: e.elements.find((x) => x.cle === 'mode_emploi').film }))
    } catch (x) { erreur = x.message }
  }
  $effect(() => { id; films = []; anime = false; message = ''; ditFilm = ''; erreur = ''; lireFilms() })
  async function deposerFilm(f, fichier) {
    ditFilm = ''; envoi = { cle: f.cle, part: 0 }
    try { await deposer({ video: f.film.place }, fichier, (part) => { envoi = { cle: f.cle, part } }); ditFilm = `« ${fichier.name} » est déposé pour ${f.nom}.`; await lireFilms() } catch (x) { ditFilm = x.message } finally { envoi = null }
  }

  // les essais : l'écran prend l'habillage choisi, puis rend Cœurs à la page
  const prendre = () => { adopter(id, h?.donnees ?? null); volume.panne = '' }
  const rendre = () => { adopter('', null); poserDouze(null) }
  let essai = $state(0), jury = $state(true), panne = $state(false)
  const logoDe = $derived(aVenir.find((x) => x.images?.logo))
  let reperes = $state.raw(null)           // 1.76 : le calage du sachet de repli (ses essais jouent le repli)
  async function essayerArrivee() { jury = !jury; panne = false; reperes = await sons.lireReperesSachet(); prendre(); await tick(); essai++ }
  function finArrivee() { essai = 0; rendre() }
  const invite = $derived([{ id: 'essai', prenom: 'Camille', jury, portrait: null }])

  let soireeOuverture = $state(0), ouverture = $state(null), dit = $state('')
  async function essayerOuverture() {
    dit = ''
    if (hymneManque) { dit = "Pas d'ouverture sans l'hymne : dépose le son « Hymne d'ouverture » (Habillage, Le déroulé)."; return }
    generique.amorcer()
    try { const d = await api.get(`/api/ouverture/essai?soiree_id=${soireeOuverture}&habillage=${encodeURIComponent(id)}`); volume.panne = ''; suivreServeur(d.habillage); poserDouze(d.douze); ouverture = d } catch (x) { dit = x.message }
  }
  function finOuverture() {
    const d = ouverture, places = d.groupes.reduce((n, g) => n + g.invites.length, 0)
    dit = `${d.pays.length} pays, ${d.invites.length} invité(s) : ${places} placé(s) sur ${d.groupes.length} lieu(x), ${d.sans_lieu.length} posé(s) chez nous` +
      (d.chez_moi ? '.' : ' ; « Ma fiche » de carnet sans point : arrivée au centre de notre pays.')
    ouverture = null; rendre()
  }

  let finie = $state(0), devoilement = $state(0), attente = $state(false), lumieres = $state(false), ditDev = $state('')
  $effect(() => { if (!finies.some((x) => x.id === finie)) finie = finies[0]?.id ?? 0 })
  async function essayerDevoilement(ev) {
    ev.currentTarget.blur()             // sinon la barre d'espace (« Suivant ») relancerait l'essai
    ditDev = ''; attente = true
    try {
      await sons.preparerMusique(finies.find((x) => x.id === finie)?.emission)
      await api.post(`/api/devoilement/essai/${finie}`, { lumieres, habillage: id })
      prendre()                         // avant l'écran : il choisit ses scènes à l'ouverture
      devoilement = finie
    } catch (x) { ditDev = x.message } finally { attente = false }
  }
</script>

<div class="grid content-start gap-4 rounded-2xl border bg-card p-4" data-par-habillage={id || 'coeurs'}>
  {#if anime}<VisiteHabillage habillage={h} />
  {:else}<Vignette src={carte(h, lieux)} habillage={h} />{/if}
  <div>
    <h2 class="text-intertitre font-semibold">{titre}</h2>
    {#if lieu}<p class="text-secondaire text-muted-foreground">{lieu}</p>{/if}
    <p class="mt-1 text-secondaire text-muted-foreground">{place.vue?.resume || h.description}</p>
    {#if h.ia}<p class="text-petit text-muted-foreground" data-ia>Fait par {h.ia}.</p>{/if}
    {#if h.essai}<p class="text-petit text-muted-foreground">À l'essai.</p>{/if}
    {#if h.soirees?.length}<p class="mt-1 text-petit text-muted-foreground" data-soirees-du-decor>Choisi pour {h.soirees.map((x) => x.nom).join(', ')}.</p>{/if}
  </div>
  <div class="flex flex-wrap gap-2">
    <Button onclick={() => (anime = !anime)} aria-expanded={anime} aria-label={`${anime ? 'Arrêter' : 'Voir animé'} : ${titre}`} data-voir-anime>{anime ? 'Arrêter' : 'Voir animé'}</Button>
    {#if h.groupe === 'perso'}<BoutonMaintenu forme="bouton" nom="Supprimer" disabled={h.prise} onconfirme={() => onsupprimer(h)} />{/if}
  </div>
  {#if h.groupe === 'perso' && h.prise}<p class="text-petit text-muted-foreground">Une soirée à venir s'en sert : il ne se supprime pas.</p>{/if}
  {#if erreur}<p class="text-secondaire" role="alert">{erreur}</p>{/if}

  <div class="grid gap-2 border-t pt-4" role="group" aria-label="Arrivée des invités">
    <label class="grid gap-1"><span class="font-medium">Arrivée d'un invité</span>
      <select class="saisie w-full min-w-0" value={arrivee} disabled={!charges} onchange={(e) => { message = ''; brouillons[id] = e.currentTarget.value }} data-carte-arrivee>
        {#each choix as x (x.cle)}<option value={x.cle}>{x.nom}</option>{/each}
      </select></label>
    <p class="text-petit text-muted-foreground">{choix.find((x) => x.cle === arrivee)?.aide} Si l'ordinateur ne suit pas, le sachet prend la suite.</p>
    <div class="flex flex-wrap items-center gap-2">
      <Button onclick={enregistrer} disabled={!charges || enCours} attente={enCours || arrivee === gardee} data-enregistrer-bloc="arrivee">Enregistrer</Button>
      <Button variant="outline" onclick={essayerArrivee}>Essayer l'arrivée</Button>
      {#if message}<span class="text-secondaire text-muted-foreground" role="status">{message}</span>{/if}
    </div>
  </div>

  <div class="grid gap-2 border-t pt-4" role="group" aria-label="Mode d'emploi dans ce décor">
    <h3 class="font-medium">Mode d'emploi dans ce décor</h3>
    {#if !id}<p class="text-secondaire text-muted-foreground">Cœurs est le décor de tes vidéos : elles servent aussi de secours aux autres.</p>
    {:else if films.length && !films[0].film}<p class="text-secondaire text-muted-foreground">Pas de version graphique pour cette ville : la vidéo en cœurs y passe toujours.</p>
    {:else}
      <ul class="grid gap-2">
        {#each films as f (f.cle)}
          <li class="flex flex-wrap items-center gap-2" data-film={f.cle} data-etat={f.film.fichier ? 'la' : 'manque'}>
            <span class="min-w-0 flex-1 basis-32 text-secondaire">{f.nom}<span class="block text-petit break-words {f.film.fichier ? 'text-muted-foreground' : 'text-relancer'}">{f.film.fichier ? decrit(f.film.fichier) : 'Pas de film : les cœurs passent'}</span></span>
            <BoutonFichier nom={f.film.fichier ? 'Remplacer' : 'Déposer'} aide={`${f.film.fichier ? 'Remplacer' : 'Déposer'} le film : ${f.nom}`} remplace={f.film.fichier?.titre ?? ''} accept={FILMS} part={envoi?.cle === f.cle ? envoi.part : null} occupe={!!envoi} onfichier={(x) => deposerFilm(f, x)} data-deposer-film={f.film.place} />
          </li>
        {/each}
      </ul>
      {#if ['volume', 'photo'].includes(place.mode)}<p class="text-petit text-muted-foreground">Le même film sert à la version graphique, à la 3D et à la photo de cette édition.</p>{/if}
    {/if}
    {#if ditFilm}<p class="text-secondaire text-muted-foreground" role="status" data-dit-film>{ditFilm}</p>{/if}
  </div>

  <div class="grid gap-2 border-t pt-4" role="group" aria-label="Essayer l'ouverture">
    <h3 class="font-medium">Essayer l'ouverture</h3>
    <select class="saisie w-full min-w-0" bind:value={soireeOuverture} aria-label="Soirée de l'essai" onfocus={lireSoirees}>
      <option value={0}>Invités et lieux inventés</option>
      {#each aVenir as x (x.id)}<option value={x.id}>{x.nom}</option>{/each}
    </select>
    <div><Button variant="outline" onclick={essayerOuverture} data-essayer-ouverture>Essayer l'ouverture</Button></div>
    <p class="text-petit text-muted-foreground">{terreEnChoix ? 'Avec une soirée : ses vrais invités et leurs lieux, pour vérifier les zooms.' : "Avec une soirée : ses vrais pays, invités et photos."} Rien n'est enregistré.</p>
    {#if dit}<p class="text-secondaire text-muted-foreground" role="status">{dit}</p>{/if}
  </div>

  <div class="grid gap-2 border-t pt-4" role="group" aria-label="Essayer le dévoilement">
    <h3 class="font-medium">Essayer le dévoilement</h3>
    {#if finies.length}
      <select class="saisie w-full min-w-0" bind:value={finie} aria-label="Soirée finie à rejouer" onfocus={lireSoirees}>
        {#each finies as x (x.id)}<option value={x.id}>{x.nom}</option>{/each}
      </select>
      <label class="flex min-h-11 items-center gap-2 text-secondaire" data-essai-lumieres><input type="checkbox" bind:checked={lumieres} disabled={attente} /> Avec les lumières du salon</label>
      <div><Button variant="outline" disabled={attente} onclick={essayerDevoilement} data-essayer-devoilement>{attente ? 'Préparation…' : 'Essayer le dévoilement'}</Button></div>
      <p class="text-petit text-muted-foreground">Comme en direct, sur cet appareil, avec les vrais votes de la soirée. Ni la télé, ni les téléphones ne bougent ; le salon revient comme avant à la fin.</p>
    {:else}
      <p class="text-secondaire text-muted-foreground">Possible dès qu'une soirée a été dévoilée.</p>
    {/if}
    {#if ditDev}<p class="text-secondaire text-destructive" role="alert">{ditDev}</p>{/if}
  </div>
</div>

{#if devoilement}
  <Devoilement soiree={devoilement} essai onferme={() => { devoilement = 0; rendre() }} />
{/if}
{#if ouverture}
  <OuvertureSoiree donnees={ouverture} essai onfini={finOuverture} />
{/if}
{#if essai}
  {#key essai}
    {#if genreDe(arrivee, essai) && !panne}<ArriveeSpectacle genre={genreDe(arrivee, essai)} cartes={invite} forcerSon onfini={finArrivee} onpanne={() => (panne = true)} />
    {:else if arrivee === 'decor' && !volume.panne}<Arrivee cartes={invite} {reperes} onfini={finArrivee} />
    {:else}<Sachet modele={genreDe(arrivee) || arrivee === 'decor' ? 'photo' : arrivee} cartes={invite} forcerSon {reperes}
      logo={logoDe ? `/api/soirees/${logoDe.id}/image/logo?v=${logoDe.images.logo}` : null} plaque={logoDe?.images.logo_plaque || ''} onfini={finArrivee} />{/if}
  {/key}
{/if}
