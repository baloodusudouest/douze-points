<script>
  import BoutonNu from '$lib/components/ui/button/bouton-nu.svelte'
  // 1.19 : « Qui es-tu ? » avec la photo de chacun (anneau or pour le jury, argent pour le public). Un prénom touché
  // ouvre le choix de la photo de sa carte : la photo de l'album (portrait d'Immich relié à carnet) ou une photo prise
  // tout de suite (appareil photo avant du téléphone). « C'est moi » rend la main à la page avec { invite, photo } :
  // photo = null (album) ou un Blob JPEG réduit (photo prise).
  // `seulementPhoto` : le prénom est déjà pris mais la photo pas encore choisie (page rechargée entre les deux).
  // Choix du propriétaire du 05/12/2026 : les téléphones de la soirée voient les photos de tous les invités.
  import { image } from '$lib/api.js'          // la démo (1.75) y met des portraits dessinés ; ailleurs, l'adresse telle quelle
  import { Button } from '$lib/components/ui/button/index.js'
  import Camera from '@lucide/svelte/icons/camera'
  let { jeton, invites = [], moi = null, seulementPhoto = false, onchoisi } = $props()

  const COTE = 1600                        // la photo prise est réduite avant l'envoi (envoi rapide sur le Wi-Fi)
  let choisi = $state(seulementPhoto ? moi : null)
  let source = $state(seulementPhoto ? 'album' : null)                // 'album' | 'prise'
  let prise = $state(null)                 // { blob, url }
  let pasDePhoto = $state({})              // id → true quand l'album n'a pas de photo (404)
  let envoi = $state(false)
  let erreur = $state('')
  let champ = $state()

  const portrait = (id) => image(`/invite/${jeton}/api/portrait/${id}`)
  const initiale = (p) => (p || '?').trim().charAt(0).toUpperCase() || '?'
  const teinte = (p) => { let h = 0; for (const c of p || '') h = (h * 31 + c.charCodeAt(0)) % 360; return h }

  function ouvrir(p) {
    choisi = p; erreur = ''
    source = 'album'                       // sans photo dans l'album : la carte portera l'initiale
    if (prise) { URL.revokeObjectURL(prise.url); prise = null }
  }
  function fermer() { if (!seulementPhoto) choisi = null }

  // réduite à 1 600 px en JPEG (l'orientation de l'appareil est appliquée) ; si le navigateur ne sait pas la lire
  // (HEIC sur un PC), le fichier part tel quel et le serveur s'en charge
  async function reduire(fichier) {
    try {
      const im = await createImageBitmap(fichier, { imageOrientation: 'from-image' })
      const k = Math.min(1, COTE / Math.max(im.width, im.height))
      const toile = document.createElement('canvas')
      toile.width = Math.round(im.width * k); toile.height = Math.round(im.height * k)
      toile.getContext('2d').drawImage(im, 0, 0, toile.width, toile.height)
      return await new Promise((ok) => toile.toBlob((b) => ok(b || fichier), 'image/jpeg', 0.88))
    } catch { return fichier }
  }
  async function photoPrise(ev) {
    const f = ev.currentTarget.files?.[0]
    ev.currentTarget.value = ''
    if (!f) return
    const blob = await reduire(f)
    if (prise) URL.revokeObjectURL(prise.url)
    prise = { blob, url: URL.createObjectURL(blob) }
    source = 'prise'
  }
  async function valider() {
    if (!source || envoi) return
    envoi = true; erreur = ''
    try { await onchoisi({ invite: choisi, photo: source === 'prise' ? prise.blob : null }) }
    catch (x) { erreur = x.message || "Ça n'a pas marché : réessaie." }
    finally { envoi = false }
  }
</script>

{#if !seulementPhoto}
  <h2 class="text-intertitre font-light">Qui es-tu ?</h2>
  <p class="mt-1 text-secondaire text-muted-foreground">Touche ton prénom.</p>
  <ul class="qui-grille mt-4" aria-label="Les invités">
    {#each invites as p (p.id)}
      <li>
        <BoutonNu class={['nu-quiestu-qui', p.jury && 'jury']} disabled={p.pris} onclick={() => ouvrir(p)} data-qui={p.prenom} style="--teinte: {teinte(p.prenom)}">
          <span class="rond">
            {#if !pasDePhoto[p.id]}<img src={portrait(p.id)} alt="" loading="lazy" onerror={() => (pasDePhoto[p.id] = true)} />{/if}
            {#if pasDePhoto[p.id]}<span class="ini">{initiale(p.prenom)}</span>{/if}
          </span>
          <b>{p.prenom}</b>
          <small>{p.pris ? 'déjà là' : p.jury ? 'Jury' : 'Public'}</small>
        </BoutonNu>
      </li>
    {/each}
  </ul>
  <p class="mt-4 text-secondaire text-muted-foreground">Ton prénom est grisé alors que ce n'est pas toi ? Demande à l'hôte de le libérer.</p>
{/if}

<input bind:this={champ} class="hidden" type="file" accept="image/*" capture="user" onchange={photoPrise} aria-hidden="true" tabindex="-1" data-appareil />

{#if choisi}
  {#if !seulementPhoto}<BoutonNu class="nu-quiestu-voile" aria-label="Fermer" onclick={fermer}></BoutonNu>{/if}
  <div class="feuille" class:posee={seulementPhoto} role="dialog" aria-modal={!seulementPhoto} aria-label="La photo de ta carte" data-feuille>
    {#if !seulementPhoto}<div class="poignee" aria-hidden="true"></div>{/if}
    <h3 class="text-center text-intertitre font-bold">{seulementPhoto ? `La photo de ta carte, ${choisi.prenom}` : `C'est toi, ${choisi.prenom} ?`}</h3>
    <p class="mt-1 text-center text-secondaire text-muted-foreground">Choisis la photo de ta carte</p>
    <div class="choix">
      <BoutonNu class="nu-quiestu-option" aria-pressed={source === 'album'} onclick={() => (source = 'album')} data-source="album">
        <span class="vignette" style="--teinte: {teinte(choisi.prenom)}">
          {#if !pasDePhoto[choisi.id]}<img src={portrait(choisi.id)} alt="" onerror={() => (pasDePhoto[choisi.id] = true)} />{:else}<span class="ini">{initiale(choisi.prenom)}</span>{/if}
        </span>
        <b>{pasDePhoto[choisi.id] ? 'Sans photo' : "Photo de l'album"}</b>
        <small>{pasDePhoto[choisi.id] ? "Pas de photo de toi dans l'album : ta carte portera ton initiale" : 'Celle de tes photos de famille'}</small>
      </BoutonNu>
      <BoutonNu class="nu-quiestu-option" aria-pressed={source === 'prise'} onclick={() => champ.click()} data-source="prise">
        <span class="vignette appareil">
          {#if prise}<img src={prise.url} alt="" />{:else}<Camera class="size-10" aria-hidden="true" />{/if}
        </span>
        <b>{prise ? 'Ta photo' : 'Prendre une photo'}</b>
        <small>{prise ? 'Touche pour la reprendre' : "Elle ira aussi dans l'album de la soirée"}</small>
      </BoutonNu>
    </div>
    {#if erreur}<p class="mt-3 text-center text-secondaire text-destructive" role="alert">{erreur}</p>{/if}
    <Button class="mt-4 w-full" size="lg" disabled={!source || envoi} onclick={valider}>{envoi ? 'Envoi…' : "C'est moi"}</Button>
    {#if !seulementPhoto}<BoutonNu class="mt-2 w-full p-2 text-secondaire text-muted-foreground" onclick={fermer}>Ce n'est pas moi</BoutonNu>{/if}
  </div>
{/if}

<style>
  .qui-grille { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0.75rem; }
  :global(.nu-quiestu-qui) { display: flex; width: 100%; flex-direction: column; align-items: center; gap: 0.4rem; padding: 0.75rem 0.25rem 0.6rem;
    border-radius: 1.1rem; border: 1px solid var(--border); background: var(--card); --anneau: #b9c0ca; }
  :global(.nu-quiestu-qui.jury) { --anneau: #d9a63b; }
  :global(.nu-quiestu-qui):disabled { opacity: 0.45; }
  :global(.nu-quiestu-qui):active:not(:disabled) { transform: scale(0.97); }
  .rond { position: relative; display: grid; place-items: center; width: 4.4rem; height: 4.4rem; border-radius: 50%; overflow: hidden;
    background: #2a2f47; box-shadow: 0 0 0 3px var(--anneau); }
  .rond img, .vignette img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }
  .ini { position: absolute; inset: 0; display: grid; place-items: center; font-size: 2rem; font-weight: 300; color: #fff;
    background: radial-gradient(circle at 50% 35%, hsl(var(--teinte) 50% 52%), hsl(var(--teinte) 50% 28%)); }
  :global(.nu-quiestu-qui) b { max-width: 100%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: 0.95rem; }
  :global(.nu-quiestu-qui) small { margin-top: -0.25rem; font-size: 0.7rem; color: var(--muted-foreground); }
  :global(.nu-quiestu-voile) { position: fixed; inset: 0; z-index: 40; background: rgb(0 0 0 / 0.55); }
  .feuille { position: fixed; left: 0; right: 0; bottom: 0; z-index: 41; padding: 0.9rem 1.25rem max(1.5rem, env(safe-area-inset-bottom));
    max-height: 92dvh; overflow-y: auto; border-radius: 1.6rem 1.6rem 0 0; border-top: 1px solid var(--border); background: var(--card); animation: monte 0.25s cubic-bezier(.2,.9,.3,1); }
  .feuille.posee { position: static; max-height: none; border: 1px solid var(--border); border-radius: 1.4rem; margin-bottom: 1rem; animation: none; }
  @keyframes monte { from { transform: translateY(100%) } }
  .poignee { width: 2.5rem; height: 0.3rem; border-radius: 1rem; background: var(--border); margin: 0 auto 0.9rem; }
  .choix { display: grid; grid-template-columns: 1fr 1fr; gap: 0.75rem; margin-top: 1rem; }
  :global(.nu-quiestu-option) { display: flex; flex-direction: column; align-items: center; gap: 0.45rem; padding: 0.75rem 0.5rem; border-radius: 1.1rem;
    border: 2px solid var(--border); background: var(--background); }
  :global(.nu-quiestu-option[aria-pressed='true']) { border-color: var(--app); background: color-mix(in oklab, var(--app) 12%, transparent); }
  :global(.nu-quiestu-option:disabled) { opacity: 0.45; }
  :global(.nu-quiestu-option) b { font-size: 0.9rem; } :global(.nu-quiestu-option) small { font-size: 0.72rem; line-height: 1.25; text-align: center; color: var(--muted-foreground); }
  .vignette { position: relative; display: grid; place-items: center; width: 5.4rem; height: 7.25rem; border-radius: 0.8rem; overflow: hidden; background: #2a2f47; }
  .vignette .ini { font-size: 3rem; }
  .vignette.appareil { color: var(--muted-foreground); background: repeating-linear-gradient(135deg, color-mix(in oklab, var(--card) 80%, white 4%) 0 10px, var(--card) 10px 20px); }
</style>
