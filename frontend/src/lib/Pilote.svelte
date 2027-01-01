<script>
  // 1.46 : le gros bouton de l'étape (frise en cinq étapes, app/deroule.py). Le même sur le téléphone et sur le PC : la soirée est
  // tenue par le serveur, ici on lit et on envoie un geste avec la version vue (un double appui est refusé, pas rejoué).
  import { onMount, onDestroy } from 'svelte'
  import { ditManques } from './habillage/moments.js'
  import { api } from '$lib/api.js'
  import { Button } from '$lib/components/ui/button/index.js'
  import Frise from '$lib/Frise.svelte'
  import PhotosManquantes from '$lib/PhotosManquantes.svelte'
  import ToutEstPret from '$lib/ToutEstPret.svelte'
  import Users from '@lucide/svelte/icons/users'
  import ListChecks from '@lucide/svelte/icons/list-checks'
  import ChevronRight from '@lucide/svelte/icons/chevron-right'
  import Tv from '@lucide/svelte/icons/tv'

  // `avant` : à attendre avant un geste (les invités touchés juste avant) ; `onchange` : la phase a changé
  let { soiree, avant = () => {}, onchange = () => {}, onphotos = null } = $props()
  let d = $state(null)
  let erreur = $state('')
  let occupe = $state(false)
  let confirmer = $state('')            // geste qui demande un second appui (« Commencer sans… », « Dévoiler sans… »)
  let phase = $derived(d?.phase)

  let enLecture = false
  async function lire() {
    if (enLecture || document.hidden) return
    enLecture = true
    try {
      const n = await api.get(`/api/soirees/${soiree}/deroule`)
      recevoir(n)
    } catch { /* plus tard */ } finally { enLecture = false }
  }
  function recevoir(n) {
    const change = d && n.phase !== d.phase
    d = n
    if (change) { confirmer = ''; versEtape = ''; onchange(n) }
  }
  async function geste(action, plus = {}) {
    if (occupe) return
    erreur = ''
    occupe = true
    try {
      await avant()
      recevoir(await api.post(`/api/soirees/${soiree}/deroule`, { action, vu: d.version, ...plus }))
      confirmer = ''
    } catch (e) { erreur = e.message; occupe = false; await lire() }
    occupe = false
  }
  // 1.49 : une étape touchée dans la frise : ce qui va se passer, puis la confirmation
  const NOMS = { programmation: 'Programmation', lancement: 'Lancement', emission: 'Émission', devoilement: 'Dévoilement', conclusion: 'Conclusion' }
  let versEtape = $state('')
  let aller = $derived(versEtape ? d?.allers?.[versEtape] : null)
  // 1.49 : soirée test : les invités sans téléphone arrivent et votent tout seuls
  async function simuler(quoi) {
    if (occupe) return
    erreur = ''
    occupe = true
    try { await api.post(`/api/soirees/${soiree}/test/${quoi}`); await lire(); onchange(d) } catch (e) { erreur = e.message }
    occupe = false
  }
  // 1.70 : la vidéo du dévoilement, faite par le PC dès le dernier vote
  async function preparerVideo() {
    if (occupe) return
    erreur = ''
    occupe = true
    try { await api.post(`/api/soirees/${soiree}/devoilement/film/preparer`); await lire() } catch (e) { erreur = e.message }
    occupe = false
  }
  const videoDit = $derived(({
    attente: 'La vidéo du dévoilement se fera au dernier vote.',
    cherche: 'La vidéo du dévoilement va commencer.',
    sans_pc: "La vidéo du dévoilement attend le PC : ouvre l'appli dans son navigateur, en https.",
    tournage: `La vidéo du dévoilement se prépare (${d?.video?.pourcent ?? 0} %). Si tu lances avant la fin, le dévoilement passe en direct.`,
    prete: 'La vidéo du dévoilement est prête.',
    perimee: 'Un vote a changé depuis la vidéo : prépare-la de nouveau, ou lance en direct.',
    echec: 'La vidéo du dévoilement a échoué : il passera en direct.',
  })[d?.video?.etat])
  const avantChanson = $derived(d?.phase === 'mode_emploi' && d.chanson ? Math.ceil(secondes - d.chanson.duree_ms / 1000) : 0)
  let minuterie
  onMount(() => { lire(); minuterie = setInterval(lire, 1000) })
  onDestroy(() => clearInterval(minuterie))

  const liste = (noms) => (noms.length < 2 ? noms.join('') : noms.slice(0, -1).join(', ') + ' et ' + noms.at(-1))
  let filmDit = $derived(d?.film?.etat === 'montage' ? 'Le PC a fini le film, le NAS y colle le générique.' : `Le film se prépare (${d?.film?.pourcent ?? 0} %).`)
  let secondes = $derived(Math.ceil((d?.reste_ms ?? 0) / 1000))
  // partie 2 : la réponse de Home Assistant (null : pas relié, tout se fait à la main)
  let salon = $derived(d?.salon?.etat ?? null)
  // 1.47 : le programme du PC ouvre l'écran et lance AirParrot ; sans lui (ou verrouillé), tout se fait à la main
  let pcPret = $derived(!!d?.pc?.present && !d.pc.verrouille)
  let pcDit = $derived(!d?.pc?.installe ? null : !d.pc.present ? (d.pc.reveil ? 'Le PC se réveille, deux ou trois minutes. L\'écran partira tout seul ; s\'il reste sur le mot de passe, ouvre ta session.' : 'Le programme du PC ne répond pas : allume le PC et ouvre ta session.')
    : d.pc.verrouille ? 'Le PC est verrouillé : ouvre ta session Windows, puis « Réessayer ».'
    : ['attente', 'en_cours'].includes(d.pc.etat) ? "Le PC ouvre l'écran et lance AirParrot. Ne touche ni au clavier ni à la souris."
    : d.pc.etat === 'fait' ? 'Le PC a lancé AirParrot.'
    : d.pc.etat === 'echec' ? `Le PC n'y est pas arrivé : ${d.pc.detail}` : d.pc.etat === 'perime' ? "Le PC n'a pas pris l'ordre à temps." : null)
  const choisirAppli = async (e) => {
    try { recevoir(await api.put(`/api/soirees/${soiree}/emission`, { appli: e.currentTarget.value })) } catch (x) { erreur = x.message }
  }
  let prenoms = $derived((d?.manquants ?? []).map((m) => m.prenom))
  let prets = $derived(d ? [['Chansons', d.chansons ? String(d.chansons) : 'à coller', !!d.chansons], ['Invités', d.attendus ? String(d.attendus) : 'à choisir', !!d.attendus],
    ['Logo', d.logo ? 'oui' : 'facultatif', d.logo],
    d.pc?.installe ? ['PC', pcPret ? 'prêt' : d.pc.present ? 'verrouillé' : 'ne répond pas', pcPret] : ['Écran de la télé', d.ecran ? 'allumé' : 'à ouvrir sur le PC', d.ecran]] : [])
  const aChoisir = $derived(d?.appli === 'Plex' ? 'la vidéo' : 'le direct')      // Plex : un enregistrement, pas un direct
</script>

{#snippet videoDevoilement()}
  {#if d.video}
    <div class="flex flex-wrap items-center gap-3" data-video-etat={d.video.etat}>
      <p class="phrase mr-auto">{videoDit}</p>
      {#if ['perimee', 'echec'].includes(d.video.etat) || (d.video.etat === 'attente' && d.envoyes)}<Button variant="outline" disabled={occupe} onclick={preparerVideo} data-preparer-video>Préparer la vidéo{d.video.etat === 'attente' ? ' maintenant' : ''}</Button>{/if}
    </div>
  {/if}
{/snippet}

{#snippet reponse()}
  {#if pcDit}<p class="phrase" data-pc={d.pc.etat}>{pcDit}</p>{/if}
  {#if salon === 'refus'}<p class="phrase" data-salon="refus">La recopie n'est pas à la télé. {pcPret ? 'Touche « Réessayer ».' : 'Relance AirParrot, puis touche le bouton.'}</p>
  {:else if salon === 'muet'}<p class="phrase" data-salon="muet">Home Assistant ne répond pas : touche le bouton quand l'écran est à la télé.</p>{/if}
  {#if d.pc?.installe && (['refus', 'muet'].includes(salon) || (!d.pc.present && !d.pc.reveil) || d.pc.verrouille || ['echec', 'perime'].includes(d.pc.etat))}
    <Button size="lg" variant="outline" class="w-full" disabled={occupe} onclick={() => geste('relancer')} data-geste="relancer">Réessayer</Button>
  {/if}
{/snippet}

{#if d}
<section class="rounded-2xl border bg-card p-5" aria-label="Déroulé de la soirée" data-pilote={phase}>
  <Frise etape={d.etape} onaller={(cle) => (versEtape = versEtape === cle ? '' : cle)} />
  {#if aller}
    <div class="mt-4 rounded-xl border border-primary/50 p-4" role="alertdialog" aria-label="Aller à l'étape {NOMS[versEtape]}" data-vers={versEtape}>
      <p class="font-medium">{NOMS[versEtape]}</p>
      <p class="phrase mt-1">{aller.dit}</p>
      {#if aller.possible}
        <div class="deux mt-3">
          <Button size="lg" class="h-auto whitespace-normal" disabled={occupe} onclick={() => geste('etape', { cible: versEtape })} data-vers-oui>Oui, y aller</Button>
          <Button size="lg" variant="outline" onclick={() => (versEtape = '')}>Rester ici</Button>
        </div>
      {:else}<Button class="mt-3" variant="outline" onclick={() => (versEtape = '')}>Fermer</Button>{/if}
    </div>
  {/if}

  {#if d.etape !== 'programmation' && d.etape !== 'conclusion'}
    <ul class="compteurs" aria-label="Où on en est">
      <li class:plein={d.attendus && d.arrives === d.attendus} data-connectes><Users class="size-5" aria-hidden="true" /><span><strong>{d.arrives}</strong> sur {d.attendus}<br /><small>connectés</small></span></li>
      <li class:plein={d.attendus && d.envoyes === d.attendus} data-envoyes><ListChecks class="size-5" aria-hidden="true" /><span><strong>{d.envoyes}</strong> sur {d.attendus}<br /><small>classements</small></span></li>
      <li class:plein={d.ecran} data-ecran-present={d.ecran ? 'oui' : 'non'}><Tv class="size-5" aria-hidden="true" /><span><strong>{d.ecran ? 'Allumé' : 'Éteint'}</strong><br /><small>écran de la télé</small></span></li>
    </ul>
  {/if}

  <div class="mt-4 grid gap-3" aria-live="polite">
    {#if phase === 'programmation'}
      <ul class="prets">{#each prets as [nom, valeur, ok] (nom)}<li><span class="point" class:ok aria-hidden="true"></span>{nom} <span class="ml-auto text-muted-foreground">{valeur}</span></li>{/each}
        {#if d.maison}<li><span class="point ok" aria-hidden="true"></span><label for="appli-emission">Émission</label>
          <select id="appli-emission" class="saisie ml-auto" value={d.appli} onchange={choisirAppli}>{#each d.applis as a (a)}<option value={a}>{a}</option>{/each}</select></li>{/if}
        {#if d.habillage_emission}{@const h = d.habillage_emission}<li><span class="point" class:ok={!h.manques} aria-hidden="true"></span><a class="habillage" href="#/habillage?emission={h.cle}" data-habillage-emission={h.cle}>
          <span>Habillage : {h.nom}</span><span class="ml-auto text-muted-foreground">{ditManques(h)}</span><ChevronRight class="size-4 shrink-0 text-muted-foreground" aria-hidden="true" /></a></li>{/if}</ul>
      <Button size="lg" class="w-full" disabled={occupe || !d.chansons || !d.attendus} onclick={() => geste('lancer')} data-geste="lancer">Lancer la soirée</Button>
      <PhotosManquantes {soiree} attendus={d.attendus} {onphotos} />
      <ToutEstPret {soiree} maison={d.maison} />
    {:else if phase === 'preparation'}
      <p class="phrase">{pcPret ? '' : "Recopie l'écran du PC sur la télé avec AirParrot. "}{salon === 'attente' ? 'L\'accueil arrive seul dès qu\'elle est à l\'écran.' : 'La télé montre les cœurs en attendant.'}</p>
      {@render reponse()}
      <Button size="lg" variant={salon === 'attente' ? 'outline' : 'default'} class="w-full" disabled={occupe} onclick={() => geste('continuer')} data-geste="continuer">C'est sur la télé</Button>
    {:else if phase === 'accueil' || phase === 'depart'}
      {#if phase === 'depart'}
        <p class="phrase">{#if d.attendre}Le générique attend ton signal.{:else}Le générique part dans <strong class="tabular-nums">{secondes} s</strong>.{/if}{d.film ? ` ${filmDit}` : ''}</p>
        <div class="deux">
          <Button size="lg" disabled={occupe} onclick={() => geste('maintenant')} data-geste="maintenant">Maintenant</Button>
          {#if !d.attendre}<Button size="lg" variant="outline" disabled={occupe} onclick={() => geste('attendre')} data-geste="attendre">Attendre</Button>{/if}
        </div>
      {:else if d.absents.length}
        <p class="phrase">On attend {liste(d.absents)}. Le mode d'emploi, puis le générique, partent seuls quand tout le monde est là.</p>
        {#if confirmer === 'maintenant'}
          <p class="phrase">Ils pourront encore rejoindre la soirée après.</p>
          <div class="deux">
            <Button size="lg" disabled={occupe} onclick={() => geste('maintenant', { sans: true })} data-geste="maintenant-sans">Oui, commencer</Button>
            <Button size="lg" variant="outline" onclick={() => (confirmer = '')}>Attendre encore</Button>
          </div>
        {:else}
          <Button size="lg" variant="outline" class="h-auto w-full whitespace-normal" disabled={occupe || !d.ecran} onclick={() => (confirmer = 'maintenant')} data-geste="commencer-sans">Commencer sans {liste(d.absents)}</Button>
        {/if}
      {:else}
        <p class="phrase">Tout le monde est là{d.attendre ? '. La suite attend ton signal.' : d.ecran ? ' : le mode d\'emploi arrive.' : ' : la suite part dès que l\'écran de la télé est allumé.'}</p>
        <Button size="lg" class="w-full" disabled={occupe || !d.ecran} onclick={() => geste('maintenant')} data-geste="maintenant">Continuer</Button>
      {/if}
    {:else if phase === 'ouverture'}
      <p class="phrase">Le générique et la présentation des invités passent à la télé.</p>
      <Button size="lg" variant="outline" class="w-full" disabled={occupe} onclick={() => geste('passer')} data-geste="passer">Passer à l'émission</Button>
    {:else if phase === 'mode_emploi'}
      <p class="phrase">{#if avantChanson > 0}« Regardez la télé » : le mode d'emploi en chanson commence dans <strong class="tabular-nums">{avantChanson} s</strong>{:else}Mode d'emploi {d.chanson ? 'en chanson ' : ''}à la télé{#if secondes > 0}, encore <strong class="tabular-nums">{secondes} s</strong>{/if}{/if}.{d.chanson ? ' Le générique part tout seul à la fin.' : ''}{d.film ? ` ${filmDit}` : ''}</p>
      <Button size="lg" variant="outline" class="w-full" disabled={occupe} onclick={() => geste('passer')} data-geste="passer">Passer au générique</Button>
    {:else if phase === 'bascule'}
      <p class="phrase">La télé passe sur {d.appli} dans <strong class="tabular-nums">{secondes} s</strong>. Il te restera à choisir {aChoisir}.</p>
      <div class="deux">
        <Button size="lg" disabled={occupe} onclick={() => geste('tele')} data-geste="tele">Maintenant</Button>
        <Button size="lg" variant="outline" disabled={occupe} onclick={() => geste('rester')} data-geste="rester">Rester ici</Button>
      </div>
    {:else if phase === 'emission'}
      {#if d.maison}
        <div class="flex flex-wrap items-center gap-3">
          <p class="phrase mr-auto">{d.salon?.quoi !== 'emission' ? `La télé montre encore l'écran de la soirée.` : salon === 'pret' ? `${d.appli} est ouvert : choisis ${aChoisir}.` : salon === 'attente' ? `Ouverture de ${d.appli}…` : `${d.appli} ne s'est pas ouvert : change à la télécommande, ou réessaie.`}</p>
          {#if d.salon?.quoi !== 'emission' || ['refus', 'muet'].includes(salon)}<Button variant="outline" disabled={occupe} onclick={() => geste('tele')} data-geste="tele">Passer à la télé</Button>{/if}
        </div>
      {/if}
      {@render videoDevoilement()}
      {#if prenoms.length}
        <p class="phrase">{d.maison ? '' : 'Remets la télé et choisis le direct. '}Il manque {prenoms.length > 1 ? 'les classements' : 'le classement'} de {liste(prenoms)}.</p>
        <Button size="lg" class="w-full" disabled data-geste="devoiler">Lancer le dévoilement</Button>
        {#if confirmer === 'devoiler'}
          <div class="rounded-xl border border-primary/50 p-4 text-secondaire" role="alertdialog" aria-label="Dévoiler sans attendre">
            {#each d.manquants as m (m.prenom)}
              <p>{m.prenom} : {m.notees ? `son classement du moment comptera (${m.notees} chanson${m.notees > 1 ? 's' : ''} sur ${d.chansons})` : 'rien de noté, ne comptera pas'}{m.papier ? ' ; grille papier pas recopiée' : ''}.</p>
            {/each}
            <div class="deux mt-3">
              <Button disabled={occupe} onclick={() => geste('devoiler', { sans: true })} data-geste="devoiler-sans">Oui, dévoiler</Button>
              <Button variant="outline" onclick={() => (confirmer = '')}>Attendre encore</Button>
            </div>
          </div>
        {:else}
          <Button variant="outline" class="h-auto w-full whitespace-normal" disabled={occupe} onclick={() => (confirmer = 'devoiler')} data-geste="devoiler-sans-demande">Dévoiler sans {liste(prenoms)}</Button>
        {/if}
      {:else}
        <p class="phrase">Tous les classements sont là. À lancer pendant le vote du public : la télé va quitter l'émission quelques minutes.</p>
        <Button size="lg" class="w-full" disabled={occupe} onclick={() => geste('devoiler')} data-geste="devoiler">Lancer le dévoilement</Button>
      {/if}
    {:else if phase === 'preparation_devoilement'}
      <p class="phrase">{pcPret ? '' : 'Relance la recopie avec AirParrot. '}{salon === 'attente' ? 'L\'écran arrive à la télé.' : salon === 'pret' ? 'L\'écran arrive ou est déjà à la télé.' : ''} La télé fait taper des mains : « On veut les notes ! ». Quand tu vois l'écran et que le salon est prêt, lance. Rien ne part sans toi.</p>
      {@render videoDevoilement()}
      {@render reponse()}
      <Button size="lg" class="w-full" disabled={occupe || !d.ecran} onclick={() => geste('partir')} data-geste="partir">C'est parti, on dévoile</Button>
      <Button variant="outline" class="w-full" disabled={occupe} onclick={() => geste('annuler')} data-geste="annuler">Revenir à l'émission</Button>
    {:else if phase === 'devoilement'}
      <p class="phrase">Le dévoilement passe à la télé, tout seul jusqu'au vainqueur.</p>
    {:else if phase === 'jumeaux'}
      <p class="phrase">La télé montre les jumeaux de vote.</p>
      <Button size="lg" class="w-full" disabled={occupe} onclick={() => geste('fin')} data-geste="fin">Fin de soirée</Button>
    {:else if phase === 'conclusion' && d.test}
      <p class="phrase">La soirée test est finie. Rien n'est parti ailleurs, et elle s'effacera toute seule.</p>
    {:else if phase === 'conclusion'}
      <p class="phrase">La soirée est finie. Dans quelques jours, quand les vrais résultats sont complets, saisis-les dans « À traiter » pour la clôturer.</p>
    {/if}
    {#if d.test && ['accueil', 'preparation'].includes(phase) && d.sans_telephone}
      <Button size="lg" variant="outline" class="h-auto w-full whitespace-normal" disabled={occupe} onclick={() => simuler('arriver')} data-simuler="arriver">Test : faire arriver les absents ({d.sans_telephone})</Button>
    {:else if d.test && phase === 'emission' && d.a_voter}
      <Button size="lg" variant="outline" class="h-auto w-full whitespace-normal" disabled={occupe} onclick={() => simuler('voter')} data-simuler="voter">Test : faire voter les autres ({d.a_voter})</Button>
    {/if}
    {#if !d.ecran && ['accueil', 'preparation_devoilement'].includes(phase)}
      <p class="phrase" data-sans-ecran>L'écran de la télé n'est pas ouvert sur le PC : voir « Dépannage ».</p>
    {/if}
    {#if erreur}<p class="rounded-xl border border-destructive/60 px-4 py-2 text-secondaire" role="alert">{erreur}</p>{/if}
  </div>
</section>
{/if}

<style>
  .compteurs { margin-top: 1rem; display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0.5rem; }
  .compteurs li { display: flex; align-items: center; gap: 0.6rem; color: var(--muted-foreground); line-height: 1.2; font-size: 0.9rem; }
  .compteurs strong { color: var(--foreground); font-weight: 600; }
  .compteurs small { font-size: 0.75rem; }
  .compteurs .plein :global(svg) { color: var(--primary); }
  .habillage { display: flex; flex: 1; align-items: center; gap: 0.5rem; min-width: 0; min-height: 2.75rem; }
  .habillage:focus-visible { outline: 3px solid color-mix(in oklab, var(--primary) 55%, transparent); border-radius: 0.5rem; }
  .prets { display: grid; gap: 0.1rem; font-size: 0.95rem; }
  .prets li { display: flex; align-items: center; gap: 0.7rem; min-height: 2rem; }
  .point { width: 0.6rem; height: 0.6rem; border-radius: 999px; border: 1.5px solid var(--muted-foreground); }
  .point.ok { border-color: var(--primary); background: var(--primary); }
  .phrase { max-width: 60ch; font-size: 0.95rem; }
  .deux { display: grid; grid-template-columns: 1fr 1fr; gap: 0.5rem; }
  @media (max-width: 26rem) { .compteurs li { flex-direction: column; align-items: flex-start; gap: 0.25rem; } }
</style>
