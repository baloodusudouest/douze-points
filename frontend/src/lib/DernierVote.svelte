<script>
  // Le dernier vote du public, joué sur la télé (pages/Devoilement.svelte) et sur les téléphones (invite/Spectacle.svelte)
  // au dernier pas du public, à la place du tableau.
  // 1.7.0 (choix du propriétaire du 19/11/2026, comme à la finale de l'Eurovision Asia 2026) : au centre l'échelle des places ;
  // à gauche le pays en tête, « En tête » ; à droite le dernier pays, « + X points pour gagner », qui monte l'échelle :
  // très vite, puis lentement de la 6e à la 2e place, 2 secondes d'arrêt à « + 1 point », puis d'un coup jusqu'à son
  // total s'il dépasse le premier. S'il ne passe pas devant : il s'arrête où il est, « + X » disparaît et « Vainqueur »
  // se pose sur le premier.
  // 1.8.0 (choix du propriétaire du 20/11/2026) : « les pays en lice ». D'abord tous les pays se posent sur l'échelle, un par
  // un ; les autres pays n'ont que leur drapeau (nom et drapeau pour le pays en tête et pour le dernier pays). Puis le
  // dernier pays entre à sa place après le jury et monte. Quand il dépasse : « Vainqueur » et son avance « + 3 points ».
  // Égalité au sommet : « Égalité », le vainqueur est celui du classement de la soirée (`gagnant`). Trop de pays pour la
  // hauteur : l'échelle est coupée en deux (moitié haute à gauche, moitié basse à droite).
  // Les calculs sont dans lib/dernier.js (testés seuls).
  import { GH, rangeesDe } from './coeurs.js'
  import Remontee from './Remontee.svelte'
  import Donneurs from './Donneurs.svelte'
  import { remontee } from './decors.js'
  import Drapeau from '$lib/Drapeau.svelte'
  import { onDestroy, untrack } from 'svelte'
  import { Tween, prefersReducedMotion } from 'svelte/motion'
  import { cubicOut } from 'svelte/easing'
  import { avance, caseDe, colonnes, dureeEntree, caler, place, placesAutres, plan, pourGagner, premier, RYTHME } from '$lib/dernier.js'

  // chansons : [{ id, pays, code_pays, ordre }] ; totaux : { id: total après ce pas } ; dernier : l'id du dernier pays ;
  // gain : ses points à ce pas ; ordre : ids pour départager une égalité ; gagnant : le vainqueur du classement de la
  // soirée (facultatif) ; anime : false = état final direct (rechargement, téléphone arrivé en retard, Revenir) ;
  // compact : téléphone en portrait ; rythme : la part de chaque étape (lib/dernier.js).
  // 1.41 : entreeMs (les pays en lice) et remonteeMs (la remontée jusqu'à la victoire) sont fixes, donnés par le serveur
  // d'après les repères de la musique du dévoilement ; onfini() est appelé à la victoire.
  // 1.86 : chaque étape part à son heure, comptée depuis `debut` (Date.now() ; 0 : maintenant) : un ordinateur lent saute des images, il ne
  // prend plus de retard sur la musique. `finir` : la victoire tout de suite (le podium arrive).
  // 1.11.0 : ondepasse() est appelé une fois par pays dépassé, au début de l'étape qui le dépasse (les sons de la télé
  // suivent ainsi l'animation, même accélérée : aucun minuteur à part).
  let { chansons, totaux, dernier, gain, ordre, gagnant = null, anime = true, compact = false, entreeMs = 0, remonteeMs = 0,
        onfini = () => {}, ondepasse = () => {},
        debut = 0, finir = false, rythme = RYTHME, coeurs = false, donneurs = [], soireeId = 0, jauge = $bindable(null) } = $props()

  const parId = $derived(Object.fromEntries(chansons.map((c) => [c.id, c])))
  const autres = $derived(chansons.filter((c) => c.id !== dernier).map((c) => totaux[c.id]))
  const tete = $derived(premier(totaux, dernier, ordre))
  const depart = $derived(totaux[dernier] - gain)
  const arrivee = $derived(totaux[dernier])
  const le_plan = $derived(caler(plan(depart, arrivee, autres, rythme), remonteeMs))
  const nb = $derived(chansons.length)
  // Les autres pays, du premier au dernier (à égalité, l'ordre du classement)
  const rangs = $derived.by(() => {
    const i = Object.fromEntries(ordre.map((id, k) => [id, k]))
    return chansons.filter((c) => c.id !== dernier).map((c) => c.id)
      .sort((a, b) => totaux[b] - totaux[a] || (i[a] ?? 0) - (i[b] ?? 0))
  })
  const egalite = $derived(tete !== null && arrivee === totaux[tete])
  const vainqueurFinal = $derived(gagnant ?? (le_plan.gagne || le_plan.deja ? dernier : tete))

  // ---- le déroulé : entrée des drapeaux, puis un seul nombre animé (le total affiché du dernier pays)
  let phase = $state('entree')    // entree → montee → fin
  let affiche = $state(0)         // total affiché
  let duree = $state(0)           // durée du compteur pour l'étape en cours
  let minuteur
  let lance = false
  const vite = $derived((entreeMs || 3900) / 3900)       // l'entrée à plein temps : 2,5 s de drapeaux, puis 1,4 s d'attente
  const pasEntree = $derived(nb > 1 ? Math.round(dureeEntree(nb - 1, 120 * vite, 2500 * vite) / (nb - 1)) : 0)

  let origine = 0
  const quand = (ms, f) => { clearTimeout(minuteur); minuteur = setTimeout(f, Math.max(0, origine + ms - Date.now())) }      // `ms` : depuis le début des pays en lice
  function victoire() { clearTimeout(minuteur); if (phase === 'fin') return; duree = 0; affiche = arrivee; phase = 'fin'; onfini() }
  function jouer(i, a) {
    if (i >= le_plan.etapes.length) { victoire(); return }
    const e = le_plan.etapes[i], suite = a + e.duree + e.pause
    const avant = le_plan.deja ? 1 : place(affiche, autres)
    duree = Math.max(0, Math.min(e.duree, origine + a + e.duree - Date.now()))
    affiche = e.total
    const apres = le_plan.deja ? 1 : place(affiche, autres)
    for (let k = apres; k < avant; k++) ondepasse()
    quand(suite, () => jouer(i + 1, suite))
  }
  $effect(() => {
    if (lance) return
    lance = true
    if (!anime || prefersReducedMotion.current) {
      duree = 0; affiche = arrivee; phase = 'fin'
      if (anime) onfini()
      return
    }
    origine = debut && Math.abs(Date.now() - debut) < 60000 ? Math.min(debut, Date.now()) : Date.now()
    affiche = depart; duree = 0; phase = 'entree'
    const total = entreeMs || 3900
    const entree = Math.min(total - 200, dureeEntree(nb - 1, 120 * vite, 2500 * vite) + Math.round(500 * vite))
    quand(entree, () => {
      phase = 'montee'
      // le temps de voir le point de départ : la remontée commence pile à la fin de l'entrée ; sans point gagné, on
      // attend quand même la victoire (la musique, elle, ne change pas)
      if (!le_plan.etapes.length) quand(total + remonteeMs, victoire)
      else quand(total, () => jouer(0, total))
    })
  })
  $effect(() => { if (finir && lance) untrack(victoire) })
  onDestroy(() => clearTimeout(minuteur))

  const termine = $derived(phase === 'fin')
  const entree = $derived(phase === 'entree')
  const placeDernier = $derived(entree ? nb + 1 : termine ? (vainqueurFinal === dernier ? 1 : place(arrivee, autres))
    : (le_plan.deja ? 1 : place(affiche, autres)))
  const placeDe = $derived(placesAutres(rangs, placeDernier))
  // 1.43.2 (demande du propriétaire du 24/12/2026) : le nombre au centre et « points pour gagner » suivent le même compteur : un
  // point de plus d'un côté, un de moins de l'autre (avant : le second sautait à la valeur de l'étape suivante)
  const compteur = new Tween(0, { easing: cubicOut })
  $effect(() => { compteur.set(affiche, { duration: duree }) })
  const points = $derived(Math.round(compteur.current))
  const manque = $derived(pourGagner(points, tete === null ? -Infinity : totaux[tete]))
  const vainqueur = $derived(termine ? vainqueurFinal : null)
  const ecart = $derived(tete === null ? 0 : avance(arrivee, totaux[tete]))

  // ---- la mise en page : une ou deux colonnes selon la hauteur disponible
  let hauteur = $state(0)
  const cols = $derived(colonnes(nb, hauteur, compact ? 22 : 30))
  const lignes = $derived(cols === 2 ? Math.ceil(nb / 2) : nb)
  const caseP = (p) => caseDe(p, nb, cols)
  // en face du numéro : même marge haute et basse que l'échelle (0,35rem)
  const haut = (p) => { const k = caseP(p); return `calc(0.35rem + (100% - 0.7rem) * ${(k.rang - 0.5) / k.lignes})` }
  const echelleA = $derived(Array.from({ length: lignes }, (_, i) => i + 1))
  const echelleB = $derived(cols === 2 ? Array.from({ length: nb - lignes }, (_, i) => lignes + i + 1) : [])
  const prise = (p) => (!entree && p === placeDernier) || (tete !== null && p === placeDe[tete])
  const numero = (p) => String(p).padStart(2, '0')
  // les drapeaux des autres pays (ni le pays en tête ni le dernier), avec leur ordre d'entrée
  const drapeaux = $derived(rangs.slice(1).map((id, k) => ({ id, c: parId[id], place: placeDe[id], retard: (k + 1) * pasEntree })))
  const dernierCol = $derived(caseP(Math.min(placeDernier, nb)).col)

  // 1.50 (choix du propriétaire du 25/12/2026) : sur la télé, le drapeau du dernier pays est entier, tout en bas, et grandit d'une
  // rangée de cœurs à la fois (lib/Fond.svelte, qui lit `jauge`) vers la ligne d'or du premier. Deux repères seulement : le premier,
  // et le prochain pays à dépasser. Même déroulé, mêmes temps.
  const ligne = $derived(tete === null ? null : totaux[tete])
  const maxi = $derived(Math.max(10, arrivee, ligne ?? 0))
  const rang = (pts) => rangeesDe(pts, maxi)
  $effect(() => { if (coeurs) jauge = { rangees: entree ? 0 : rang(compteur.current), ligne: ligne === null ? null : rang(ligne) } })
  const prochain = $derived(entree || termine ? null : rangs.slice(1).filter((id) => totaux[id] > points).at(-1) ?? null)
  const taille = (nom) => `font-size: min(11vh, 6.4vw, ${(96 / Math.max(8, nom.length)).toFixed(2)}vw)`       // un nom long rétrécit, jamais coupé

  const COULEURS = ['#e5559f', '#f2ece2', '#a98fd8', '#ffd84d', '#7f9cc4', '#8fae6b']
  const cotillons = Array.from({ length: compact ? 45 : 90 }, (_, i) => ({
    gauche: Math.random() * 100, retard: Math.random() * 1.8, duree: 2.6 + Math.random() * 2.4, couleur: COULEURS[i % COULEURS.length],
    largeur: 5 + Math.random() * 6, tourne: Math.random() * 360, rond: i % 4 === 0,
  }))
</script>

{#if coeurs && remontee() && !termine}
  <!-- 1.51 : la remontée de l'édition ; la victoire, elle, reste celle de tous les habillages -->
  <Remontee genre={remontee()} {rangs} {parId} {totaux} {dernier} {tete} {entree} {pasEntree} {anime} points={compteur.current} {manque} />
{:else if coeurs}
<div class="grande" role="group" aria-label="Le dernier vote du public">
  {#if tete !== null && !termine}
    <p class="repere carte tete" style="bottom: {100 * (rang(ligne) + 0.5) / GH}%"><Drapeau pays={parId[tete].pays} code={parId[tete].code_pays} seul /><span class="nom">{parId[tete].pays}</span><b class="points">{ligne}</b></p>
  {/if}
  {#if prochain !== null}
    <p class="repere carte prochain" style="bottom: {100 * (Math.min(rang(totaux[prochain]), rang(ligne) - 1) + 0.5) / GH}%"><span class="mot">à dépasser</span><Drapeau pays={parId[prochain].pays} code={parId[prochain].code_pays} seul /><span class="nom">{parId[prochain].pays}</span><b class="points">{totaux[prochain]}</b></p>
  {/if}
  <div class="milieu carte dernier-pays" class:gagne={termine} class:monte={!entree && !termine} data-trou>
    {#if entree}
      <p class="titre-tele pays" style={taille('Les pays en lice')}>Les pays en lice</p>
      <p class="suite">Il reste un pays à appeler.</p>
    {:else if termine && vainqueur !== null}
      <p class="titre-tele vainqueur" style="font-size: min(20vh, 10vw, {(118 / Math.max(8, parId[vainqueur].pays.length)).toFixed(2)}vw)">{parId[vainqueur].pays}</p>
      <p class="suite or-tele">remporte la soirée avec {totaux[vainqueur]} points</p>
      {#if vainqueur === dernier && ecart > 0}<p class="suite">+ {ecart} {ecart > 1 ? 'points' : 'point'} d'avance</p>{:else if egalite}<p class="suite">à égalité de points</p>{/if}
      <!-- 1.54.0 : le dernier pays n'a pas eu l'écran des autres : s'il gagne, ceux qui lui ont mis 12 sont ici, sous son total -->
      {#if vainqueur === dernier}<Donneurs gens={donneurs} {soireeId} retard={600} large={60} />{/if}
    {:else}
      <p class="titre-tele pays" style={taille(parId[dernier].pays)}>{parId[dernier].pays}</p>
      <p class="titre-tele nombre points">{points}</p>
      <p class="suite">{#if manque > 0}encore <span class="or-tele etiquette manque">{manque}</span> pour gagner{:else}<span class="or-tele">en tête !</span>{/if}</p>
    {/if}
  </div>
</div>
{:else}
<div class="dernier" class:compact class:deux={cols === 2} role="group" aria-label="Le dernier vote du public">
  <p class="titre">{entree ? 'Les pays en lice' : 'Le dernier vote du public'}</p>
  <div class="scene" bind:clientHeight={hauteur}>
    <!-- colonne de gauche : le pays en tête et les drapeaux de la moitié haute (ou de tous, en une colonne) -->
    <div class="cote gauche">
      {#each drapeaux.filter((f) => caseP(f.place).col === 0) as f (f.id)}
        <span class="drapeau-seul" class:entre={anime} style="top: {haut(f.place)}; animation-delay: {f.retard}ms"
              title="{f.c.pays}, {f.place}e" aria-hidden="true"><Drapeau pays={f.c.pays} code={f.c.code_pays} seul /></span>
      {/each}
      {#if tete !== null}
        {@const c = parId[tete]}
        <div class="carte tete" style="top: {haut(placeDe[tete])}">
          {#if vainqueur === tete}<span class="etiquette vainqueur">Vainqueur</span>
          {:else if placeDe[tete] === 1 && !termine}<span class="etiquette tete">En tête</span>{/if}
          <span class="nom">{c.pays}</span><span class="drap"><Drapeau pays={c.pays} code={c.code_pays} seul /></span><span class="points chiffre">{totaux[tete]}</span>
        </div>
      {/if}
    </div>

    <ol class="echelle" aria-hidden="true">
      {#each echelleA as p}<li class:prise={prise(p)}>{numero(p)}</li>{/each}
    </ol>

    <!-- le dernier pays : à droite de l'échelle (ou entre les deux échelles) -->
    <div class="cote droite" class:vers-b={cols === 2 && dernierCol === 1}>
      {#if parId[dernier] && !entree}
        {@const c = parId[dernier]}
        <div class="carte dernier-pays" class:vient={anime} style="top: {haut(Math.min(placeDernier, nb))}">
          {#if vainqueur === dernier}
            <span class="etiquettes"><span class="etiquette vainqueur">Vainqueur</span>{#if ecart > 0}<span class="etiquette manque">+ {ecart} {ecart > 1 ? 'points' : 'point'}</span>{/if}</span>
          {:else if termine && egalite}<span class="etiquettes"><span class="etiquette manque">Égalité</span></span>
          {:else if !termine && manque > 0}<span class="etiquettes"><span class="etiquette manque">+ {manque} {compact ? 'pts' : manque > 1 ? 'points' : 'point'} pour gagner</span></span>{/if}
          <span class="points chiffre">{points}</span><span class="drap"><Drapeau pays={c.pays} code={c.code_pays} seul /></span><span class="nom">{c.pays}</span>
        </div>
      {/if}
    </div>

    {#if cols === 2}
      <ol class="echelle" aria-hidden="true">
        {#each echelleB as p}<li class:prise={prise(p)}>{numero(p)}</li>{/each}
      </ol>
      <div class="cote droite-b">
        {#each drapeaux.filter((f) => caseP(f.place).col === 1) as f (f.id)}
          <span class="drapeau-seul" class:entre={anime} style="top: {haut(f.place)}; animation-delay: {f.retard}ms"
                title="{f.c.pays}, {f.place}e" aria-hidden="true"><Drapeau pays={f.c.pays} code={f.c.code_pays} seul /></span>
        {/each}
      </div>
    {/if}
  </div>

  {#if termine && vainqueur !== null}
    <p class="sr-only" aria-live="polite">Vainqueur : {parId[vainqueur].pays}, {totaux[vainqueur]} points{vainqueur === dernier && ecart ? `, ${ecart} points d'avance` : ''}.</p>
    {#if !prefersReducedMotion.current}
      <div class="cotillons" aria-hidden="true">
        {#each cotillons as k}
          <i style="left: {k.gauche}%; width: {k.largeur}px; height: {k.rond ? k.largeur : k.largeur * 1.8}px; background: {k.couleur}; border-radius: {k.rond ? '50%' : '1px'}; animation-duration: {k.duree}s; animation-delay: {k.retard}s; --tourne: {k.tourne}deg"></i>
        {/each}
      </div>
    {/if}
  {/if}
</div>
{/if}

<style>
  .grande { position: absolute; inset: 0; color: var(--e-texte,#fffaf2); }
  .grande .milieu { position: absolute; left: 50%; top: 50%; display: block; width: max-content; min-width: 32vw; max-width: 62vw; height: auto; transform: translate(-50%, -50%); background: none; box-shadow: none; border-radius: 0; color: inherit; font-weight: 400; text-align: center; transition: width 0.4s; }
  .grande .milieu.gagne { min-width: 54vw; max-width: 80vw; }
  .grande .pays, .grande .vainqueur { white-space: nowrap; }
  .grande .milieu.monte { top: 24.5vh; }
  .grande .vainqueur { animation: battre 0.85s cubic-bezier(0.2, 0.8, 0.2, 1) 5 both; }
  .grande .milieu .nombre { display: block; height: auto; min-width: 0; padding: 0; background: none; border-radius: 0; font-size: 21vh; line-height: 1; font-variant-numeric: tabular-nums; }
  .grande .suite { font-size: clamp(1rem, 4vh, 2.8rem); }
  .grande .etiquette.manque { padding: 0; background: none; color: var(--e-or,#ffc93c); font-size: 1em; font-variant-numeric: tabular-nums; }
  .grande .repere { left: 3.4vw; right: auto; top: auto; gap: 0.7vw; height: auto; padding: 0.6vh 1.3vw; transform: translateY(50%); background: color-mix(in srgb, var(--e-clairiere, #12060f) 90%, transparent); box-shadow: none; color: var(--e-texte,#fffaf2); font-weight: 400; font-size: 4.2vh; transition: bottom 0.32s cubic-bezier(0.3, 0.7, 0.3, 1); }
  .grande .repere.prochain { left: auto; right: 3.4vw; } .prochain .mot { color: #ff8fc4; }
  .grande .repere .nom { padding: 0; }
  .grande .repere .points { display: inline; min-width: 0; height: auto; padding: 0; background: none; font-size: 1em; font-weight: 700; }
  @keyframes battre { 0% { transform: scale(1.07); } 60%, 100% { transform: none; } }
  @media (prefers-reduced-motion: reduce) { .grande .vainqueur { animation: none; } }
  .dernier { --jaune: #ffd84d; --carte: #f6f0ff; --encre: #1b1035; --echelle-l: clamp(2.8rem, 6vw, 4.5rem);
    position: relative; display: flex; flex-direction: column; height: 100%; min-height: 0; overflow: hidden; padding: 0.4rem 0.5rem 0.8rem; }
  .compact { --echelle-l: 2.3rem; padding: 0.2rem 0.1rem 0.4rem; }
  .titre { margin: 0 0 0.3rem; text-align: center; font-size: clamp(0.95rem, 3.2vh, 1.4rem); font-weight: 300; color: var(--primary); }
  .scene { position: relative; display: grid; flex: 1; min-height: 0; padding-top: max(1.8rem, 6vh);
    grid-template-columns: minmax(0, 1fr) var(--echelle-l) minmax(0, 1fr); gap: clamp(0.4rem, 1.5vw, 1.2rem); }
  .compact .scene { gap: 0.3rem; padding-top: 1.6rem; }
  .deux .scene { grid-template-columns: minmax(0, 0.8fr) var(--echelle-l) minmax(0, 1.4fr) var(--echelle-l) minmax(0, 0.8fr); }
  .echelle { display: flex; flex-direction: column; border-radius: 999px; padding: 0.35rem 0;
    background: linear-gradient(180deg, #e5559f, #8f6ad8 70%, #5b3fb0); box-shadow: 0 0 2.5rem rgba(229, 85, 159, 0.25); }
  .echelle li { display: grid; flex: 1; min-height: 0; place-items: center; color: rgba(255, 255, 255, 0.92); font-weight: 700;
    font-size: clamp(0.5rem, min(2.2vh, 1.6vw), 1.05rem); font-variant-numeric: tabular-nums; }
  .compact .echelle li { font-size: clamp(0.5rem, 1.8vh, 0.8rem); }
  .echelle li.prise { position: relative; }
  .echelle li.prise::after { content: ''; position: absolute; inset: 8% 14%; border: 2px solid #fff; border-radius: 999px; }
  .cote { position: relative; min-width: 0; }
  .carte { position: absolute; display: flex; align-items: center; max-width: 100%; height: clamp(1.9rem, 6.5vh, 3.4rem);
    transform: translateY(-50%); border-radius: 999px; background: var(--carte); color: var(--encre); font-weight: 700;
    font-size: clamp(0.75rem, 2.6vh, 1.5rem); box-shadow: 0 0.4rem 1.4rem rgba(0, 0, 0, 0.35); transition: top 0.32s cubic-bezier(0.3, 0.7, 0.3, 1), left 0.4s, right 0.4s; z-index: 2; }
  .compact .carte { height: 2rem; font-size: 0.78rem; }
  .deux .carte { height: clamp(1.7rem, 5vh, 2.8rem); }
  .gauche .carte { right: 0; padding-left: 0.9em; }
  .droite .carte { left: 0; padding-right: 0.9em; }
  /* en deux colonnes, la carte du dernier pays se colle à l'échelle de droite quand sa place y est */
  .droite.vers-b .carte { left: auto; right: 0; }
  .carte .nom { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; padding: 0 0.6em; }
  .carte .drap { flex-shrink: 0; font-size: 1.35em; line-height: 1; }
  .carte .points { display: grid; flex-shrink: 0; height: 100%; min-width: 2.7em; place-items: center; padding: 0 0.5em; background: var(--jaune);
    font-size: 1.15em; font-variant-numeric: tabular-nums; }
  .gauche .carte .points { border-radius: 0 999px 999px 0; margin-left: 0.4em; }
  .droite .carte .points { border-radius: 999px 0 0 999px; margin-right: 0.4em; }
  .etiquettes { position: absolute; bottom: calc(100% + 0.25rem); left: 1.5em; display: flex; gap: 0.35em; white-space: nowrap; }
  .droite.vers-b .etiquettes { left: auto; right: 1.5em; }
  .etiquette { border-radius: 999px; padding: 0.1em 0.8em; font-size: 0.72em; font-weight: 700; letter-spacing: 0.04em; }
  .gauche .etiquette { position: absolute; bottom: calc(100% + 0.25rem); right: 1.5em; white-space: nowrap; }
  .etiquette.tete, .etiquette.vainqueur { background: #e5559f; color: #fff; }
  .etiquette.vainqueur { animation: briller 1.2s ease-in-out infinite alternate; }
  .etiquette.manque { background: var(--jaune); color: var(--encre); }
  /* les autres pays : le drapeau seul, posé contre l'échelle */
  .drapeau-seul { position: absolute; display: grid; place-items: center; width: clamp(1.5rem, 4.6vh, 2.5rem); aspect-ratio: 1;
    transform: translateY(-50%); border-radius: 999px; background: var(--muted); border: 1px solid var(--border);
    font-size: clamp(0.85rem, 2.6vh, 1.4rem); line-height: 1; transition: top 0.32s cubic-bezier(0.3, 0.7, 0.3, 1); }
  .deux .drapeau-seul { width: clamp(1.3rem, 3.4vh, 2rem); font-size: clamp(0.75rem, 2vh, 1.1rem); }
  .gauche .drapeau-seul { right: 0; }
  .droite-b .drapeau-seul { left: 0; }
  .drapeau-seul.entre { animation: entrer 0.5s cubic-bezier(0.2, 0.8, 0.2, 1) both; }
  .droite-b .drapeau-seul.entre { animation-name: entrer-b; }
  @keyframes entrer { from { opacity: 0; transform: translate(-3rem, -50%) scale(0.5); } to { opacity: 1; transform: translate(0, -50%); } }
  @keyframes entrer-b { from { opacity: 0; transform: translate(3rem, -50%) scale(0.5); } to { opacity: 1; transform: translate(0, -50%); } }
  .carte.vient { animation: venir 0.6s cubic-bezier(0.2, 0.8, 0.2, 1) both; }
  @keyframes venir { from { opacity: 0; transform: translate(3rem, -50%); } to { opacity: 1; transform: translate(0, -50%); } }
  @keyframes briller { from { box-shadow: 0 0 0 rgba(229, 85, 159, 0); } to { box-shadow: 0 0 1.2rem rgba(229, 85, 159, 0.9); } }
  .cotillons { pointer-events: none; position: absolute; inset: 0; overflow: hidden; }
  .cotillons i { position: absolute; top: -4vh; opacity: 0; animation: tomber linear infinite; }
  @keyframes tomber { 0% { opacity: 1; transform: translateY(0) rotate(var(--tourne)); } 100% { opacity: 1; transform: translateY(108vh) rotate(calc(var(--tourne) + 540deg)); } }
  @media (prefers-reduced-motion: reduce) { .carte, .drapeau-seul { transition: none; } .etiquette.vainqueur, .drapeau-seul.entre, .carte.vient { animation: none; } }
</style>
