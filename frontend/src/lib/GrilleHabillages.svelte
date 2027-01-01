<script>
  // 1.79.2 : tous les habillages à toucher : les thèmes, ceux de l'hôte, puis les éditions et leurs trois modes. Le même choix sert à la soirée
  // (ChoixHabillage.svelte) et à l'essai sur cet appareil (HabillageEmissions.svelte).
  import ApercuHabillage from './ApercuHabillage.svelte'
  import ModesHabillage from './ModesHabillage.svelte'
  import { Button } from './components/ui/button/index.js'
  let { tous, lieux, choisi, occupe = false, onprendre } = $props()
</script>

{#each [['Thèmes personnels', tous.filter((h) => h.groupe === 'coeurs' || h.groupe === 'themes')], ['Les tiens', tous.filter((h) => h.groupe === 'perso')]] as [titre, ceux] (titre)}
  {#if ceux.length}
    <h3 class="mt-4 font-medium">{titre}</h3>
    <ul class="mt-2 grid grid-cols-2 gap-3 lg:grid-cols-4" aria-label={titre}>
      {#each ceux as h (h.id)}
        <li><Button variant="outline" class="h-auto w-full flex-col items-stretch gap-2 rounded-xl p-2 text-left font-normal whitespace-normal aria-pressed:border-primary aria-pressed:bg-primary/10" aria-pressed={h.id === choisi} disabled={occupe} onclick={() => onprendre(h)} data-habillage={h.id || 'coeurs'}>
          <ApercuHabillage habillage={h} />
          <span class="text-secondaire">{h.nom}{#if h.essai}<span class="text-petit text-muted-foreground">, à l'essai</span>{/if}</span>
        </Button></li>
      {/each}
    </ul>
  {/if}
{/each}
<ModesHabillage {lieux} {tous} {choisi} {occupe} {onprendre} />
