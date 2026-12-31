<script>
  // 1.72 : une vidéo de l'hôte (mp4 ou webm), déposée une fois pour toutes les soirées : les génériques et le mode d'emploi en chanson.
  import { api } from './api.js'
  import { Button } from '$lib/components/ui/button/index.js'
  import BoutonMaintenu from '$lib/components/BoutonMaintenu.svelte'
  // `video` : sa ligne de GET /api/videos ; `vide` : ce qui se passe sans elle ; `depose` / `retire` : ce qui est dit après
  let { nom, titre, video, vide, depose, retire, onchange = async () => {} } = $props()
  const MAX = 400 * 1024 * 1024
  let message = $state(''), envoi = $state(-1), voir = $state(false)
  function deposer(ev) {
    const fichier = ev.currentTarget.files?.[0]
    ev.currentTarget.value = ''
    if (!fichier) return
    message = ''; voir = false
    if (fichier.size > MAX) { message = 'Vidéo trop lourde : 400 Mo au plus.'; return }
    envoi = 0
    const x = new XMLHttpRequest()
    x.open('PUT', `/api/videos/${nom}`)
    x.withCredentials = true
    x.setRequestHeader('Content-Type', fichier.type || 'application/octet-stream')
    x.upload.onprogress = (e) => { if (e.lengthComputable) envoi = Math.round((e.loaded / e.total) * 100) }
    x.onload = async () => {
      envoi = -1
      if (x.status >= 200 && x.status < 300) message = `« ${fichier.name} » ${depose}`
      else { let d = ''; try { d = JSON.parse(x.responseText).detail } catch { /* rien */ } message = d || `Le serveur a répondu ${x.status}.` }
      await onchange()
    }
    x.onerror = () => { envoi = -1; message = "L'envoi a échoué : rien n'est remplacé." }
    x.send(fichier)
  }
  async function retirer() {
    voir = false
    try { await api.del(`/api/videos/${nom}`); message = retire } catch (e) { message = e.message }
    await onchange()
  }
</script>

<div class="flex flex-wrap items-center gap-2 rounded-xl border px-3 py-2" data-depot-video={nom}>
  <span class="min-w-0 flex-1 basis-48"><span class="block text-secondaire font-medium">{titre}</span>
    <span class="block text-petit text-muted-foreground" data-etat>{video?.fichier ? `Vidéo ${video.format} (${Math.max(1, Math.round(video.taille / 1048576))} Mo)` : vide}</span></span>
  <label class="deposer">
    <input type="file" accept="video/mp4,video/webm,.mp4,.m4v,.webm" class="sr-only" aria-label={`Déposer : ${titre}`} disabled={envoi >= 0} onchange={deposer} />
    <span>{envoi >= 100 ? 'Vérification…' : envoi >= 0 ? `Envoi… ${envoi} %` : video?.fichier ? 'Remplacer' : 'Déposer'}</span>
  </label>
  {#if video?.fichier}
    <Button variant="outline" onclick={() => (voir = !voir)}>{voir ? 'Fermer' : 'Voir'}</Button>
    <BoutonMaintenu forme="bouton" nom="Retirer" onconfirme={retirer} />
  {/if}
  {#if message}<p class="basis-full text-secondaire text-muted-foreground" role="status">{message}</p>{/if}
  <!-- svelte-ignore a11y_media_has_caption -->
  {#if voir}<video class="w-full rounded-xl bg-black" src={`/api/videos/${nom}?v=${video.version}`} controls autoplay playsinline></video>{/if}
</div>

<style>
  .deposer { display: inline-flex; min-height: var(--hauteur-bouton); align-items: center; border-radius: 0.5rem; border: 1px solid var(--primary); padding: 0 0.75rem; font-size: var(--text-secondaire); cursor: pointer; }
  .deposer:focus-within { outline: 3px solid color-mix(in oklab, var(--primary) 55%, transparent); outline-offset: 2px; }
</style>
