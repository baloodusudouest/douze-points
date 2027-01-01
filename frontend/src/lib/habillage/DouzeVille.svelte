<script>
  // 1.82 : le « 12 » de la ville d'une soirée : le voir, et quand il manque, le faire avec ChatGPT en quatre gestes, puis le déposer. Le serveur
  // retire le fond et met l'image à la taille des autres (app/douze_ville.py).
  import { tick } from 'svelte'
  import { api } from '../api.js'
  import { copier as copierTexte } from '../copier.js'
  import { srcDouze } from '../douze.svelte.js'
  import { PAYS } from '../pays.js'
  import { Button } from '../components/ui/button/index.js'
  import BoutonMaintenu from '../components/BoutonMaintenu.svelte'
  import BoutonFichier from './BoutonFichier.svelte'
  // `douze` : { montre: { id, ville, de } | null, manque: { cle, ville, pays, de } | null } ; `ville` : celle de la soirée
  let { douze, ville = '', onchange = async () => {} } = $props()
  const m = $derived(douze.manque), depose = $derived(douze.montre?.id.match(/^v-(.+)-[0-9a-f]+$/)?.[1] ?? '')
  const cle = $derived(m?.cle ?? depose), nomPays = $derived(PAYS.find((p) => p.code === m?.pays)?.nom ?? '')
  let pourquoi = $state(''), dit = $state(''), souci = $state(''), envoi = $state(false), texte = $state(''), zone = $state(null)
  async function copier() {
    dit = ''; souci = ''; texte = ''
    try {
      const t = (await api.get(`/api/douze/${cle}/demande?${new URLSearchParams({ ville, pays: nomPays })}`)).texte
      dit = await copierTexte(t, async (x) => { texte = x; await tick(); return zone })
    } catch (x) { souci = x.message }
  }
  async function deposer(f) {
    dit = ''; souci = ''; envoi = true
    try {
      const r = await fetch(`/api/douze/${cle}?${new URLSearchParams({ ville, pourquoi })}`, { method: 'PUT', body: f, credentials: 'same-origin' })
      if (!r.ok) throw new Error((await r.json().catch(() => null))?.detail || `Le serveur a répondu ${r.status}.`)
      pourquoi = ''; dit = `Le 12 de ${ville} est en place.`; await onchange()
    } catch (x) { souci = x.message } finally { envoi = false }
  }
  async function retirer() { try { await api.del(`/api/douze/${cle}`); dit = `Le 12 de ${ville} est retiré.`; await onchange() } catch (x) { souci = x.message } }
</script>

<div class="grid basis-full gap-4 rounded-xl bg-background p-4" data-detail="douze">
  {#if m}
    <ol class="grid gap-4">
      <li class="pas"><span class="n" aria-hidden="true">1</span><div><p class="text-secondaire">Télécharge le modèle : le 12 blanc sur fond vert.</p>
        <a class="lien" href="/gabarits/12-gabarit.png" download="12-gabarit.png" data-gabarit><img src="/gabarits/12-gabarit.png" alt="" width="96" height="64" class="h-10 w-15 rounded" />Télécharger le modèle</a></div></li>
      <li class="pas"><span class="n" aria-hidden="true">2</span><div><p class="text-secondaire">Copie le texte. Il demande à ChatGPT de chercher ce qui est propre à {ville}, puis de faire l'image.</p>
        <Button variant="outline" onclick={copier} data-copier-demande>Copier le texte pour ChatGPT</Button>
        {#if texte}<textarea bind:this={zone} class="saisie mt-2 w-full" rows="6" readonly value={texte} aria-label="Texte à copier"></textarea>{/if}</div></li>
      <li class="pas"><span class="n" aria-hidden="true">3</span><div><p class="text-secondaire">Dans ChatGPT, ouvre une nouvelle discussion, joins le modèle, colle le texte et envoie. Si les chiffres ont changé de forme ou si le fond n'est pas uni, écris « refais-la en gardant exactement la silhouette du modèle ». Enregistre l'image.</p></div></li>
      <li class="pas"><span class="n" aria-hidden="true">4</span><div><p class="text-secondaire">Colle sa phrase, puis dépose l'image : le fond s'en va tout seul.</p>
        <label class="grid gap-1 text-petit text-muted-foreground">Pourquoi ce 12 ? (facultatif, les invités la lisent)
          <input class="saisie w-full" maxlength="240" bind:value={pourquoi} data-pourquoi /></label>
        <BoutonFichier plein nom="Déposer l'image" aide={`Déposer le 12 de ${ville}`} accept="image/png,image/jpeg,image/webp" part={envoi ? 100 : null} occupe={envoi} onfichier={deposer} data-deposer-douze /></div></li>
    </ol>
  {:else if depose}
    <div class="flex flex-wrap items-center gap-4"><img src={srcDouze(douze.montre.id)} alt={`Le 12 de ${ville}`} class="h-auto w-60 max-w-full" />
      <div class="grid gap-2"><p class="text-secondaire">Déposé par toi. Il reste sur le NAS.</p>
        <div class="flex flex-wrap gap-2"><BoutonFichier nom="Remplacer" aide={`Remplacer le 12 de ${ville}`} accept="image/png,image/jpeg,image/webp" part={envoi ? 100 : null} occupe={envoi} onfichier={deposer} data-deposer-douze />
          <BoutonMaintenu forme="bouton" nom="Retirer" onconfirme={retirer} /></div></div></div>
  {:else}<p class="text-secondaire text-muted-foreground">Ce 12 est fourni avec l'appli : rien à faire.</p>{/if}
  {#if dit}<p class="text-secondaire text-muted-foreground" role="status">{dit}</p>{/if}
  {#if souci}<p class="text-secondaire text-destructive" role="alert">{souci}</p>{/if}
</div>

<style>
  .pas { display: grid; grid-template-columns: 2rem minmax(0, 1fr); gap: 0.75rem; }
  .pas > div { display: grid; justify-items: start; gap: 0.6rem; }
  .pas label { width: 100%; }
  .n { display: grid; width: 2rem; height: 2rem; place-items: center; border-radius: 1rem; background: var(--secondary); font-size: var(--text-secondaire); font-weight: 600; }
  .lien { display: inline-flex; min-height: 3rem; align-items: center; gap: 0.75rem; border: 1px solid var(--primary); border-radius: 0.5rem; padding: 0.25rem 0.9rem 0.25rem 0.35rem; font-size: var(--text-secondaire); }
</style>
