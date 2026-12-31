<script>
  // 1.13 : le « ? » à côté du collage de la liste : un prompt prêt à coller dans une IA (ChatGPT, Claude…) pour
  // obtenir la liste des chansons au bon format, avec les vrais votes si le concours a déjà eu lieu.
  // Le presse-papiers moderne exige une page sûre (https) : en http sur le Wi-Fi, on passe par une zone sélectionnée.
  // 1.17 : selon l'émission. Demi-finale : seulement les pays en compétition dans cette demi ; les pays déjà qualifiés
  // (« Big 5 » et pays organisateur) sont exclus même s'ils passent sur scène (vu le 05/12/2026 : l'IA les avait mis,
  // sans votes). Finale : tous les finalistes, eux compris.
  // 1.28 : colonne Statut (Big 5, Hôte) : l'hymne d'ouverture regroupe ces pays quand le défilé manque de mesures.
  import { Button } from '$lib/components/ui/button/index.js'
  let { titre = '', emission = '', children } = $props()   // titre : le nom de la soirée ; emission : demi1, demi2, finale, unique ; children : l'intitulé du champ

  let ouvert = $state(false)
  let copie = $state('')
  let zone = $state(null)

  const demi = $derived(emission === 'demi1' || emission === 'demi2')
  const quelles = $derived(demi
    ? `- C'est une demi-finale : mets seulement les pays qui concourent dans cette demi-finale et peuvent s'y qualifier. N'inclus jamais les pays déjà qualifiés d'office pour la finale (les « Big 5 » : Allemagne, Espagne, France, Italie, Royaume-Uni, et le pays organisateur), même s'ils passent sur scène ou sont présentés pendant l'émission : ils ne reçoivent aucun vote dans cette demi-finale.
- Ordre = numéro de passage parmi les pays en compétition (1, 2, 3… sans trou).`
    : emission === 'finale'
      ? `- C'est la finale : mets tous les finalistes, y compris les « Big 5 » et le pays organisateur.
- Ordre = numéro de passage sur scène (1, 2, 3…).`
      : `- Ordre = numéro de passage sur scène (1, 2, 3…).`)
  let prompt = $derived(`Donne-moi la liste des chansons de « ${titre || 'nom du concours, ville, année, finale ou demi-finale'} », dans l'ordre de passage.

Une ligne par chanson, colonnes séparées par un point-virgule, dans cet ordre :
Ordre;Pays;Artiste;Titre;Jury;Public;Rang;Statut;YouTube;Spotify;Apple Music

${quelles}
- Pays en français (France, Suède, Royaume-Uni…).
- Si le concours a déjà eu lieu : Jury = points du jury, Public = points du télévote, Rang = place au classement ${demi ? 'de cette demi-finale' : 'final'}.
- S'il n'a pas encore eu lieu : laisse ces trois colonnes vides (1;Pays;Artiste;Titre;;;;;;;).
- Statut : « Big 5 » pour les cinq grands pays qualifiés d'office (Allemagne, Espagne, France, Italie, Royaume-Uni), « Hôte » pour le pays organisateur, vide pour tous les autres. Pour un concours sans Big 5 ni pays qualifié d'office (Intervision…), laisse la colonne vide partout.
- YouTube, Spotify, Apple Music : l'adresse complète (https://…) du morceau sur chaque service, trouvée en cherchant sur le web. N'invente jamais une adresse : si tu ne l'as pas vue dans une page, laisse la colonne vide.
- Pas de ligne d'en-tête, aucun autre texte : seulement les lignes, dans un bloc de code.`)

  async function copier() {
    copie = ''
    try {
      if (!window.isSecureContext || !navigator.clipboard) throw new Error('pas de presse-papiers moderne')
      await navigator.clipboard.writeText(prompt)
      copie = 'Copié.'
    } catch {
      zone?.select()
      try { copie = document.execCommand('copy') ? 'Copié.' : 'Sélectionné : copie-le à la main.' }
      catch { copie = 'Sélectionné : copie-le à la main.' }
    }
  }
  function touche(e) { if (e.key === 'Escape' && ouvert) ouvert = false }
</script>

<svelte:window onkeydown={touche} />

<div class="flex flex-wrap items-center gap-2">
  {@render children?.()}
  <Button variant="outline" type="button" class="nu-promptliste-aide" aria-label="Un prompt pour obtenir la liste des chansons" aria-expanded={ouvert}
          onclick={() => { ouvert = !ouvert; copie = '' }}>?</Button>
  {#if ouvert}
    <div class="bulle" role="dialog" aria-label="Prompt pour obtenir la liste">
      <p class="text-secondaire font-medium">Obtenir la liste avec une IA</p>
      <p class="mt-1 text-petit text-muted-foreground">Copie ce texte dans ChatGPT, Claude ou une autre IA, puis colle sa réponse ici. Les vrais votes, s'ils sont là, rempliront la fiche tout de suite : vérifie-les.</p>
      <textarea bind:this={zone} class="mt-2" readonly rows="11" value={prompt} aria-label="Texte du prompt"></textarea>
      <div class="mt-2 flex items-center gap-2">
        <Button size="sm" onclick={copier}>Copier</Button>
        <Button size="sm" variant="outline" onclick={() => (ouvert = false)}>Fermer</Button>
        {#if copie}<span class="text-petit text-muted-foreground" role="status">{copie}</span>{/if}
      </div>
    </div>
  {/if}
</div>

<style>
  :global(.nu-promptliste-aide) { display: inline-grid; width: 1.6rem; height: 1.6rem; place-items: center; border-radius: 999px; border: 1px solid var(--border);
    font-size: 0.85rem; font-weight: 600; color: var(--muted-foreground); }
  :global(.nu-promptliste-aide:hover), :global(.nu-promptliste-aide[aria-expanded='true']) { color: var(--foreground); border-color: var(--primary); }
  .bulle { flex-basis: 100%; max-width: 34rem;
    border-radius: 1rem; border: 1px solid var(--border); background: var(--card); padding: 0.9rem; box-shadow: 0 10px 30px rgb(0 0 0 / 0.45); }
  textarea { width: 100%; resize: vertical; border-radius: 0.6rem; border: 1px solid var(--border); background: var(--background);
    padding: 0.5rem 0.6rem; font-size: 0.78rem; line-height: 1.4; color: var(--foreground); }
</style>
