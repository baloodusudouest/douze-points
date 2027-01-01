<script>
  // 1.69.1 (demande du propriétaire du 29/12/2026) : Réglages › « Par habillage ». On choisit un habillage, puis tout ce qui en dépend :
  // l'arrivée d'un invité (une par habillage : son arche, un sachet…), et les trois essais (arrivée, ouverture, dévoilement) joués avec
  // lui, quel que soit celui des soirées. Ce qui vaut pour tous est au-dessus, dans la page.
  import { pave } from '$lib/pave.svelte.js'
  import { tick } from 'svelte'
  import { api } from './api.js'
  import { adopter, suivreServeur } from './habillage.js'
  import { poserDouze } from './douze.svelte.js'
  import { arriveeDe, genreDe } from './arrivees/temps.js'
  import { etat as volume } from './spectacles/direct.svelte.js'
  import * as sons from './sons.js'
  import * as generique from './generique.js'
  import ApercuHabillage from './ApercuHabillage.svelte'
  import Arrivee from './Arrivee.svelte'
  import ArriveeSpectacle from './ArriveeSpectacle.svelte'
  import OuvertureSoiree from './OuvertureSoiree.svelte'
  import Sachet from './Sachet.svelte'
  import Devoilement from '../pages/Devoilement.svelte'
  import { Button } from './components/ui/button/index.js'
  // `reglages` : ceux du serveur ; `soirees` : toutes (GET /api/soirees) ; `lireSoirees()` les relit ; `hymneManque` : pas de fichier
  let { reglages = {}, charges = false, soirees = [], lireSoirees = () => {}, hymneManque = false, terreEnChoix = false, onenregistre = () => {} } = $props()

  const DECOR = { cle: 'decor', nom: "L'arrivée de l'habillage", aide: "Sa mise en scène à lui (l'arche du Lot-et-Garonne, la gare de Malmö…)." }
  const CARTES = [
    { cle: 'coffre', nom: 'Le Coffre', aide: "Les anneaux d'une porte de coffre tournent et se verrouillent un à un sur son visage. 12 secondes." },
    { cle: 'coulee', nom: 'La Coulée', aide: "Une rivière de métal, un moule qui se fend, et sa photo dans une plaque d'or ou d'argent. 13 secondes." },
    { cle: 'alterne', nom: 'Le Coffre et La Coulée', aide: "Une arrivée sur deux." },
    { cle: 'photo', nom: 'Sachet : découpée dans la photo', aide: 'La photo remplit la carte ; une lumière y découpe un cœur, qui rejoint les autres.' },
    { cle: 'collection', nom: 'Sachet : carte de collection', aide: "La photo est dans un cœur prédécoupé, sur une carte aux couleurs de l'invité ; il bat, puis saute." },
    { cle: 'coeur', nom: 'Sachet : le cœur seul', aide: 'Un grand cœur sort du sachet, le prénom dessous.' },
    { cle: 'metal', nom: 'Sachet : argent et or', aide: "L'ancienne carte : or pour le jury, argent pour le public. Elle vole en entier." },
  ]
  let tous = $state.raw([]), touche = $state(false), id = $state(''), erreur = $state('')
  const lire = () => api.get('/api/habillages?donnees=1').then((r) => { tous = r.habillages }).catch((x) => (erreur = x.message))
  lire()
  const aVenir = $derived(soirees.filter((x) => ['brouillon', 'ouverte'].includes(x.etat)))
  const finies = $derived(soirees.filter((x) => ['devoilee', 'archivee'].includes(x.etat)))
  // au départ : l'habillage de la prochaine soirée
  $effect(() => { if (!touche && aVenir.length) id = aVenir[0].habillage?.id ?? '' })
  const h = $derived(tous.find((x) => x.id === id) ?? tous[0] ?? null)
  const scene = $derived(!!h?.donnees?.decor?.scene)
  const GROUPES = [['Thèmes personnels', ['coeurs', 'themes']], ["Éditions de l'Eurovision", ['editions']], ['Les tiens', ['perso']]]
  const servi = $derived(aVenir.filter((x) => (x.habillage?.id ?? '') === id).map((x) => x.nom))

  // l'arrivée : un choix gardé par habillage ; un brouillon tant qu'on n'a pas enregistré
  let brouillons = $state({}), enCours = $state(false), message = $state('')
  const choix = $derived([...(scene ? [DECOR] : []), ...CARTES])
  const arrivee = $derived(brouillons[id] ?? arriveeDe(reglages, id, scene))
  async function enregistrer() {
    enCours = true; message = ''
    try { onenregistre(await api.put('/api/reglages', { arrivees: { [id]: arrivee } })); delete brouillons[id]; message = 'Enregistré.' }
    catch (x) { message = x.message } finally { enCours = false }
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
    if (hymneManque) { dit = "Pas d'ouverture sans l'hymne : dépose le son « Hymne d'ouverture » (Habillage des émissions)."; return }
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
  const ouvert = pave()
</script>

<section {@attach ouvert} class="mt-4 rounded-2xl border bg-card p-5" aria-label="Un habillage" data-par-habillage={id || 'coeurs'}>
  <h2 class="text-intertitre font-semibold">Un habillage, et ce qui en dépend</h2>
  <p class="mt-1 text-secondaire text-muted-foreground">Choisis un habillage : l'arrivée des invités et les essais ci-dessous sont les siens. L'habillage d'une soirée se choisit dans la soirée.</p>
  <div class="mt-3 flex flex-wrap items-center gap-4">
    <div class="w-48 max-w-full">{#if h}{#key h.id}<ApercuHabillage habillage={h} />{/key}{/if}</div>
    <label class="grid min-w-0 flex-1 basis-56 gap-1 text-secondaire">Habillage
      <select class="saisie w-full min-w-0" value={id} onfocus={lire} onchange={(e) => { touche = true; message = ''; id = e.currentTarget.value }} disabled={!tous.length} data-quel-habillage>
        {#each GROUPES as [titre, groupes] (titre)}{@const ceux = tous.filter((x) => groupes.includes(x.groupe))}
          {#if ceux.length}<optgroup label={titre}>{#each ceux as x (x.id)}<option value={x.id}>{x.nom}</option>{/each}</optgroup>{/if}
        {/each}
      </select>
      <span class="text-petit text-muted-foreground">{h?.description ?? ''}{servi.length ? ` Choisi pour « ${servi.join(' », « ')} ».` : ''}</span>
    </label>
  </div>
  {#if erreur}<p class="mt-2 text-secondaire" role="alert">{erreur}</p>{/if}

  <div class="mt-5 border-t pt-4" role="group" aria-label="Arrivée des invités">
    <h3 class="font-medium">Arrivée des invités</h3>
    <p class="mt-1 text-secondaire text-muted-foreground">Ce que la télé joue quand un invité entre, dans cet habillage. Chaque habillage garde son choix. Si l'ordinateur ne suit pas, le sachet prend la suite tout seul.</p>
    <div class="mt-3 grid gap-2 sm:grid-cols-2" role="radiogroup" aria-label="Carte d'arrivée">
      {#each choix as x (x.cle)}
        <label class="flex cursor-pointer items-start gap-3 rounded-xl border px-3 py-3 has-checked:border-primary has-checked:bg-primary/10" data-carte-arrivee={x.cle}>
          <input type="radio" class="mt-1" name="carte-arrivee" value={x.cle} checked={arrivee === x.cle} onchange={() => { message = ''; brouillons[id] = x.cle }} disabled={!charges} />
          <span class="min-w-0"><span class="block text-secondaire font-medium">{x.nom}</span><span class="block text-petit text-muted-foreground">{x.aide}</span></span>
        </label>
      {/each}
    </div>
    <div class="mt-3 flex flex-wrap items-center gap-3">
      <Button onclick={enregistrer} disabled={!charges || enCours} attente={enCours} data-enregistrer-bloc="arrivee">Enregistrer</Button>
      <Button variant="outline" onclick={essayerArrivee} disabled={!h}>Essayer l'arrivée</Button>
      {#if message}<span class="text-secondaire text-muted-foreground" role="status">{message}</span>{/if}
    </div>
    <p class="mt-1 text-petit text-muted-foreground">L'essai joue l'arrivée cochée, avant même d'enregistrer, avec un invité inventé (tour à tour public et jury).</p>
  </div>

  <div class="mt-5 border-t pt-4" role="group" aria-label="Essayer l'ouverture">
    <h3 class="font-medium">Ouverture</h3>
    <div class="mt-2 flex flex-wrap items-center gap-2">
      <select class="saisie min-w-0 flex-1 basis-48" bind:value={soireeOuverture} aria-label="Soirée de l'essai" onfocus={lireSoirees}>
        <option value={0}>Invités et lieux inventés</option>
        {#each aVenir as x (x.id)}<option value={x.id}>{x.nom}</option>{/each}
      </select>
      <Button variant="outline" size="sm" onclick={essayerOuverture} data-essayer-ouverture>Essayer l'ouverture</Button>
    </div>
    <p class="mt-1 text-petit text-muted-foreground">{terreEnChoix ? 'Avec une soirée : ses vrais invités et leurs lieux, pour vérifier les zooms avant le jour J.' : "Avec une soirée : ses vrais pays, invités et photos, pour vérifier l'hymne avant le jour J."} Rien n'est enregistré.</p>
    {#if dit}<p class="mt-2 text-secondaire text-muted-foreground" role="status">{dit}</p>{/if}
  </div>

  <!-- 1.42 : essayer le dévoilement sur une soirée finie -->
  <div class="mt-5 border-t pt-4" role="group" aria-label="Essayer le dévoilement">
    <h3 class="font-medium">Dévoilement</h3>
    {#if finies.length}
      <div class="mt-2 flex flex-wrap items-center gap-2">
        <select class="saisie min-w-0 flex-1 basis-48" bind:value={finie} aria-label="Soirée finie à rejouer" onfocus={lireSoirees}>
          {#each finies as x (x.id)}<option value={x.id}>{x.nom}</option>{/each}
        </select>
        <Button variant="outline" size="sm" disabled={attente} onclick={essayerDevoilement} data-essayer-devoilement>{attente ? 'Préparation…' : 'Essayer le dévoilement'}</Button>
      </div>
      <p class="mt-1 text-petit text-muted-foreground">Comme en direct, sur cet appareil : la musique, les temps enregistrés, les vrais votes de la soirée. Rien n'est enregistré ; ni la télé, ni les téléphones ne bougent.</p>
      <label class="mt-2 flex items-center gap-2 text-secondaire" data-essai-lumieres>
        <input type="checkbox" bind:checked={lumieres} disabled={attente} />
        Avec les lumières du salon
      </label>
      <p class="mt-1 text-petit text-muted-foreground">Les lampes se mettent en place avant le départ (« On veut les notes ! ») et le salon revient comme avant à la fin. Home Assistant met le drapeau du pays sur toutes les lampes, dans tous les habillages.</p>
    {:else}
      <p class="mt-1 text-secondaire text-muted-foreground">Essayer le dévoilement : possible dès qu'une soirée a été dévoilée.</p>
    {/if}
    {#if ditDev}<p class="mt-2 text-secondaire text-destructive" role="alert">{ditDev}</p>{/if}
  </div>
</section>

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
