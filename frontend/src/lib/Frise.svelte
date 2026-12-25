<script>
  // 1.46 : la frise de la soirée (choix du propriétaire, 24/12/2026) : où on en est, sur le téléphone et sur le PC.
  // 1.49 : une autre étape se touche ; `onaller(cle)` demande d'abord une confirmation (lib/Pilote.svelte).
  import Check from '@lucide/svelte/icons/check'
  import { Button } from '$lib/components/ui/button/index.js'
  let { etape, onaller = null } = $props()
  const ETAPES = [['programmation', 'Programmation'], ['lancement', 'Lancement'], ['emission', 'Émission'],
    ['devoilement', 'Dévoilement'], ['conclusion', 'Conclusion']]
  let rang = $derived(ETAPES.findIndex(([cle]) => cle === etape))
</script>

<ol class="frise" aria-label="Étapes de la soirée" data-frise={etape}>
  {#each ETAPES as [cle, nom], i (cle)}
    <li class:faite={i < rang} class:ici={i === rang} aria-current={i === rang ? 'step' : undefined}>
      {#snippet contenu()}
        <span class="rond-etape" aria-hidden="true">{#if i < rang}<Check class="size-3.5" />{:else}{i + 1}{/if}</span>
        <span class="nom">{nom}</span>
      {/snippet}
      {#if onaller && i !== rang}
        <Button variant="ghost" class="toucher" aria-label="Aller à l'étape {nom}" onclick={() => onaller(cle)} data-aller={cle}>{@render contenu()}</Button>
      {:else}{@render contenu()}{/if}
    </li>
  {/each}
</ol>

<style>
  .frise { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); }
  li { position: relative; display: grid; justify-items: center; gap: 0.35rem; color: var(--muted-foreground); }
  /* le trait qui relie à l'étape d'avant */
  li + li::before { content: ''; position: absolute; top: 0.8rem; right: calc(50% + 1.05rem); width: calc(100% - 2.1rem); height: 2px; background: var(--border); }
  li.faite + li::before { background: var(--primary); }
  .rond-etape { display: grid; place-items: center; width: 1.65rem; height: 1.65rem; border-radius: 999px; border: 1.5px solid var(--border); font-size: 0.8rem; font-weight: 600; font-variant-numeric: tabular-nums; }
  .faite .rond-etape { border-color: var(--primary); color: var(--primary); }
  .ici .rond-etape { border-color: var(--primary); background: var(--primary); color: var(--primary-foreground); }
  /* toute la colonne de l'étape se touche, sans changer le dessin */
  li :global(.toucher) { position: relative; display: grid; justify-items: center; gap: 0.35rem; width: 100%; height: auto; min-height: 2.75rem; padding: 0; align-content: start; font-weight: inherit; color: inherit; background: none; border: 0; box-shadow: none; }
  li:hover:has(:global(.toucher)) .rond-etape { border-color: var(--primary); color: var(--primary); }
  .nom { font-size: 0.8rem; text-align: center; }
  .ici .nom { color: var(--foreground); font-weight: 600; }
  /* sur le téléphone, cinq mots ne tiennent pas : seul celui de l'étape en cours s'écrit */
  @media (max-width: 34rem) {
    .nom { position: absolute; top: 2rem; white-space: nowrap; opacity: 0; }
    .ici .nom { opacity: 1; }
    li:first-child .nom { left: 0; } li:last-child .nom { right: 0; }
    .frise { padding-bottom: 1.5rem; }
  }
</style>
