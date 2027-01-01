<script>
  // 1.76 : le bouton rond en haut à droite d'un pavé des Réglages (lib/pave.svelte.js)
  import ChevronDown from '@lucide/svelte/icons/chevron-down'
  import { Button } from './ui/button/index.js'
  let { etat, titre, onplier } = $props()
</script>

<Button variant="ghost" size="icon" class="absolute top-1 right-1 border-transparent" aria-expanded={!etat.plie} aria-label="{etat.plie ? 'Déplier' : 'Replier'} « {titre} »" onclick={onplier} data-plier={titre}>
  <ChevronDown class="transition-transform {etat.plie ? '' : 'rotate-180'}" aria-hidden="true" />
</Button>
