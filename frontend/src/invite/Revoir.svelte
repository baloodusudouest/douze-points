<script>
  // 1.83 : une chanson déjà notée, dans une feuille du bas : sa note et ton mot, puis « Corriger » (la même bande, avec « Annuler »).
  // Plusieurs chansons (drapeaux serrés sur la bande) : on choisit d'abord laquelle.
  import { untrack } from 'svelte'
  import X from '@lucide/svelte/icons/x'
  import Drapeau from '$lib/Drapeau.svelte'
  import BoutonNu from '$lib/components/ui/button/bouton-nu.svelte'
  import { note } from '$lib/pays.js'
  import { enPlace, places } from '$lib/rang.js'
  import { direPlus } from '$lib/plus.js'
  import Bande from './Bande.svelte'
  import Reglage from './Reglage.svelte'
  // `permis()` : faux si le vote est parti (la page propose alors de le rouvrir). `onenregistrer(chanson, note)` rend vrai si c'est écrit
  let { ids, chansons, notes, cran, corriger = false, permis = () => true, onenregistrer, onfermer } = $props()
  let choisie = $state(untrack(() => (ids.length === 1 ? ids[0] : null)))
  let c = $derived(chansons.find((x) => x.id === choisie)), n = $derived(notes[choisie])
  let correction = $state(false), valeur = $state(null), mot = $state(''), occupe = $state(false), rate = $state(false), boite = $state()
  function ouvrir() { if (!permis()) return; valeur = n.valeur; mot = n.commentaire ?? ''; correction = true }
  untrack(() => { if (corriger && n) ouvrir() })
  let ici = $derived(c && { ...enPlace(c, { ...(n ?? {}), valeur }), valeur })
  let autres = $derived(c ? places(chansons, notes, c.id) : [])
  async function enregistrer() {
    occupe = true
    rate = !(await onenregistrer(c, { valeur, commentaire: mot, plus: n.plus }))
    occupe = false
    if (!rate) onfermer()
  }
  $effect(() => boite?.focus())
</script>

<svelte:window onkeydown={(ev) => { if (ev.key === 'Escape') onfermer() }} />

<BoutonNu class="fixed inset-0 z-30 cursor-default bg-[#080706c7]" aria-label="Fermer la feuille" onclick={onfermer}></BoutonNu>
<div class="feuille" bind:this={boite} tabindex="-1" role="dialog" aria-modal="true" aria-label={!c ? 'Serrées au même endroit' : correction ? `Corriger ${c.pays}` : `Ta note sur ${c.pays}`} data-revoir={correction ? 'corriger' : 'lire'}>
  <div class="entete">
    {#if c}<span class="text-titre leading-none"><Drapeau pays={c.pays} code={c.code_pays} seul /></span>{/if}
    <p class="min-w-0 flex-1"><span class="block truncate text-intertitre font-semibold">{c ? c.pays : 'Serrées au même endroit'}</span>
      {#if c}<span class="block truncate text-secondaire text-muted-foreground">{c.artiste}{c.titre ? ', ' + c.titre : ''}</span>{/if}</p>
    {#if c && !correction}<span class="chiffre text-grand font-bold" style="color: var(--ambre)">{note(n?.valeur)}</span>{/if}
    <BoutonNu class="nu-note-fermer" aria-label="Fermer" onclick={onfermer}><X class="size-5" /></BoutonNu>
  </div>
  {#if !c}
    {#each places(chansons.filter((x) => ids.includes(x.id)), notes) as p (p.id)}
      <BoutonNu class="nu-note-choix" onclick={() => (choisie = p.id)}><Drapeau pays={p.pays} code={p.code} /><b class="min-w-0 flex-1 truncate">{p.pays}</b><span class="chiffre" style="color: var(--ambre)">{note(p.valeur)}</span></BoutonNu>
    {/each}
  {:else if correction}
    <Bande {ici} {autres} {cran} apercu={false} onregler={(v) => (valeur = v)} />
    <Reglage {ici} {autres} {cran} onregler={(v) => (valeur = v)} />
    <textarea bind:value={mot} rows="4" maxlength="280" placeholder="Écris un mot signé" aria-label="Ton mot sur {c.pays}"></textarea>
    <p class="text-secondaire text-muted-foreground">Signé de ton prénom, {mot.length}/280</p>
    {#if rate}<p class="text-secondaire text-destructive" role="alert">Pas enregistré : réessaie.</p>{/if}
    <div class="grid grid-cols-2 gap-2"><BoutonNu class="nu-note-calme" onclick={onfermer}>Annuler</BoutonNu><BoutonNu class="nu-note-cta" disabled={occupe} onclick={enregistrer}>Enregistrer</BoutonNu></div>
  {:else}
    <p class="max-h-[45dvh] overflow-y-auto break-words whitespace-pre-line text-courant leading-normal" class:text-muted-foreground={!n?.commentaire}>{n?.commentaire || "Tu n'as pas écrit de mot."}</p>
    {#if n?.plus}<p class="text-secondaire" style="color: var(--ambre)">Petit plus : {direPlus(n.plus).toLowerCase()}</p>{/if}
    <div class="grid grid-cols-2 gap-2"><BoutonNu class="nu-note-cta" onclick={ouvrir}>Corriger</BoutonNu><BoutonNu class="nu-note-calme" onclick={onfermer}>Fermer</BoutonNu></div>
  {/if}
</div>

<style>
  .feuille { position: fixed; inset-inline: 0; bottom: 0; z-index: 40; display: flex; max-width: 32rem; max-height: 94dvh; flex-direction: column; gap: 0.75rem; overflow-y: auto; margin-inline: auto; border-radius: 1.4rem 1.4rem 0 0;
    background: #1a1714; box-shadow: 0 -1px 0 #37312b; padding: 0.6rem 1rem calc(1rem + env(safe-area-inset-bottom)); outline: none; scrollbar-width: none; animation: monter 0.24s cubic-bezier(0.2, 0.8, 0.3, 1) both; }
  .feuille > :global(*) { flex: none; }
  .entete { display: flex; min-height: 48px; align-items: center; gap: 0.7rem; }
  textarea { width: 100%; resize: none; border: 1.5px solid #37312b; border-radius: 0.75rem; background: var(--card); padding: 0.75rem; font-size: 1rem; line-height: 1.4; } textarea:focus { outline: 0; border-color: var(--primary); }
  :global(.nu-note-fermer) { display: grid; width: 48px; height: 48px; flex: none; place-items: center; margin-right: -8px; border-radius: 0.75rem; }
  :global(.nu-note-choix) { display: flex; min-height: 52px; align-items: center; gap: 0.5rem; border-bottom: 1px solid var(--border); text-align: left; }
  @keyframes monter { from { transform: translateY(100%); } to { transform: none; } }
  @media (prefers-reduced-motion: reduce) { .feuille { animation: none; } }
</style>
