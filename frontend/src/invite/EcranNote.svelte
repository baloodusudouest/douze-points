<script module>
  let langue = $state('deux')          // gardée d'une chanson à l'autre
</script>
<script>
  // 1.83 (maquette « Fusion » validée par le propriétaire le 02/01/2027) : l'écran de note. De haut en bas : la chanson d'avant et les paroles ;
  // la chanson ; ses deux voisines (ou les paroles, ou le petit plus) ; la bande ; la note ; le mot et deux icônes ; la liste et la suivante.
  // Règle du propriétaire : aucune note proposée d'avance, aucune note à retirer, et « Suivante » attend une note.
  // Un écran par chanson (Invite.svelte le remonte à chaque changement) ; ce qui est écrit ici n'est envoyé qu'en partant.
  import { onDestroy, untrack } from 'svelte'
  import ChevronRight from '@lucide/svelte/icons/chevron-right'
  import Check from '@lucide/svelte/icons/check'
  import Download from '@lucide/svelte/icons/download'
  import Menu from '@lucide/svelte/icons/menu'
  import TextIcon from '@lucide/svelte/icons/text-align-start'
  import ThumbsUp from '@lucide/svelte/icons/thumbs-up'
  import X from '@lucide/svelte/icons/x'
  import Drapeau from '$lib/Drapeau.svelte'
  import BoutonNu from '$lib/components/ui/button/bouton-nu.svelte'
  import { note } from '$lib/pays.js'
  import { devant, enPlace, places } from '$lib/rang.js'
  import { RAISONS, direPlus } from '$lib/plus.js'
  import Bande from './Bande.svelte'
  import Reglage from './Reglage.svelte'
  import Paroles from './Paroles.svelte'
  import Infos from './Infos.svelte'
  import Revoir from './Revoir.svelte'
  // `brouillon` : un mot ou un petit plus laissés sans note. `onecrire(chanson, note)` rend vrai si c'est enregistré.
  // `onpartir(ou, brouillon)` : 'suivante', 'liste' ou l'identifiant d'une chanson. `permis()` : faux si le vote est parti
  let { chanson, chansons, notes, cran = 0.25, precedent = null, aLire = null, lecture = null, voulue = false, brouillon = null, erreur = '', permis, onecrire, onvouloir, onpartir } = $props()

  const garde = untrack(() => notes[chanson.id] ?? brouillon ?? {})
  let valeur = $state(untrack(() => notes[chanson.id]?.valeur ?? null))
  let mot = $state(garde.commentaire ?? ''), plus = $state(garde.plus ?? null)
  let touche = false
  let zone = $state(untrack(() => lecture))          // null : les voisines ; 'paroles', 'infos' : à lire ; 'plus' : le petit plus
  let ecrit = $state(false), occupe = $state(false), revoir = $state(null)
  let bande = $state(), message = $state(''), minuterie
  onDestroy(() => clearTimeout(minuterie))

  let rang = $derived(chansons.findIndex((c) => c.id === chanson.id)), suivante = $derived(chansons[rang + 1] ?? null)
  let ici = $derived({ ...enPlace(chanson, { valeur, plus }), valeur })
  let autres = $derived(places(chansons, notes, chanson.id))
  let voisines = $derived.by(() => {
    const moi = { ...ici, valeur: valeur ?? 10 }
    return [autres.find((x) => devant(moi, x) < 0) ?? null, autres.findLast((x) => devant(x, moi) < 0) ?? null]
  })
  // sans français connu, il n'y a que l'original
  let lire = $derived(aLire ? [...(aLire.texte.length ? ['paroles'] : []), ...(aLire.infosOk ? ['infos'] : [])] : [])

  let onglets = $derived(!aLire ? [] : [...(!aLire.texte.length ? [] : aLire.francais ? [['vo', 'Original'], ['fr', 'Français'], ['deux', 'Les deux']] : [['vo', 'Paroles']]), ...(aLire.infosOk ? [['infos', 'Infos']] : [])])
  let onglet = $derived(zone === 'infos' ? 'infos' : aLire?.francais ? langue : 'vo')
  function choisir(id) { if (id === 'infos') zone = 'infos'; else { zone = 'paroles'; if (aLire.francais) langue = id } }

  function dire(texte) { message = texte; clearTimeout(minuterie); minuterie = setTimeout(() => (message = ''), 2200) }
  function regler(v) { valeur = v; touche = true }
  function basculer(r) { if (!permis()) return; const l = plus ?? []; const x = l.includes(r) ? l.filter((y) => y !== r) : [...l, r]; plus = x.length ? x : null; touche = true }
  function ouvrirPlus() { if (zone !== 'plus' && !permis()) return; zone = zone === 'plus' ? null : 'plus' }
  async function vouloir() { const oui = !voulue; if (await onvouloir(oui)) dire(oui ? 'Ajoutée à ta liste à télécharger' : 'Retirée de ta liste') }
  async function partir(ou) {
    if (occupe) return
    if (ou === 'suivante' && valeur === null) { dire(`Note ${chanson.pays} pour continuer`); bande?.montrer(); return }
    occupe = true
    const garder = touche && valeur === null && (mot.trim() || plus) ? { commentaire: mot, plus } : null
    const ok = !touche || valeur === null || await onecrire(chanson, { valeur, commentaire: mot, plus })
    occupe = false
    if (ok) { touche = false; onpartir(ou, garder) }
  }
  const debutSaisie = (ev) => { if (!permis()) { ev.currentTarget.blur(); return } message = ''; ecrit = true }
  const finSaisie = (ev) => { ecrit = false; ev.currentTarget.scrollTop = 0 }
  // le mot d'une voisine : autant de lignes entières que la place en laisse, et « Lire » s'il est coupé
  function tenir(p) {
    const mesurer = () => {
      p.style.webkitLineClamp = p.style.maxHeight = ''; p.classList.remove('coupe'); p.parentElement.classList.remove('trop')
      const coupe = p.scrollHeight > p.clientHeight + 1
      p.parentElement.classList.toggle('trop', coupe)          // « Lire » prend sa place d'abord
      if (coupe) { const n = Math.max(1, Math.floor(p.clientHeight / 19)); p.style.webkitLineClamp = n; p.style.maxHeight = `${n * 19}px`; p.classList.add('coupe') }
    }
    const o = new ResizeObserver(mesurer)
    o.observe(p.parentElement)
    return () => o.disconnect()
  }
</script>

{#snippet voisine(x, haut)}
  {@const ou = haut ? 'Juste au-dessus' : 'Juste en dessous'}
  {#if x}
    {@const d = Math.abs(x.valeur - (valeur ?? 10))}
    <BoutonNu class={['nu-note-voisine', haut && 'dessus']} aria-haspopup="dialog" onclick={() => (revoir = { ids: [x.id] })} data-voisine={haut ? 'dessus' : 'dessous'}>
      <small>{ou}, <span class="tabular-nums">{d ? `${haut ? '+' : '−'} ${note(d)}` : 'égalité'}</span></small>
      <span class="qui"><Drapeau pays={x.pays} code={x.code} seul /><span class="min-w-0 flex-1 truncate">{x.pays}</span><b class="chiffre">{note(x.valeur)}</b></span>
      {#key x.mot}<span class="mot" class:vide={!x.mot} {@attach tenir} data-mot={x.mot ? '' : null}>{x.mot || "Tu n'as pas écrit de mot."}</span>{/key}
      <span class="fin">{#if x.mot}<span class="lire">Lire</span>{/if}{#if x.plus}<span class="raisons"><ThumbsUp class="size-3.5 shrink-0" aria-label="Petit plus" /><span class="truncate">{x.raisons?.length ? direPlus(x.raisons).toLowerCase() : ''}</span></span>{/if}</span>
    </BoutonNu>
  {:else}<div class={['nu-note-voisine', haut && 'dessus']} data-voisine={haut ? 'dessus' : 'dessous'}><small>{ou}</small><span class="mot vide">{!autres.length ? 'Rien encore : c\'est ta première note.' : haut ? "Personne : c'est ta préférée." : "Personne : c'est ta dernière."}</span></div>{/if}
{/snippet}

<div class="ecran" role="dialog" aria-label="Noter {chanson.pays}">
  <div class="cadre">
    <div class="haut">
      {#if precedent}
        <span class="avant">Juste avant</span>
        <BoutonNu class="nu-note-pilule avant" aria-haspopup="dialog" aria-label="Revoir {precedent.pays}, noté {note(notes[precedent.id].valeur)}" onclick={() => (revoir = { ids: [precedent.id] })} data-precedent={precedent.id}>
          <Drapeau pays={precedent.pays} code={precedent.code_pays} seul /><span class="truncate">{precedent.pays}</span><ChevronRight class="size-4 shrink-0" aria-hidden="true" /></BoutonNu>
      {/if}
      {#if lire.length}
        {@const ouvert = zone === 'paroles' || zone === 'infos'}
        <BoutonNu class="nu-note-pilule ml-auto" aria-expanded={ouvert} onclick={() => (zone = ouvert ? null : lire[0])} data-lire>{#if ouvert}<X class="size-4.5" aria-hidden="true" />Fermer{:else}<TextIcon class="size-4.5" aria-hidden="true" />{lire[0] === 'paroles' ? 'Paroles' : 'Infos'}{/if}</BoutonNu>
      {/if}
    </div>

    <div class="zone">
      <div class="identite">
        <span class="drap"><Drapeau pays={chanson.pays} code={chanson.code_pays} seul /></span>
        <div class="min-w-0 flex-1"><h2 class="truncate" class:long={chanson.pays.length > 13}>{chanson.pays}</h2><p class="truncate">{chanson.artiste}{chanson.titre ? ', ' + chanson.titre : ''}</p></div>
        <span class="passage tabular-nums">{rang + 1} sur {chansons.length}</span>
      </div>
      {#if aLire && (zone === 'paroles' || zone === 'infos')}
        <div class="lecture">
          <div class="onglets" role="tablist" aria-label="Sur cette chanson">
            {#each onglets as [id, nom] (id)}<BoutonNu class="nu-note-onglet" role="tab" aria-selected={onglet === id} onclick={() => choisir(id)} data-volet={id}>{nom}</BoutonNu>{/each}
          </div>
          {#key zone}<div class="lignes" data-corps={zone}>{#if zone === 'paroles'}<Paroles donnees={aLire} {langue} />{:else}<Infos donnees={aLire} pays={chanson.pays} />{/if}</div>{/key}
        </div>
      {:else}
        <div class="voisines">{@render voisine(voisines[0], false)}{@render voisine(voisines[1], true)}</div>
      {/if}
      {#if zone === 'plus'}
        <section class="menu" aria-label="Petit plus pour {chanson.pays}" data-menu-plus>
          <div class="flex items-center"><b class="mr-auto text-courant">Petit plus pour quoi ?</b>
            {#if plus}<BoutonNu class="nu-note-lien" onclick={() => { plus = null; touche = true; zone = null }} data-plus-retirer>Retirer</BoutonNu>{/if}
            <BoutonNu class="nu-note-lien bon" onclick={() => (zone = null)} data-plus-bon>C'est bon</BoutonNu></div>
          <p>À note égale, {chanson.pays} passe devant.</p>
          <div class="raisons-menu" role="group" aria-label="Pourquoi ce petit plus">
            {#each Object.entries(RAISONS) as [cle, nom] (cle)}<BoutonNu class="nu-note-raison" aria-pressed={!!plus?.includes(cle)} onclick={() => basculer(cle)} data-raison={cle}>{nom}</BoutonNu>{/each}
          </div>
        </section>
      {/if}
    </div>

    <Bande bind:this={bande} {ici} {autres} {cran} {permis} onregler={regler} onvoir={(ids) => (revoir = { ids })} />
    <Reglage {ici} {autres} {cran} {permis} onregler={regler} />

    <div class="bas">
      <textarea class:ecrit bind:value={mot} oninput={() => (touche = true)} onfocus={debutSaisie} onblur={finSaisie} maxlength="280" placeholder="Écris un mot signé" aria-label="Un mot sur cette chanson (signé, lu au dévoilement)"></textarea>
      <BoutonNu class={['nu-note-icone', plus && 'fait']} aria-label={plus ? `Petit plus : ${direPlus(plus)}` : 'Petit plus'} aria-expanded={zone === 'plus'} onclick={ouvrirPlus} data-plus><ThumbsUp class="size-[23px]" aria-hidden="true" />{#if plus?.length}<i>{plus.length}</i>{/if}</BoutonNu>
      <BoutonNu class={['nu-note-icone', voulue && 'fait']} aria-label="À télécharger" aria-pressed={voulue} onclick={vouloir} data-envie><Download class="size-[23px]" aria-hidden="true" /></BoutonNu>
      <p class="message" class:vu={message} role="status">{message}</p>
    </div>
    {#if erreur}<p class="text-secondaire text-destructive" role="alert">{erreur}</p>{/if}
    <div class="suite">
      <BoutonNu class="nu-note-liste" aria-label="Retour à la liste" onclick={() => partir('liste')}><Menu class="size-6" /></BoutonNu>
      <BoutonNu class="nu-note-cta min-w-0 flex-1" onclick={() => partir('suivante')} data-suite>{#if suivante}Suivante <span class="drap-suite"><Drapeau pays={suivante.pays} code={suivante.code_pays} seul /></span><span class="truncate">{suivante.pays}</span>{:else}<Check class="size-5" aria-hidden="true" />Voir mon classement{/if}</BoutonNu>
    </div>
  </div>
</div>

{#if revoir}{#key revoir}<Revoir ids={revoir.ids} {chansons} {notes} {cran} {permis} onenregistrer={async (c, n) => { const ok = await onecrire(c, n, true); if (ok) dire('Correction enregistrée'); return ok }} onfermer={() => (revoir = null)} />{/key}{/if}

<style>
  .ecran { position: fixed; inset: 0; z-index: 20; display: grid; grid-template: minmax(0, 1fr) / minmax(0, 1fr); background: var(--background); }          /* un titre très long ne l'élargit pas */
  .cadre { display: flex; width: 100%; max-width: 32rem; min-height: 0; max-height: 54rem; flex-direction: column; gap: 8px; margin: 0 auto; padding: calc(10px + env(safe-area-inset-top)) 16px calc(12px + env(safe-area-inset-bottom)); }
  .haut { display: flex; height: 44px; flex: none; align-items: center; gap: 10px; }
  span.avant { flex: none; font-size: 13px; color: var(--muted-foreground); }
  .zone { position: relative; display: flex; min-height: 0; flex: 1; flex-direction: column; gap: 10px; }
  .identite { display: flex; height: 54px; flex: none; align-items: center; gap: 12px; }
  .identite .drap { flex: none; font-size: 41px; line-height: 0; }
  .identite h2 { font-size: 27px; line-height: 1.15; font-weight: 700; letter-spacing: -0.025em; } .identite h2.long { font-size: 21px; }
  .identite p { margin-top: 2px; font-size: 14px; color: var(--muted-foreground); }
  .passage { flex: none; align-self: flex-start; margin-top: 8px; font-size: 14px; font-weight: 600; color: var(--muted-foreground); }
  .voisines { display: grid; min-height: 0; flex: 1; grid-template-columns: repeat(2, minmax(0, 1fr)); grid-template-rows: minmax(0, 1fr); gap: 8px; }
  :global(.nu-note-voisine) { display: flex; min-width: 0; min-height: 0; flex-direction: column; overflow: hidden; border-radius: 14px 14px 14px 4px; background: var(--card); padding: 9px 12px; text-align: left;
    small { display: block; flex: none; font-size: 12px; letter-spacing: -0.01em; white-space: nowrap; color: var(--muted-foreground); }
    .qui { display: flex; flex: none; align-items: center; gap: 7px; margin-top: 4px; font-size: 15px; font-weight: 700; } .qui :global(img) { flex: none; } .qui b { font-size: 17px; font-weight: 700; color: var(--ambre); }
    .mot { display: block; min-height: 0; flex: 1; overflow: hidden; margin-top: 5px; font-size: 14.5px; line-height: 19px; overflow-wrap: anywhere; } .mot:global(.coupe) { display: -webkit-box; flex: none; -webkit-box-orient: vertical; } .mot.vide { color: var(--muted-foreground); }
    .fin { display: none; flex: none; align-items: center; gap: 10px; margin-top: auto; padding-top: 4px; font-size: 12.5px; } .fin:has(.raisons) { display: flex; } .lire { display: none; font-weight: 600; text-decoration: underline; text-underline-offset: 3px; } .raisons { display: flex; min-width: 0; align-items: center; gap: 4px; color: var(--ambre); } }
  :global(.nu-note-voisine.dessus) { border-radius: 14px 14px 4px 14px; }
  :global(.nu-note-voisine.trop .fin) { display: flex; } :global(.nu-note-voisine.trop .lire) { display: inline; }
  .lecture { display: flex; min-height: 0; flex: 1; flex-direction: column; overflow: hidden; border-radius: 14px; background: var(--card); }
  .onglets { display: flex; flex: none; border-bottom: 1px solid #37312b; }
  :global(.nu-note-onglet) { height: 44px; flex: 1; border-bottom: 2px solid transparent; font-size: 14px; font-weight: 600; color: var(--muted-foreground); } :global(.nu-note-onglet[aria-selected="true"]) { border-color: var(--primary); color: var(--foreground); }
  .lignes { min-height: 0; flex: 1; overflow-y: auto; overscroll-behavior: contain; padding: 10px 14px 14px; scrollbar-width: none; }
  .menu { position: absolute; inset: 0 -6px auto; max-height: 100%; min-height: min(100%, 12rem); z-index: 2; overflow-y: auto; border-radius: 14px; background: #43306e; box-shadow: 0 0 0 1.5px #a98be6, 0 10px 26px #000a; padding: 4px 14px 10px; scrollbar-width: none; animation: surgit 0.18s ease-out; }
  .menu p { margin-bottom: 8px; font-size: 13px; color: #d9cdf2; }
  .raisons-menu { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 8px; }
  :global(.nu-note-raison) { height: 44px; border-radius: 10px; background: #543f86; box-shadow: inset 0 0 0 1px #8c72c4; font-size: 13px; font-weight: 600; } :global(.nu-note-raison[aria-pressed="true"]) { background: var(--ambre); box-shadow: none; color: #241704; }
  :global(.nu-note-lien) { height: 44px; flex: none; padding: 0 8px; font-size: 14px; font-weight: 600; text-decoration: underline; text-underline-offset: 3px; } :global(.nu-note-lien.bon) { color: var(--ambre); text-decoration: none; }
  @keyframes surgit { from { transform: translateY(10px); opacity: 0; } }
  .bas { position: relative; height: 54px; flex: none; }
  textarea { position: absolute; left: 0; bottom: 0; z-index: 3; width: calc(100% - 124px); height: 54px; resize: none; overflow: hidden; border: 1px solid #4a433c; border-radius: 12px; background: var(--card); padding: 7px 12px; font-size: 16px; line-height: 19px; scrollbar-width: none; }
  textarea::placeholder { color: var(--muted-foreground); opacity: 1; } textarea:focus { outline: 0; border-color: var(--primary); }
  textarea.ecrit { width: 100%; height: 150px; overflow-y: auto; line-height: 22px; }
  :global(.nu-note-icone) { position: absolute; right: 0; top: 0; display: grid; width: 54px; height: 54px; place-items: center; border-radius: 12px; background: var(--card); box-shadow: inset 0 0 0 1px #4a433c;
    i { position: absolute; right: -5px; top: -6px; width: 21px; height: 21px; border-radius: 11px; background: var(--ambre); color: #241704; font-size: 13px; font-weight: 600; font-style: normal; line-height: 21px; text-align: center; } }
  :global(.nu-note-icone[data-plus]) { right: 62px; } :global(.nu-note-icone.fait) { box-shadow: inset 0 0 0 1.5px var(--ambre); color: var(--ambre); }
  .message { position: absolute; inset-inline: 0; bottom: 60px; z-index: 4; border-radius: 11px; background: var(--foreground); padding: 8px 14px; text-align: center; font-size: 14px; font-weight: 600; line-height: 20px; color: #1b1713; opacity: 0; transform: translateY(12px); transition: 0.22s; pointer-events: none; }
  .message.vu { opacity: 1; transform: none; }
  .suite { display: flex; flex: none; gap: 8px; }
  .drap-suite { flex: none; font-size: 21px; line-height: 0; }
  :global(.nu-note-pilule) { display: flex; min-width: 0; height: 44px; align-items: center; gap: 8px; border-radius: 12px; background: var(--card); padding: 0 14px 0 12px; font-size: 14px; font-weight: 600; white-space: nowrap; }
  :global(.nu-note-pilule.avant) { border-radius: 22px; background: var(--secondary); box-shadow: inset 0 0 0 1px #6b6259; padding: 0 10px 0 14px; } :global(.nu-note-pilule img) { flex: none; }
  :global(.nu-note-liste) { display: grid; width: 58px; height: 54px; flex: none; place-items: center; border-radius: 14px; box-shadow: inset 0 0 0 1px var(--primary); }
  :global(.nu-note-cta), :global(.nu-note-calme) { display: flex; height: 54px; align-items: center; justify-content: center; gap: 10px; overflow: hidden; border-radius: 14px; background: var(--primary); padding: 0 12px; color: var(--primary-foreground); font-size: 17px; font-weight: 700; white-space: nowrap; }
  :global(.nu-note-calme) { background: var(--card); color: var(--foreground); }
  :global([class*="nu-note-"]):focus-visible { outline: 2px solid var(--foreground); outline-offset: 2px; }
  /* petits écrans : la bande et les boutons d'abord, les voisines avec ce qui reste */
  @media (max-height: 680px) { .cadre { gap: 6px; padding-block: calc(6px + env(safe-area-inset-top)) calc(8px + env(safe-area-inset-bottom)); } .zone { gap: 6px; } .identite { height: 48px; } .menu p { display: none; } }
  @media (max-height: 600px) { .voisines { display: none; } .identite { height: 44px; } .menu { inset: auto -6px 0; min-height: 0; max-height: none; } }
  @media (max-width: 350px) { .menu b { font-size: 14px; } .raisons-menu { gap: 6px; } :global(.nu-note-raison) { font-size: 12px; } }
  @media (prefers-reduced-motion: reduce) { .menu { animation: none; } .message { transition: none; } }
</style>
