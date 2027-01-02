<script module>
  let langue = $state('deux')          // gardée d'une chanson à l'autre
</script>
<script>
  // Les écrans de note d'avant la 1.83, gardés au choix dans les Réglages (demande du propriétaire, 02/01/2027) :
  // « onglets » (1.72 à 1.82 : petit plus et « À télécharger » en haut à droite, onglets Ma note, Paroles, Infos) et
  // `historique` (jusqu'à la 1.71 : ni l'un ni l'autre). Mêmes règles qu'alors : on peut passer sans noter et retirer sa note.
  // Mêmes appels que EcranNote.svelte, plus `onretirer`.
  import { untrack } from 'svelte'
  import Drapeau from '$lib/Drapeau.svelte'
  import BoutonNu from '$lib/components/ui/button/bouton-nu.svelte'
  import { Button } from '$lib/components/ui/button/index.js'
  import { note } from '$lib/pays.js'
  import Paroles from '../Paroles.svelte'
  import Infos from '../Infos.svelte'
  import Plus from './Plus.svelte'
  import Precedent from './Precedent.svelte'
  let { chanson, chansons, notes, cran = 0.25, historique = false, precedent = null, aLire: lu = null, lecture = null, voulue = false, erreur = '', onecrire, onretirer, onvouloir, onpartir } = $props()
  const aLire = $derived(historique ? null : lu)
  const garde = untrack(() => notes[chanson.id] ?? {})
  let valeur = $state(garde.valeur ?? 10), commentaire = $state(garde.commentaire ?? ''), plus = $state(garde.plus ?? null)
  let touche = $state(false), aConfirmer = $state(false), occupe = false
  let volet = $state(untrack(() => lecture ?? 'note')), corps = $state()
  const allerVolet = (id) => { volet = id; corps?.scrollTo(0, 0) }
  const pas = (d) => { valeur = Math.max(0, Math.min(20, Math.round((valeur + d * cran) / cran) * cran)); touche = true; aConfirmer = false }
  let rang = $derived(chansons.findIndex((c) => c.id === chanson.id))
  async function partir(ou, sansNoter = false) {
    if (occupe) return
    // 1.46 : « Suivante » sans avoir bougé la note : le bouton demande de confirmer
    if (ou === 'suivante' && !touche && !notes[chanson.id] && !sansNoter) {
      if (!aConfirmer) { aConfirmer = true; return }
      touche = true
    }
    occupe = true
    const ok = !touche || await onecrire(chanson, { valeur, commentaire, ...(historique ? {} : { plus }) })
    occupe = false
    if (ok) onpartir(ou === 'suivante' && rang >= chansons.length - 1 ? 'liste' : ou)
  }
  // 1.9 : les voisines de la note en cours parmi les chansons déjà notées (juste au-dessus, juste en dessous)
  let voisins = $derived.by(() => {
    const autres = chansons.filter((c) => c.id !== chanson.id && notes[c.id]).map((c) => ({ c, note: notes[c.id].valeur }))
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
</script>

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

{#snippet titre()}
  <p class="text-secondaire text-muted-foreground">Chanson {chanson.ordre} sur {chansons.length}</p>
  <h2 class="text-titre font-light tracking-tight wrap-anywhere"><Drapeau pays={chanson.pays} code={chanson.code_pays} />{chanson.pays}</h2>
{/snippet}
{#snippet avant()}{#if precedent}<Precedent chanson={precedent} valeur={notes[precedent.id].valeur} commentaire={notes[precedent.id].commentaire} corriger={() => partir(precedent.id)} />{/if}{/snippet}

<div class="fixed inset-0 z-20 flex flex-col bg-background" role="dialog" aria-label="Noter {chanson.pays}" data-ecran-note={historique ? 'historique' : 'onglets'}>
  <div class="shrink-0 px-4 pt-[calc(1rem+env(safe-area-inset-top))]">
    {#if historique}{@render avant()}{@render titre()}
    {:else}
      <div class="flex items-start gap-3"><div class="min-w-0 flex-1">{@render titre()}</div>
        <Plus pays={chanson.pays} {plus} {voulue} onplus={(v) => { plus = v; touche = true; aConfirmer = false }} onvoulue={onvouloir} /></div>
    {/if}
    <p class="wrap-anywhere text-muted-foreground">{chanson.artiste}{chanson.titre ? ', ' + chanson.titre : ''}</p>
    {#if aLire}
      <div class="volets" role="tablist" aria-label="Sur cette chanson">
        {#each [['note', 'Ma note'], ...(aLire.texte.length ? [['paroles', 'Paroles']] : []), ...(aLire.infosOk ? [['infos', 'Infos']] : [])] as [id, nom] (id)}
          <BoutonNu class="nu-volet" role="tab" aria-selected={volet === id} onclick={() => allerVolet(id)} data-volet={id}>{nom}</BoutonNu>
        {/each}
      </div>
    {/if}
  </div>
  <div class="flex min-h-0 flex-1 flex-col overflow-y-auto overscroll-contain px-4 py-3" bind:this={corps} data-corps={volet}>
    {#if volet === 'paroles' && aLire}
      {#if aLire.francais}
        <div class="mb-4 flex flex-wrap gap-2" role="group" aria-label="Langue des paroles">
          {#each [['deux', 'Les deux'], ['fr', 'Français'], ['vo', 'Original']] as [id, nom] (id)}<BoutonNu class="nu-ancienne-langue" aria-pressed={langue === id} onclick={() => (langue = id)} data-langue={id}>{nom}</BoutonNu>{/each}
        </div>
      {/if}
      <Paroles donnees={aLire} {langue} />
    {:else if volet === 'infos' && aLire}<Infos donnees={aLire} pays={chanson.pays} />
    {:else}
    {#if !historique}{@render avant()}{/if}
    <!-- 1.9 (choix du propriétaire, visuel 6b) : la chanson en grande carte, entre ses voisines déjà notées -->
    <div class="my-auto">
      <p class={["reste mb-1 text-center text-petit text-muted-foreground", precedent && "serre", precedent && aLire && "hidden"]}>{voisins.dessus ? (voisins.plusHaut ? `${voisins.plusHaut} autre${voisins.plusHaut > 1 ? 's' : ''} plus haut` : 'Rien plus haut') : (voisins.notees ? 'Ta meilleure note pour l\'instant' : '')}</p>
      {#if voisins.dessus}{@render voisine(voisins.dessus)}{/if}
      <div class="carte-note" aria-live="polite">
        <span class="text-titre leading-none"><Drapeau pays={chanson.pays} code={chanson.code_pays} seul /></span>
        <span class="min-w-0 flex-1"><span class="block truncate font-semibold">{chanson.pays}</span></span>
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
      {#if notes[chanson.id]}<BoutonNu class="underline" onclick={onretirer}>Retirer ma note</BoutonNu>
      {:else if aConfirmer}Tu n'as pas bougé la note.&nbsp;<BoutonNu class="underline" onclick={() => partir('suivante', true)}>Passer sans noter</BoutonNu>
      {:else if !touche}Pas encore notée : bouge le curseur.{/if}
    </p>
    {/if}
  </div>
  <div class="socle">
      <div class="flex items-center gap-3">
        <BoutonNu class="nu-ancien-demi" aria-label="Un cran de moins" onclick={() => pas(-1)}>−</BoutonNu>
        <input type="range" min="0" max="20" step={cran} bind:value={valeur} style="--rempli: {valeur * 5}%" oninput={() => { touche = true; aConfirmer = false }} aria-label="Note sur 20" class="curseur min-w-0 flex-1" />
        <BoutonNu class="nu-ancien-demi" aria-label="Un cran de plus" onclick={() => pas(1)}>+</BoutonNu>
        {#if volet !== 'note'}<span class="chiffre min-w-14 shrink-0 text-right text-titre leading-none" aria-live="polite" data-note-bas>{note(valeur)}</span>{/if}
      </div>
    {#if erreur}<p class="mt-2 text-secondaire text-destructive" role="alert">{erreur}</p>{/if}
    {#if volet !== 'note' && aConfirmer}<p class="mt-2 text-petit text-muted-foreground">Tu n'as pas bougé la note.&nbsp;<BoutonNu class="underline" onclick={() => partir('suivante', true)}>Passer sans noter</BoutonNu></p>{/if}
    <div class="mt-2 grid grid-cols-2 gap-2">
      <Button variant="outline" size="lg" onclick={() => partir('liste')}>Retour à la liste</Button>
      <BoutonNu class="nu-ancien-suivante" onclick={() => partir('suivante')} data-suite>{aConfirmer ? `Laisser ${note(valeur)} ? Confirmer` : rang >= chansons.length - 1 ? 'Terminer' : 'Suivante'}</BoutonNu>
    </div>
  </div>
</div>

<style>
  /* 1.9 : écran de notation façon 6b */
  .carte-note { display: flex; align-items: center; gap: 0.8rem; margin: 0.4rem 0; border-radius: 1.1rem; padding: 0.8rem 1rem;
    background: color-mix(in oklab, var(--primary) 22%, var(--background)); border: 2px solid var(--primary);
    box-shadow: 0 0 1.8rem color-mix(in oklab, var(--primary) 25%, transparent); }
  .mot { display: block; max-height: 2.6em; overflow: hidden; margin-top: 0.1rem; line-height: 1.3; font-style: italic; color: #e4d8d1; overflow-wrap: anywhere; }
  @media (max-height: 700px) { .mot { max-height: 1.3em; } .carte-note { padding-block: 0.3rem; } .reste.serre, .mot.egale { display: none; } }      /* petit téléphone : les boutons restent à l'écran */
  .voisine { display: flex; align-items: center; gap: 0.7rem; min-height: 3.4rem; margin: 0.3rem 0; border-radius: 0.9rem; padding: 0.4rem 0.9rem;
    background: var(--card); border: 1px solid var(--border); }
  /* 1.74 : les onglets, et le bas qui ne bouge pas */
  .volets { display: grid; grid-auto-columns: minmax(0, 1fr); grid-auto-flow: column; gap: 0.25rem; margin-top: 0.75rem; border-radius: 0.9rem; background: var(--card); padding: 0.25rem; }
  :global(.nu-volet) { min-height: 2.75rem; border-radius: 0.7rem; font-size: 0.95rem; font-weight: 600; }
  :global(.nu-volet[aria-selected="true"]) { background: var(--primary); color: var(--primary-foreground); }
  :global(.nu-volet):focus-visible { outline: 2px solid var(--foreground); outline-offset: 2px; }
  .socle { flex: none; border-top: 1px solid var(--border); background: var(--background); padding: 0.75rem 1rem calc(1rem + env(safe-area-inset-bottom)); }
  :global(.nu-ancien-demi) { width: 3.25rem; height: 3.25rem; border-radius: 999px; border: 1px solid var(--border); font-size: 1.6rem; font-weight: 300; }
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
  :global(.nu-ancien-suivante) { min-height: 2.75rem; border-radius: 0.6rem; background: #8f6ad8; color: #fff; font-size: 1rem; font-weight: 500; }
  :global(.nu-ancien-suivante):active { transform: translateY(1px); }
  :global(.nu-ancien-suivante):focus-visible { outline: 3px solid color-mix(in oklab, #8f6ad8 50%, transparent); outline-offset: 2px; }
  :global(.nu-ancienne-langue) { min-height: 2.75rem; border-radius: 999px; border: 1px solid var(--border); padding: 0 1rem; font-size: 0.9rem; }
  :global(.nu-ancienne-langue[aria-pressed="true"]) { border-color: var(--primary); background: color-mix(in oklab, var(--primary) 22%, var(--background)); }
  :global(.nu-ancienne-langue):focus-visible { outline: 2px solid var(--primary); outline-offset: 2px; }
</style>
