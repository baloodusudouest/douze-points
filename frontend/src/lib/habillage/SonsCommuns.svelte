<script>
  // 1.82 : Habillage › Sons communs : ce qui vaut pour toutes les émissions. Le son de la télé, « Qui joue quoi » (cinq sons, quatre émissions),
  // les sons fabriqués par l'appli, et les réglages de l'hymne. Sorti des Réglages (« Sons sur la télé », « Ouverture »).
  import { onDestroy, onMount } from 'svelte'
  import Play from '@lucide/svelte/icons/play'
  import Square from '@lucide/svelte/icons/square'
  import { api } from '../api.js'
  import * as sons from '../sons.js'
  import Interrupteur from '../components/Interrupteur.svelte'
  import BoutonMaintenu from '../components/BoutonMaintenu.svelte'
  import { Button } from '../components/ui/button/index.js'
  import SonCarte from './SonCarte.svelte'
  import { duree } from './deposer.js'
  let { session = {} } = $props()

  let charges = $state(false), messageBloc = $state({}), enregistrement = $state('')
  let sonsActifs = $state(true), volumeSons = $state(70)
  // 1.28 : l'ouverture jouée (La Terre la nuit ou l'hymne), le recalage de l'hymne, le tag Immich des cartes postales
  // 1.30 : l'hymne est la seule ouverture ; « La Terre la nuit » revient en choix avec DOUZE_POINTS_TERRE_EN_CHOIX=1
  let styleOuverture = $state('terre'), decalageHymne = $state(0), tagHymne = $state('12points'), signature = $state(''), fondCarte = $state('satellite'), zoomsMaisons = $state(false)
  const terreEnChoix = $derived(!!session?.terre_en_choix), hymneJoue = $derived(!terreEnChoix || styleOuverture === 'hymne')
  function prendre(reponse, bloc = null) {
    const r = reponse.reglages ?? reponse, de = (b) => !bloc || bloc === b
    if (de('sons')) { sonsActifs = r.sons ?? true; volumeSons = r.volume_sons ?? 70; sons.regler(r) }
    if (de('ouverture')) {
      fondCarte = r.fond_carte ?? 'satellite'; zoomsMaisons = r.zooms_maisons ?? false; styleOuverture = r.ouverture_style ?? 'terre'
      decalageHymne = r.hymne_decalage_ms ?? 0; tagHymne = r.hymne_tag ?? '12points'; signature = r.signature ?? ''
    }
    charges = true
  }
  const brouillon = (bloc) => (bloc === 'sons' ? { sons: sonsActifs, volume_sons: Number(volumeSons) }
    : { ouverture_style: styleOuverture, hymne_decalage_ms: Math.round(+decalageHymne || 0), hymne_tag: tagHymne, signature, fond_carte: fondCarte, zooms_maisons: zoomsMaisons })
  async function enregistrer(bloc) {
    enregistrement = bloc; messageBloc[bloc] = ''
    try { prendre(await api.put('/api/reglages', brouillon(bloc)), bloc); messageBloc[bloc] = 'Enregistré.' } catch (x) { messageBloc[bloc] = x.message } finally { enregistrement = '' }
  }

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

  // ---- « Qui joue quoi » : les éléments qui ont un son, dans chaque émission
  const LIGNES = [['attente', 'Attente'], ['ouverture', 'Sachet'], ['hymne', 'Hymne'], ['avant', 'Avant le dévoilement'], ['devoilement', 'Dévoilement']]
  const CALAGES = { fait: 'Calage fait', a_refaire: 'Calage à refaire', herite: 'Pas encore calé', repli: 'Calage du repli', appli: "Repères de l'appli" }
  let emissions = $state.raw([]), erreur = $state('')
  const hymnePresent = $derived(emissions.length === 0 || emissions.every((e) => e.cle === 'repli' || e.elements.find((x) => x.cle === 'hymne').fichier))
  function case_(e, cle) {
    const l = e.elements.find((x) => x.cle === cle), f = l.fichier
    const quoi = !f ? (l.etat === 'appli' ? "Son de l'appli" : 'Rien') : f.sorte === 'video' ? 'Dans la vidéo' : l.etat === 'repli' ? 'Son du repli' : e.cle === 'repli' ? 'Son du repli' : "Son de l'émission"
    const souci = l.manque && ['fichier', 'calage'].includes(l.manque.cause)
    return { cle: `${cle}-${e.cle}`, f, quoi, souci, dit: l.manque?.cause === 'calage' ? l.manque.dit : f?.sorte === 'son' && l.calage ? CALAGES[l.calage.etat] : f ? duree(f.duree) : '', appli: !f && l.etat === 'appli' ? cle === 'avant' ? 'chant' : l.places.son : '' }
  }
  // ---- une écoute à la fois
  let lecteur = null, ecoute = $state(''), dit = $state(''), fin = 0
  function taire() { lecteur?.pause(); lecteur = null; ecoute = ''; clearTimeout(fin) }
  async function ecouter(c) {
    const meme = ecoute === c.cle
    taire(); dit = ''
    if (meme) return
    if (!c.f) { ecouterAppli(c.cle, c.appli.replace(/_(demi1|demi2|finale)$/, '')); return }
    const a = (lecteur = new Audio(c.f.adresse))          // une vidéo se lit aussi par là : son image ne sert pas ici
    a.volume = volumeSons / 100; a.onended = taire; ecoute = c.cle
    try { await a.play() } catch { if (lecteur === a) { taire(); dit = 'Ce fichier ne se lit pas dans ce navigateur.' } }
  }
  function ecouterAppli(cle, nom) {
    const s = nom === 'feutre' ? (sons.feutre(0), 2) : sons.ecouterSon(nom)
    ecoute = cle; fin = setTimeout(taire, Math.max(0.6, s || 0) * 1000)
  }
  const APPLI = [['point', 'Cloche des points', 'À chaque total, plus aiguë quand il monte'], ['douze', 'Cloche du 12', 'Quand un invité donne 12'], ['feutre', 'Feutre', 'À « Stop voting »'],
    ['chant', 'Batterie « On veut les notes ! »', 'Sans fichier avant le dévoilement']]
  onMount(() => {
    sons.pourEmission('')
    api.get('/api/reglages').then((r) => prendre(r)).catch((x) => (erreur = x.message))
    api.get('/api/emissions').then((r) => (emissions = r.emissions)).catch((x) => (erreur = x.message))
    lirePolice()
  })
  onDestroy(taire)
</script>

{#snippet enregistrerBloc(bloc)}
  <div class="mt-4 flex flex-wrap items-center gap-3">
    <Button onclick={() => enregistrer(bloc)} disabled={!charges || enregistrement === bloc} attente={enregistrement === bloc} data-enregistrer-bloc={bloc}>Enregistrer</Button>
    {#if messageBloc[bloc]}<span class="text-secondaire text-muted-foreground" role="status">{messageBloc[bloc]}</span>{/if}
  </div>
{/snippet}

{#if erreur}<p class="mb-3 text-secondaire text-destructive" role="alert">{erreur}</p>{/if}
<section class="rounded-2xl border bg-card p-5" aria-label="Sons sur la télé">
  <div class="flex flex-wrap items-center gap-x-6 gap-y-3">
    <h2 class="text-intertitre font-semibold">Sons sur la télé</h2>
    <Interrupteur coche={sonsActifs} label="Sons sur la télé" disabled={!charges} onchange={(v) => (sonsActifs = v)} />
    <label class="flex min-w-0 flex-1 basis-60 items-center gap-3 text-secondaire">
      <span class="shrink-0">Volume</span>
      <input type="range" min="0" max="100" step="5" class="min-w-0 flex-1" bind:value={volumeSons} disabled={!charges || !sonsActifs} aria-label="Volume des sons" />
      <span class="chiffre w-10 text-right">{volumeSons}</span>
    </label>
  </div>
  {#if terreEnChoix}<SonCarte volume={volumeSons} />{/if}
  {@render enregistrerBloc('sons')}
</section>

<section class="mt-4 rounded-2xl border bg-card p-5" aria-label="Qui joue quoi" data-qui-joue-quoi>
  <h2 class="text-intertitre font-semibold">Qui joue quoi</h2>
  {#if emissions.length}
    <!-- svelte-ignore a11y_no_noninteractive_tabindex : sur un téléphone, le tableau défile dans son cadre -->
    <div class="mt-3 overflow-x-auto" tabindex="0" role="region" aria-label="Le tableau des sons">
      <table>
        <thead><tr><td></td>{#each emissions as e (e.cle)}<th scope="col"><span class="block text-petit font-normal text-muted-foreground">{e.emission}</span>{e.nom}</th>{/each}</tr></thead>
        <tbody>
          {#each LIGNES as [cle, nom] (cle)}
            <tr><th scope="row">{nom}</th>
              {#each emissions as e (e.cle)}{@const c = case_(e, cle)}
                <td><Button variant="ghost" class="h-auto min-h-14 w-full justify-start gap-2.5 rounded-lg border-2 px-3 py-2 text-left font-normal whitespace-normal {ecoute === c.cle ? 'border-primary!' : c.souci ? 'border-relancer! bg-relancer/15!' : 'border-transparent! bg-secondary!'}"
                  disabled={!c.f && !c.appli} aria-label={`${ecoute === c.cle ? 'Arrêter' : 'Écouter'} : ${nom}, ${e.nom}, ${c.quoi}${c.dit ? `, ${c.dit}` : ''}`} onclick={() => ecouter(c)} data-case={c.cle}>
                  {#if ecoute === c.cle}<Square class="size-4" aria-hidden="true" />{:else}<Play class="size-4" aria-hidden="true" />{/if}
                  <span class="min-w-0"><span class="block text-secondaire">{c.quoi}</span><span class="block text-petit {c.souci ? 'text-relancer' : 'text-muted-foreground'}">{c.souci && !c.dit ? 'Manque' : c.dit}</span></span></Button></td>
              {/each}</tr>
          {/each}
        </tbody>
      </table>
    </div>
  {/if}
  {#if dit}<p class="mt-2 text-secondaire" role="alert">{dit}</p>{/if}
</section>

<div class="mt-4 grid items-start gap-4 lg:grid-cols-2">
<section class="rounded-2xl border bg-card p-5" aria-label="Les sons de l'appli">
  <h2 class="text-intertitre font-semibold">Les sons de l'appli</h2>
  <p class="mt-1 text-secondaire text-muted-foreground">Les mêmes dans toutes les soirées, rien à déposer.</p>
  <ul class="mt-3 grid gap-2">
    {#each APPLI as [cle, nom, quand] (cle)}
      <li><Button variant="outline" class="h-auto min-h-14 w-full justify-start gap-3 px-3 py-2 text-left font-normal whitespace-normal {ecoute === cle ? '' : 'border-border!'}" aria-label={`${ecoute === cle ? 'Arrêter' : 'Écouter'} : ${nom}`} onclick={() => { const meme = ecoute === cle; taire(); if (!meme) ecouterAppli(cle, cle) }}>
        {#if ecoute === cle}<Square class="size-4" aria-hidden="true" />{:else}<Play class="size-4" aria-hidden="true" />{/if}<span class="min-w-0"><span class="block text-secondaire">{nom}</span><span class="block text-petit text-muted-foreground">{quand}</span></span></Button></li>
    {/each}
  </ul>
</section>

<section class="rounded-2xl border bg-card p-5" aria-label="Ouverture de la soirée">
  <h2 class="text-intertitre font-semibold">L'hymne, pour toutes les soirées</h2>
  {#if terreEnChoix}
    <p class="mt-1 text-secondaire text-muted-foreground">Quand le dernier invité arrive, la télé joue le générique, puis l'ouverture choisie ci-dessous, avant le mode d'emploi.</p>
  {:else}
    <p class="mt-1 text-secondaire text-muted-foreground">« Ce soir », le défilé des pays, les invités avec leurs photos, la photo de l'apéro, puis le 12.</p>
    {#if !hymnePresent}
      <p class="mt-2 rounded-xl border border-destructive/60 px-3 py-2 text-secondaire" role="alert" data-hymne-manquant>Hymne manquant : sans le son « Hymne d'ouverture », la télé passe directement au mode d'emploi (pas d'ouverture). Dépose-le dans Le déroulé.</p>
    {/if}
  {/if}
  <fieldset class="mt-3 min-w-0 rounded-xl border px-3 py-2" data-style-ouverture>
    <legend class="px-1 text-secondaire font-medium">{terreEnChoix ? 'Après le générique' : "L'hymne"}</legend>
    {#if terreEnChoix}
    <div class="flex flex-wrap gap-x-4 gap-y-1">
      <label class="flex items-center gap-2 text-secondaire"><input type="radio" name="style-ouverture" value="terre" checked={styleOuverture === 'terre'}
        onchange={() => (styleOuverture = 'terre')} /> La Terre la nuit</label>
      <label class="flex items-center gap-2 text-secondaire"><input type="radio" name="style-ouverture" value="hymne" checked={styleOuverture === 'hymne'}
        onchange={() => (styleOuverture = 'hymne')} /> L'hymne</label>
    </div>
    <p class="mt-1 text-petit text-muted-foreground">L'hymne : « Ce soir », le nom et le logo de la soirée, le défilé des drapeaux (un pays par mesure ; Big 5 et pays hôte regroupés s'il le faut, musique allongée ou raccourcie sinon), les invités avec leurs photos « carte postale », la photo de l'apéro, puis le 12. Sans fichier déposé : la Terre la nuit.</p>
    {/if}
    {#if hymneJoue}
      <div class="mt-2 grid gap-2 sm:grid-cols-2">
        <label class="grid gap-1 text-secondaire">Décalage des affichages (ms)
          <input class="saisie w-full" type="number" step="10" min="-5000" max="5000" bind:value={decalageHymne} data-decalage-hymne /></label>
        <label class="grid gap-1 text-secondaire">Tag Immich des cartes postales
          <input class="saisie w-full" type="text" maxlength="60" bind:value={tagHymne} data-tag-hymne /></label>
        <!-- 1.67 -->
        <label class="grid gap-1 text-secondaire sm:col-span-2">Signature, en bas du « 12 »
          <input class="saisie w-full" type="text" maxlength="90" placeholder="Sur une idée de …, réalisation …" bind:value={signature} data-signature /></label>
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
  {@render enregistrerBloc('ouverture')}
</section>
</div>

<style>
  .remplacer { display: inline-flex; min-height: var(--hauteur-bouton); align-items: center; border-radius: 0.5rem; border: 1px solid var(--primary); padding: 0 0.75rem; font-size: var(--text-secondaire); cursor: pointer; }
  .remplacer:focus-within { outline: 3px solid color-mix(in oklab, var(--primary) 55%, transparent); outline-offset: 2px; }
  table { width: 100%; min-width: 44rem; table-layout: fixed; border-collapse: separate; border-spacing: 0.35rem; }
  th { text-align: left; font-size: var(--text-secondaire); font-weight: 600; }
  thead td { width: 7rem; }
</style>
