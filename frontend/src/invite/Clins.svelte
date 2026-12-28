<script>
  // 1.58 (demande du propriétaire du 28/12/2026) : « Pourquoi ce décor ? », sur le téléphone de chaque invité : la ville qui a reçu
  // l'Eurovision (depuis 2010), ce que l'écran de la télé lui doit, et les clins d'œil à repérer. Textes : app/clins.json.
  import { tick } from 'svelte'
  import MapPin from '@lucide/svelte/icons/map-pin'
  import BoutonNu from '$lib/components/ui/button/bouton-nu.svelte'
  import TexteDecor from './TexteDecor.svelte'
  import { Button } from '$lib/components/ui/button/index.js'
  let { jeton } = $props()

  let ouvert = $state(false)
  let d = $state(null)
  let erreur = $state('')
  let feuille = $state()

  async function ouvrir() {
    ouvert = true
    erreur = ''
    tick().then(() => feuille?.focus())
    try {
      // relu à chaque ouverture : l'hôte peut changer de décor pendant la soirée
      const r = await fetch(`/invite/${jeton}/api/decor`)
      if (!r.ok) throw new Error()
      d = await r.json()
    } catch { if (!d) erreur = "L'explication ne se charge pas. Réessaie dans un instant." }
  }
  const fermer = () => { ouvert = false }
</script>

<svelte:window onkeydown={(ev) => { if (ev.key === 'Escape' && ouvert) fermer() }} />

<BoutonNu class="nu-clins-icone" onclick={ouvrir} aria-label="Pourquoi ce décor à la télé ?" aria-haspopup="dialog" data-clins><MapPin class="size-6" /></BoutonNu>

{#if ouvert}
  <BoutonNu class="fixed inset-0 z-30 cursor-default bg-black/60" aria-label="Fermer l'explication" onclick={fermer}></BoutonNu>
  <div bind:this={feuille} tabindex="-1" class="feuille-clins" role="dialog" aria-modal="true" aria-label="Pourquoi ce décor ?" data-clins-feuille>
    <div class="texte">
      {#if d}
        <TexteDecor {d} />
      {:else}<p class="py-10 text-center text-secondaire text-muted-foreground" role="status">{erreur || 'Lecture…'}</p>{/if}
    </div>
    <div class="px-5 pt-3 pb-[calc(1rem+env(safe-area-inset-bottom))]"><Button class="w-full" variant="outline" size="lg" onclick={fermer}>Fermer</Button></div>
  </div>
{/if}

<style>
  :global(.nu-clins-icone) { display: grid; width: 2.75rem; height: 2.75rem; flex-shrink: 0; place-items: center; border-radius: 999px;
    border: 1px solid var(--border); background: var(--card); color: var(--foreground); }
  :global(.nu-clins-icone):active { transform: translateY(1px); }
  .feuille-clins { position: fixed; inset-inline: 0; bottom: 0; z-index: 40; margin-inline: auto; display: flex; max-width: 32rem; max-height: 88dvh; flex-direction: column;
    border: 1px solid var(--border); border-radius: 1rem 1rem 0 0; background: var(--card); outline: none; animation: monter-clins 0.22s cubic-bezier(0.2, 0.8, 0.2, 1) both; }
  .texte { overflow-y: auto; overscroll-behavior: contain; padding: 1.25rem 1.25rem 0; }
  @keyframes monter-clins { from { transform: translateY(100%); } to { transform: none; } }
  @media (prefers-reduced-motion: reduce) { .feuille-clins { animation: none; } }
</style>
