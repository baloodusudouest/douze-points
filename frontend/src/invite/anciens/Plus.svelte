<script>
  // 1.72 : à côté du nom du pays, sur l'écran de note : le « petit plus » (un pouce ; une feuille demande pourquoi) et « À télécharger » (la
  // chanson rejoint la liste de fin de soirée). Rien n'est ajouté en hauteur : « Suivante » doit rester à l'écran sur un petit téléphone.
  import ThumbsUp from '@lucide/svelte/icons/thumbs-up'
  import Bookmark from '@lucide/svelte/icons/bookmark'
  import BookmarkCheck from '@lucide/svelte/icons/bookmark-check'
  import BoutonNu from '$lib/components/ui/button/bouton-nu.svelte'
  import { Button } from '$lib/components/ui/button/index.js'
  import { RAISONS } from '$lib/plus.js'
  let { pays, plus = null, voulue = false, onplus, onvoulue } = $props()       // plus : null, ou la liste des raisons
  let ouverte = $state(false)
  const basculer = (r) => onplus(plus.includes(r) ? plus.filter((x) => x !== r) : [...plus, r])
  function toucher() { if (!plus) onplus([]); ouverte = true }
  function retirer() { onplus(null); ouverte = false }
</script>

<svelte:window onkeydown={(ev) => { if (ev.key === 'Escape') ouverte = false }} />

<div class="flex shrink-0 gap-1.5">
  <BoutonNu class="nu-plus" aria-pressed={!!plus} aria-haspopup="dialog" onclick={toucher} data-plus><ThumbsUp class="size-5" aria-hidden="true" /><span>Petit plus</span></BoutonNu>
  <BoutonNu class="nu-plus" aria-pressed={voulue} onclick={() => onvoulue(!voulue)} data-envie>{#if voulue}<BookmarkCheck class="size-5" aria-hidden="true" />{:else}<Bookmark class="size-5" aria-hidden="true" />{/if}<span>À télécharger</span></BoutonNu>
</div>
{#if ouverte && plus}
  <BoutonNu class="fixed inset-0 z-30 cursor-default bg-black/50" aria-label="Fermer" onclick={() => (ouverte = false)}></BoutonNu>
  <div class="feuille fixed inset-x-0 bottom-0 z-40 mx-auto max-w-lg rounded-t-2xl border bg-card px-5 pt-4 pb-[calc(1rem+env(safe-area-inset-bottom))]" role="dialog" aria-modal="true" aria-label="Petit plus pour {pays}">
    <p class="text-intertitre font-medium">Un petit plus pour {pays}</p>
    <p class="mt-1 text-secondaire text-muted-foreground">À note égale, il passe devant dans ton classement. Pourquoi ? (facultatif)</p>
    <div class="mt-4 flex flex-wrap gap-2" role="group" aria-label="Pourquoi ce petit plus">
      {#each Object.entries(RAISONS) as [cle, nom] (cle)}
        <BoutonNu class="nu-raison" aria-pressed={plus.includes(cle)} onclick={() => basculer(cle)} data-raison={cle}>{nom}</BoutonNu>
      {/each}
    </div>
    <div class="mt-5 grid grid-cols-2 gap-2"><Button variant="outline" size="lg" onclick={retirer} data-plus-retirer>Retirer</Button><Button size="lg" onclick={() => (ouverte = false)} data-plus-bon>C'est bon</Button></div>
  </div>
{/if}

<style>
  :global(.nu-plus) { display: grid; width: 4.6rem; min-height: 3.4rem; align-content: center; justify-items: center; gap: 0.2rem; border-radius: 0.8rem; border: 1px solid var(--border);
    background: var(--card); font-size: 0.66rem; line-height: 1.1; color: var(--muted-foreground); }
  :global(.nu-plus[aria-pressed="true"]) { border-color: var(--primary); background: color-mix(in oklab, var(--primary) 22%, var(--background)); color: var(--foreground); }
  :global(.nu-raison) { min-height: 2.75rem; border-radius: 999px; border: 1px solid var(--border); padding: 0 1rem; font-size: 0.9rem; color: var(--muted-foreground); }
  :global(.nu-raison[aria-pressed="true"]) { border-color: var(--primary); background: var(--primary); color: var(--primary-foreground); }
  :global(.nu-plus):focus-visible, :global(.nu-raison):focus-visible { outline: 2px solid var(--primary); outline-offset: 2px; }
  .feuille { animation: monter 0.22s cubic-bezier(0.2, 0.8, 0.2, 1) both; }
  @keyframes monter { from { transform: translateY(100%); } to { transform: none; } }
  @media (prefers-reduced-motion: reduce) { .feuille { animation: none; } }
</style>
