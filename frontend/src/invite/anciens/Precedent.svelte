<script>
  // 1.58 (proposition D2 du 28/12/2026) : en haut de l'écran de note, le pays noté juste avant, sa note et ton mot. Un mot trop long est coupé :
  // « Déplier » (ou toucher le mot) ouvre une carte par-dessus la note ; un toucher à côté la referme et rend la note telle quelle.
  import { tick } from 'svelte'
  import Drapeau from '$lib/Drapeau.svelte'
  import BoutonNu from '$lib/components/ui/button/bouton-nu.svelte'
  import { Button } from '$lib/components/ui/button/index.js'
  import { note } from '$lib/pays.js'
  let { chanson, valeur, commentaire = '', corriger } = $props()

  let texte = $state(), carte = $state()
  let coupe = $state(false), ouverte = $state(false)
  function mesurer() { if (texte) coupe = texte.scrollHeight > texte.clientHeight + 1 }
  $effect(() => {
    void commentaire
    if (!texte) { coupe = false; return }
    mesurer()
    const o = new ResizeObserver(mesurer)
    o.observe(texte)
    return () => o.disconnect()
  })
  function deplier() { if (!coupe) return; ouverte = true; tick().then(() => carte?.focus()) }
  const fermer = () => (ouverte = false)
</script>

<svelte:window onkeydown={(ev) => { if (ev.key === 'Escape' && ouverte) fermer() }} />

<section class="precedent" aria-label="Tu viens de noter {chanson.pays}" data-precedent={chanson.id}>
  <p class="dit text-petit whitespace-nowrap text-muted-foreground">Tu viens de noter</p>
  <span class="drap text-grand leading-none"><Drapeau pays={chanson.pays} code={chanson.code_pays} seul /></span>
  <p class="nom truncate font-semibold">{chanson.pays}</p>
  <!-- le mot se touche aussi ; au clavier et au lecteur d'écran, c'est le bouton « Déplier » -->
  <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_noninteractive_element_interactions -->
  {#if commentaire}<p class="mot" bind:this={texte} onclick={deplier}>«&nbsp;{commentaire}&nbsp;»</p>
  {:else}<p class="mot text-muted-foreground not-italic">Tu n'as rien écrit</p>{/if}
  <span class="val chiffre text-grand font-light">{note(valeur)}</span>
  <div class="actions">
    {#if coupe}<BoutonNu class="nu-precedent" aria-haspopup="dialog" onclick={deplier}>Déplier</BoutonNu>{/if}
    <BoutonNu class="nu-precedent" aria-label="Corriger la note de {chanson.pays}" onclick={corriger}>Corriger</BoutonNu></div>
</section>

{#if ouverte}
  <BoutonNu class="fixed inset-0 z-30 cursor-default bg-black/60" aria-label="Revenir à la note" onclick={fermer}></BoutonNu>
  <div bind:this={carte} tabindex="-1" class="carte" role="dialog" aria-modal="true" aria-label="Ton mot sur {chanson.pays}">
    <div class="flex items-center gap-3"><span class="text-titre leading-none"><Drapeau pays={chanson.pays} code={chanson.code_pays} seul /></span>
      <p class="min-w-0 flex-1 truncate text-intertitre font-medium">{chanson.pays}</p><span class="chiffre text-titre font-light">{note(valeur)}</span></div>
    <p class="mt-3 max-h-[45dvh] overflow-y-auto break-words whitespace-pre-line">«&nbsp;{commentaire}&nbsp;»</p>
    <Button class="mt-4 w-full" variant="outline" size="lg" onclick={fermer}>Revenir à la note</Button>
  </div>
{/if}

<style>
  .precedent { display: grid; flex: none; grid-template: "dit dit actions actions" auto "drap nom nom val" auto "drap mot mot val" auto / auto auto minmax(0, 1fr) auto;
    align-items: center; column-gap: 0.75rem; margin-bottom: 0.75rem; border-radius: 0.9rem; background: var(--secondary); padding: 0.1rem 0.9rem 0.6rem; }
  .dit { grid-area: dit; } .drap { grid-area: drap; } .nom { grid-area: nom; } .val { grid-area: val; } .actions { grid-area: actions; display: flex; justify-content: flex-end; gap: 1rem; }
  .mot { grid-area: mot; display: -webkit-box; overflow: hidden; -webkit-box-orient: vertical; -webkit-line-clamp: 2; line-clamp: 2; font-size: 0.875rem; line-height: 1.35; font-style: italic; overflow-wrap: anywhere; }
  /* petit téléphone : le pays, la note et les boutons sur une ligne, le mot en dessous */
  @media (max-height: 700px) { .precedent { grid-template: "drap nom val actions" auto "mot mot mot mot" auto / auto minmax(0, 1fr) auto auto; margin-bottom: 0.25rem; padding: 0 0.9rem 0.35rem; }
    .dit { display: none; } .mot { -webkit-line-clamp: 1; line-clamp: 1; } }
  :global(.nu-precedent) { min-height: 2.75rem; font-size: 0.875rem; text-decoration: underline; text-underline-offset: 2px; }
  .carte { position: fixed; inset-inline: 1.25rem; top: calc(1rem + env(safe-area-inset-top)); z-index: 40; margin-inline: auto; max-width: 30rem; border: 1px solid var(--border);
    border-radius: 1.1rem; background: var(--card); padding: 1.1rem 1.25rem; outline: none; animation: deplier 0.2s cubic-bezier(0.2, 0.8, 0.2, 1) both; transform-origin: top; }
  @keyframes deplier { from { opacity: 0; transform: scaleY(0.85); } to { opacity: 1; transform: none; } }
  @media (prefers-reduced-motion: reduce) { .carte { animation: none; } }
</style>
