<script>
  // 1.71 : le mode d'emploi en chanson (mp4 ou webm), déposé une fois pour toutes les soirées. Retirée : le mode d'emploi dessiné et le
  // décompte d'avant reviennent.
  import { onMount } from 'svelte'
  import { api } from './api.js'
  import { Button } from '$lib/components/ui/button/index.js'
  import BoutonMaintenu from '$lib/components/BoutonMaintenu.svelte'
  const MAX = 400 * 1024 * 1024
  let video = $state(null), message = $state(''), envoi = $state(-1), voir = $state(false)
  async function lire() { try { video = (await api.get('/api/videos')).find((v) => v.nom === 'mode_emploi') } catch (e) { message = e.message } }
  onMount(lire)
  function deposer(ev) {
    const fichier = ev.currentTarget.files?.[0]
    ev.currentTarget.value = ''
    if (!fichier) return
    message = ''; voir = false
    if (fichier.size > MAX) { message = 'Vidéo trop lourde : 400 Mo au plus.'; return }
    envoi = 0
    const x = new XMLHttpRequest()
    x.open('PUT', '/api/videos/mode_emploi')
    x.withCredentials = true
    x.setRequestHeader('Content-Type', fichier.type || 'application/octet-stream')
    x.upload.onprogress = (e) => { if (e.lengthComputable) envoi = Math.round((e.loaded / e.total) * 100) }
    x.onload = async () => {
      envoi = -1
      if (x.status >= 200 && x.status < 300) message = `« ${fichier.name} » servira de mode d'emploi.`
      else { let d = ''; try { d = JSON.parse(x.responseText).detail } catch { /* rien */ } message = d || `Le serveur a répondu ${x.status}.` }
      await lire()
    }
    x.onerror = () => { envoi = -1; message = "L'envoi a échoué : rien n'est remplacé." }
    x.send(fichier)
  }
  async function retirer() {
    voir = false
    try { await api.del('/api/videos/mode_emploi'); message = "Retirée : le mode d'emploi dessiné et le décompte reviennent." } catch (e) { message = e.message }
    await lire()
  }
</script>

<div class="mt-3 flex flex-wrap items-center gap-2 rounded-xl border px-3 py-2" data-depot-chanson>
  <span class="min-w-0 flex-1 basis-48"><span class="block text-secondaire font-medium">Mode d'emploi en chanson (vidéo)</span>
    <span class="block text-petit text-muted-foreground" data-chanson-etat>{video?.fichier ? `Vidéo ${video.format} de l'hôte (${Math.max(1, Math.round(video.taille / 1048576))} Mo)` : "Aucune vidéo : le mode d'emploi dessiné, puis le décompte"}</span></span>
  <label class="deposer">
    <input type="file" accept="video/mp4,video/webm,.mp4,.m4v,.webm" class="sr-only" aria-label="Déposer la vidéo du mode d'emploi" disabled={envoi >= 0} onchange={deposer} data-chanson-fichier />
    <span>{envoi >= 100 ? 'Vérification…' : envoi >= 0 ? `Envoi… ${envoi} %` : video?.fichier ? 'Remplacer la vidéo' : 'Déposer une vidéo'}</span>
  </label>
  {#if video?.fichier}
    <Button variant="outline" onclick={() => (voir = !voir)}>{voir ? 'Fermer' : 'Voir'}</Button>
    <BoutonMaintenu forme="bouton" nom="Retirer la vidéo" onconfirme={retirer} />
  {/if}
</div>
<p class="mt-1 text-petit text-muted-foreground">Quand tout le monde est là, elle remplace le mode d'emploi et « Tout le monde est là ». À sa dernière image, le générique part tout seul.</p>
<!-- svelte-ignore a11y_media_has_caption -->
{#if voir}<video class="mt-2 w-full rounded-xl bg-black" src={`/api/videos/mode_emploi?v=${video.version}`} controls autoplay playsinline></video>{/if}
{#if message}<p class="mt-2 text-secondaire text-muted-foreground" role="status">{message}</p>{/if}

<style>
  .deposer { display: inline-flex; min-height: var(--hauteur-bouton); align-items: center; border-radius: 0.5rem; border: 1px solid var(--primary); padding: 0 0.75rem; font-size: var(--text-secondaire); cursor: pointer; }
  .deposer:focus-within { outline: 3px solid color-mix(in oklab, var(--primary) 55%, transparent); outline-offset: 2px; }
</style>
