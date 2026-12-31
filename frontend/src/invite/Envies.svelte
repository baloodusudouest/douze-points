<script>
  // 1.72 (demande du propriétaire du 31/12/2026) : « Tes chansons à télécharger », en fin de soirée : où les écouter, et la liste à emporter. Un
  // lien trouvé avec la liste des chansons mène au morceau ; sinon, à la recherche. La page est en http sur le Wi-Fi : pas de partage du
  // téléphone ni de presse-papiers moderne, d'où WhatsApp et la copie par une zone sélectionnée.
  import BookmarkCheck from '@lucide/svelte/icons/bookmark-check'
  import BoutonNu from '$lib/components/ui/button/bouton-nu.svelte'
  import Drapeau from '$lib/Drapeau.svelte'
  import { SERVICES, texteEnvies } from '$lib/plus.js'
  let { nom, chansons, onretirer } = $props()
  let zone = $state(null), message = $state('')
  const texte = $derived(texteEnvies(nom, chansons))
  async function copier() {
    message = ''
    try {
      if (!window.isSecureContext || !navigator.clipboard) throw new Error('pas de presse-papiers moderne')
      await navigator.clipboard.writeText(texte)
      message = 'Liste copiée.'
    } catch {
      zone.focus(); zone.setSelectionRange(0, texte.length)
      try { message = document.execCommand('copy') ? 'Liste copiée.' : "La copie n'a pas marché : passe par WhatsApp." }
      catch { message = "La copie n'a pas marché : passe par WhatsApp." }
      zone.blur()
    }
  }
</script>

<section class="mt-6" aria-label="Tes chansons à télécharger" data-envies>
  <h2 class="text-intertitre font-semibold">Tes chansons à télécharger</h2>
  {#if chansons.length}
    <ul class="mt-2">
      {#each chansons as c (c.id)}
        <li class="border-b py-3">
          <div class="flex items-center gap-3">
            <span class="shrink-0 text-grand leading-none"><Drapeau pays={c.pays} code={c.code_pays} seul /></span>
            <span class="min-w-0 flex-1"><span class="block truncate font-medium">{c.titre || c.pays}</span><span class="block truncate text-secondaire text-muted-foreground">{c.artiste || c.pays}</span></span>
            <BoutonNu class="nu-envie-retirer" aria-label="Retirer {c.titre || c.pays} de ta liste" onclick={() => onretirer(c.id)}><BookmarkCheck class="size-5" /></BoutonNu>
          </div>
          <p class="mt-2 flex flex-wrap gap-2">
            {#each Object.entries(c.ecoute ?? {}) as [s, e] (s)}<a class="lien" href={e.lien} target="_blank" rel="noopener noreferrer" data-sur={e.sur}>{e.sur ? '' : 'Chercher sur '}{SERVICES[s]}</a>{/each}
          </p>
        </li>
      {/each}
    </ul>
    <div class="mt-3 grid grid-cols-2 gap-2">
      <BoutonNu class="nu-envie-action" onclick={copier} data-copier-envies>Copier la liste</BoutonNu>
      <a class="action" href="https://wa.me/?text={encodeURIComponent(texte)}" target="_blank" rel="noopener noreferrer">Envoyer par WhatsApp</a>
    </div>
    <p class="mt-2 min-h-5 text-petit text-muted-foreground" role="status">{message}</p>
    <textarea bind:this={zone} class="cachee" readonly value={texte} tabindex="-1" aria-hidden="true"></textarea>
  {:else}
    <p class="mt-2 text-secondaire text-muted-foreground">Rien pour l'instant. Dans « Les pays », touche « À télécharger » sur une chanson qui t'a plu.</p>
  {/if}
</section>

<style>
  .lien { display: inline-flex; min-height: 2.75rem; align-items: center; border-radius: 999px; border: 1px solid var(--border); padding: 0 0.9rem; font-size: 0.85rem; }
  .lien[data-sur="true"] { border-color: var(--primary); }
  .action, :global(.nu-envie-action) { display: grid; min-height: 2.75rem; place-items: center; border-radius: 0.8rem; border: 1px solid var(--border); background: var(--card); font-size: 0.9rem; text-align: center; }
  :global(.nu-envie-retirer) { display: grid; width: 2.75rem; height: 2.75rem; flex: none; place-items: center; border-radius: 0.8rem; color: var(--primary); }
  .cachee { position: fixed; top: 0; left: -200vw; width: 10rem; height: 4rem; font-size: 1rem; }
</style>
