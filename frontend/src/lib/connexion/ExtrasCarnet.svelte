<script>
  // Sous la fiche « carnet » de Connexion (1.33, ex-bloc « Envoi vers carnet » de Réglages) : ce qui part à carnet et ce qui
  // attend d'être envoyé. Un envoi raté est réessayé toutes les 10 minutes. « Renvoyer les soirées clôturées » est le geste
  // de la fiche (bouton de Services, porté par Connexion).
  import { onMount } from 'svelte'
  import { api } from '$lib/api.js'

  let attente = $state(null)
  async function lire() { try { attente = (await api.get('/api/carnet/envois')).en_attente } catch { attente = null } }
  onMount(lire)
</script>

<section class="mt-4 flex min-w-0 flex-col gap-3 rounded-2xl border bg-card p-5" aria-label="carnet : envois" data-extras="carnet">
  <div>
    <h2 class="text-intertitre font-semibold">Envois vers carnet</h2>
    <p class="mt-1 text-secondaire text-muted-foreground">Quand tu clôtures une soirée (À traiter), elle part à carnet : note moyenne, classement et podium de chaque invité, rangés sur sa fiche et dans le coffre Contacts. Un envoi raté est réessayé toutes les 10 minutes.</p>
  </div>
  {#if attente}<p class="text-secondaire text-muted-foreground">{attente.length ? `${attente.length} envoi${attente.length > 1 ? 's' : ''} en attente` : 'Aucun envoi en attente.'}</p>{/if}
  {#if attente?.length}
    <ul class="grid gap-1 text-petit text-muted-foreground">
      {#each attente.slice(0, 5) as e, i (i)}<li>{e.soiree} : {e.erreur} ({e.essais} essai{e.essais > 1 ? 's' : ''})</li>{/each}
    </ul>
  {/if}
</section>
