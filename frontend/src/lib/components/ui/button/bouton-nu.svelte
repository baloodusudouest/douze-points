<script lang="ts">
	// Bouton « nu » de Douze points (1.33.0) : un <button> sans habillage, pour les vues qui ne suivent pas le gabarit
	// d'écran de la régie — porte invité (téléphones), télé, télécommande, cérémonie de dévoilement. Elles ont leur
	// propre style (grandes cibles tactiles, lisible à 4 m). Le contrôle des boutons n'autorise qu'un endroit pour
	// écrire un <button> : ici. Les écrans de l'hôte (Soirées, À traiter, Connexion, Réglages, Fiche) emploient `Button`.
	import type { HTMLButtonAttributes } from "svelte/elements";

	let { ref = $bindable(null), type = "button", children, ...restProps }: HTMLButtonAttributes & { ref?: HTMLButtonElement | null } = $props();
</script>

<button bind:this={ref} {type} {...restProps}>{@render children?.()}</button>
