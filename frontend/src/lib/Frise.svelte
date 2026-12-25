<script>
  // 1.46 : la frise de la soirée (choix du propriétaire, 24/12/2026) : où on en est, sur le téléphone et sur le PC. Elle montre, elle
  // ne se touche pas : les gestes sont dans lib/Pilote.svelte.
  import Check from '@lucide/svelte/icons/check'
  let { etape } = $props()
  const ETAPES = [['programmation', 'Programmation'], ['lancement', 'Lancement'], ['emission', 'Émission'],
    ['devoilement', 'Dévoilement'], ['conclusion', 'Conclusion']]
  let rang = $derived(ETAPES.findIndex(([cle]) => cle === etape))
</script>

<ol class="frise" aria-label="Étapes de la soirée" data-frise={etape}>
  {#each ETAPES as [cle, nom], i (cle)}
    <li class:faite={i < rang} class:ici={i === rang} aria-current={i === rang ? 'step' : undefined}>
      <span class="rond-etape" aria-hidden="true">{#if i < rang}<Check class="size-3.5" />{:else}{i + 1}{/if}</span>
      <span class="nom">{nom}</span>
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
