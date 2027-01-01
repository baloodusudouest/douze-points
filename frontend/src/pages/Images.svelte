<script>
  import BoutonMaintenu from '$lib/components/BoutonMaintenu.svelte'
  // Les trois images de l'évènement, déposées par l'hôte : logo, bannière, poster. Toutes facultatives.
  import { Button } from '$lib/components/ui/button/index.js'
  let { soiree, onchange } = $props()

  const sortes = [
    { cle: 'logo', nom: 'Logo', ou: "À la place du « 12 » : écran d'accueil, affiche à partager, écrans d'attente, départ du dévoilement." },
    { cle: 'banniere', nom: 'Bannière', ou: 'En haut du téléphone des invités, sur toute la largeur.' },
    { cle: 'poster', nom: 'Poster', ou: "Sur l'écran d'accueil et l'affiche, à côté du QR code." },
    // 1.9 : la photo apéro (prise ou choisie sur le téléphone de l'hôte) : elle remplace le logo, part dans l'album Immich
    { cle: 'apero', nom: 'Photo apéro', ou: "Remplace le logo : écran d'accueil, liste des soirées, fiche, une du magazine de Gazette. Part aussi dans l'album Immich de la soirée.", photo: true },
  ]
  let erreur = $state('')
  let envoi = $state('')
  let survol = $state('')         // la case au-dessus de laquelle on tient une image

  // Glisser-déposer : une image lâchée sur une case y est déposée (sur PC ; sur téléphone, le bouton suffit).
  function lacher(e, sorte) {
    e.preventDefault()
    survol = ''
    // 1.13.1 : un HEIC venu d'un PC arrive souvent sans type (« ») : reconnu à son extension
    const fichier = [...(e.dataTransfer?.files || [])].find((f) => f.type.startsWith('image/') || /\.(heic|heif)$/i.test(f.name))
    if (fichier) deposer(sorte, fichier)
    else erreur = "Ce qui a été déposé n'est pas une image."
  }

  async function deposer(sorte, fichier) {
    if (!fichier) return
    erreur = ''
    envoi = sorte
    try {
      const adresse = sorte === 'apero' ? `/api/soirees/${soiree.id}/apero` : `/api/soirees/${soiree.id}/image/${sorte}`
      const r = await fetch(adresse, { method: 'PUT', body: fichier, credentials: 'same-origin' })
      if (!r.ok) throw new Error((await r.json().catch(() => null))?.detail || `Le serveur a répondu ${r.status}.`)
      await onchange()
    } catch (e) { erreur = e.message } finally { envoi = '' }
  }
  // 1.81 : celui importé dans Réglages › Logos des éditions, pour ce concours et cette année
  async function logoEdition() {
    erreur = ''; envoi = 'logo'
    try {
      const r = await fetch(`/api/soirees/${soiree.id}/logo-edition`, { method: 'POST', credentials: 'same-origin' })
      if (!r.ok) throw new Error((await r.json().catch(() => null))?.detail || `Le serveur a répondu ${r.status}.`)
      await onchange()
    } catch (e) { erreur = e.message } finally { envoi = '' }
  }
  async function retirer(sorte) {
    erreur = ''
    const r = await fetch(`/api/soirees/${soiree.id}/image/${sorte}`, { method: 'DELETE', credentials: 'same-origin' })
    if (!r.ok) erreur = "L'image n'a pas pu être retirée."
    await onchange()
  }
</script>

<section class="mt-4 rounded-2xl border bg-card p-5">
  <h2 class="text-intertitre font-semibold">Images de l'évènement</h2>
  <p class="text-secondaire text-muted-foreground">Facultatif. Glisse une image sur une case, ou choisis-la. PNG, JPEG ou WebP (6 Mo au plus), ou une photo HEIC d'iPhone (25 Mo, rangée en JPEG). Sans logo, c'est le « 12 » de l'appli.</p>
  {#if erreur}<p class="mt-2 text-secondaire text-destructive" role="alert">{erreur}</p>{/if}
  <ul class="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
    {#each sortes as s (s.cle)}
      <li class="case flex flex-col gap-2 rounded-xl border p-3" class:survol={survol === s.cle} aria-label="{s.nom} : déposer une image ici"
        ondragover={(e) => { e.preventDefault(); survol = s.cle }} ondragleave={() => (survol = '')} ondrop={(e) => lacher(e, s.cle)}>
        <p class="font-medium">{s.nom}</p>
        <div class="grid h-28 place-items-center overflow-hidden rounded-lg bg-background">
          {#if soiree.images[s.cle]}
            <img src="/api/soirees/{soiree.id}/image/{s.cle}?v={soiree.images[s.cle]}" alt="{s.nom} de l'évènement" class="max-h-28 max-w-full object-contain"
                 style={s.cle === 'logo' && soiree.images.logo_plaque ? `background: ${soiree.images.logo_plaque}; padding: 0.4rem; border-radius: 0.5rem` : ''} />
          {:else}
            <span class="text-secondaire text-muted-foreground">{survol === s.cle ? 'Lâche l\'image ici' : 'Glisse une image ici'}</span>
          {/if}
        </div>
        <p class="text-petit text-muted-foreground">{s.ou}</p>
        {#if s.cle === 'logo' && soiree.logo_edition && !soiree.images.logo}
          <Button variant="outline" class="h-auto justify-start gap-2 py-1 pl-1" onclick={logoEdition} disabled={!!envoi} data-logo-edition>
            <img class="edition" src="/api/soirees/{soiree.id}/logo-edition?v={soiree.logo_edition}" alt="" />Logo de l'édition</Button>
        {/if}
        <div class="mt-auto flex flex-wrap gap-2">
          <label class="depot">
            {envoi === s.cle ? 'Envoi…' : soiree.images[s.cle] ? 'Remplacer' : s.photo ? 'Prendre ou choisir' : 'Choisir une image'}
            <input type="file" accept={s.photo ? 'image/*' : 'image/png,image/jpeg,image/webp,image/heic,image/heif,.heic,.heif'} class="sr-only" aria-label="{s.nom} : choisir une image"
              onchange={(e) => { deposer(s.cle, e.currentTarget.files[0]); e.currentTarget.value = '' }} />
          </label>
          {#if soiree.images[s.cle]}<BoutonMaintenu forme="bouton" nom="Retirer : {s.nom}" onconfirme={() => retirer(s.cle)} />{/if}
        </div>
      </li>
    {/each}
  </ul>
</section>

<style>
  .depot { display: inline-flex; min-height: 2rem; cursor: pointer; align-items: center; border-radius: 0.6rem; border: 1px solid var(--border); padding: 0 0.75rem; font-size: 0.85rem; font-weight: 500; }
  .edition { height: 2rem; width: 3.2rem; flex: none; border-radius: 0.35rem; background: #d9d9d9; object-fit: contain; }
  .depot:focus-within { border-color: var(--ring); }
  .case.survol { border-color: var(--primary); background: color-mix(in oklab, var(--primary) 10%, transparent); }
</style>
