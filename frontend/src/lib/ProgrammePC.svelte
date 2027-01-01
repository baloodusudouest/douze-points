<script>
  // 1.47 : le programme du PC (app/pc_programme.cmd), fabriqué par le serveur avec une clé neuve à chaque téléchargement.
  // Il ouvre l'écran de la télé et lance AirParrot 3 au lancement et au dévoilement, puis libère le PC.
  import { pave } from '$lib/pave.svelte.js'
  import { onDestroy, onMount } from 'svelte'
  import { api } from '$lib/api.js'
  import { Button } from '$lib/components/ui/button/index.js'

  let etat = $state(null)
  let message = $state('')
  let occupe = $state(false)
  let telecharge = $state(false)
  let minuterie
  const lire = async () => { if (!document.hidden) try { etat = await api.get('/api/pc') } catch { /* plus tard */ } }
  onMount(() => { lire(); minuterie = setInterval(lire, 2000) })
  onDestroy(() => clearInterval(minuterie))

  async function faire(f) {
    occupe = true
    message = ''
    try { await f() } catch (e) { message = e.message } finally { occupe = false }
  }
  const telecharger = () => faire(async () => {
    const r = await fetch('/api/pc/programme', { method: 'POST', credentials: 'same-origin' })
    if (!r.ok) throw new Error((await r.json().catch(() => null))?.detail ?? `Le serveur a répondu ${r.status}.`)
    const lien = Object.assign(document.createElement('a'), { href: URL.createObjectURL(await r.blob()), download: 'douze-points-pc.cmd' })
    lien.click()
    setTimeout(() => URL.revokeObjectURL(lien.href), 10000)
    telecharge = true
    await lire()
  })
  const essayer = (ordre) => faire(async () => { etat = await api.post('/api/pc/essai', { ordre }) })
  const oublier = () => faire(async () => { etat = await api.del('/api/pc') })

  let phrase = $derived(!etat ? 'lecture…' : !etat.installe ? 'pas installé' : !etat.present ? 'ne répond pas (PC éteint, en veille, ou programme pas encore installé)'
    : etat.verrouille ? 'répond, session Windows verrouillée' : etat.ancien ? 'répond, mais une version plus récente existe : télécharge-la' : 'prêt')
  const ETATS = { attente: 'Ordre envoyé…', en_cours: 'Le PC est en train de le faire…', fait: 'Fait.', perime: "Le PC n'a pas pris l'ordre à temps." }
  const ouvert = pave()
</script>

<section {@attach ouvert} class="mt-4 rounded-2xl border bg-card p-5" aria-label="Programme du PC">
  <h2 class="text-intertitre font-semibold">Programme du PC</h2>
  <p class="mt-1 text-secondaire text-muted-foreground">Il ouvre l'écran de la télé et lance AirParrot au lancement de la soirée et au dévoilement, puis les ferme quand la télé passe à l'émission.</p>
  <p class="mt-3 text-secondaire" data-pc-etat>État : <strong>{phrase}</strong></p>
  <div class="mt-3 flex flex-wrap items-center gap-2">
    <Button variant={etat?.installe && !etat.ancien ? 'outline' : 'default'} disabled={occupe} onclick={telecharger} data-pc-telecharger>{etat?.installe ? 'Télécharger de nouveau' : 'Télécharger le programme'}</Button>
    {#if etat?.present && !etat.verrouille}
      <Button variant="outline" disabled={occupe} onclick={() => essayer('recopier')} data-pc-essai>Essayer</Button>
      <Button variant="outline" disabled={occupe} onclick={() => essayer('couper')}>Couper</Button>
    {/if}
    {#if etat?.installe}<Button variant="ghost" disabled={occupe} onclick={oublier}>Oublier ce PC</Button>{/if}
  </div>
  {#if telecharge || (etat && !etat.present)}
    <ol class="mt-3 ml-5 grid list-decimal gap-1 text-secondaire text-muted-foreground">
      <li>Télécharge le fichier depuis le PC du salon et double-clique dessus. Si Windows prévient : « Informations complémentaires », puis « Exécuter quand même ».</li>
      <li>Connecte AirParrot une fois à la main à l'Apple TV : il s'en souviendra.</li>
      <li>Touche « Essayer » ici, sans toucher au PC.</li>
    </ol>
    <p class="mt-2 text-petit text-muted-foreground">Le fichier contient la clé de ce PC : ne le partage pas, et supprime-le après l'installation. Chaque téléchargement remplace la clé précédente.</p>
  {/if}
  {#if etat?.ordre && etat.etat}<p class="mt-2 text-secondaire" role="status">{etat.etat === 'echec' ? `Échec : ${etat.detail}` : ETATS[etat.etat]}</p>{/if}
  {#if message}<p class="mt-2 text-secondaire" role="alert">{message}</p>{/if}
</section>
