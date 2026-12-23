<script>
  // Les réglages propres à un lien (`reglages: [{ cle, nom }]` sur la fiche du service, socle 0.17.1), montrés SOUS la fiche
  // avec leur « Enregistrer » : un réglage n'est qu'à un endroit (Réglages ne le montre plus). Un réglage oui/non est un
  // interrupteur, un texte est un champ. Valeurs : GET /api/reglages ; écriture : PUT /api/reglages (seules les clés
  // changées partent ; le serveur contrôle, écrit au Journal et vaut aussitôt).
  // Un SECRET (l'adresse du webhook de Home Assistant, § 3.9) n'est jamais relu : le serveur dit seulement s'il est réglé et
  // sa fin ({ regle, fin }). Le champ sert à le REMPLACER (vide : rien ne change) ; « Effacer » le retire (appui maintenu).
  import { onMount } from 'svelte'
  import { api } from '$lib/api.js'
  import { Button } from '$lib/components/ui/button/index.js'
  import Champ from '$lib/components/Champ.svelte'
  import Interrupteur from '$lib/components/Interrupteur.svelte'
  import BoutonMaintenu from '$lib/components/BoutonMaintenu.svelte'

  let { reglages, titre = 'Réglages de ce lien', lectureSeule = false } = $props()
  // Aides en une phrase, par réglage (le serveur ne les envoie pas : ce sont des mots de l'écran)
  const AIDES = {
    ha_webhook: "Adresse du réseau de la maison (pas celle de l'extérieur). Elle n'est jamais copiée dans les sauvegardes ni affichée en entier. Rien n'est envoyé à Home Assistant sans elle.",
    lumieres_salon: "Au lancement du dévoilement, les lampes se mettent en place, puis suivent les couleurs du pays qui reçoit des points ; à la fin, le salon revient comme avant. Home Assistant ne reçoit que des couleurs et un code de pays (jamais un prénom, une note ni un commentaire). S'il ne répond pas, le dévoilement part au bout de 8 secondes, sans lui.",
    hymne_tag: "Le tag des photos « carte postale » dans Immich : celles où Immich reconnaît l'invité, tirées au hasard pour l'ouverture.",
  }
  let valeurs = $state(null)       // ce que le serveur a ; un secret : { regle, fin }
  let brouillon = $state({})
  let secrets = $state([])
  let message = $state('')
  let erreurs = $state({})
  let envoi = $state(false)
  const cles = $derived(reglages.map((r) => r.cle))
  const estSecret = (c) => secrets.includes(c)
  const modifie = $derived(!!valeurs && cles.some((c) => (estSecret(c) ? !!brouillon[c] : brouillon[c] !== valeurs[c])))

  async function lire() {
    try {
      const r = await api.get('/api/reglages')
      secrets = r.secrets ?? []
      valeurs = Object.fromEntries(cles.map((c) => [c, r.reglages?.[c] ?? (typeof r.reglages?.[c] === 'boolean' ? false : '')]))
      brouillon = Object.fromEntries(cles.map((c) => [c, estSecret(c) ? '' : valeurs[c]]))
    } catch { /* déconnecté : Connexion le sait */ }
  }
  async function enregistrer(e) {
    e.preventDefault()
    envoi = true; message = ''; erreurs = {}
    try {
      const corps = Object.fromEntries(cles.filter((c) => (estSecret(c) ? !!brouillon[c] : brouillon[c] !== valeurs[c])).map((c) => [c, brouillon[c]]))
      await api.put('/api/reglages', corps)
      await lire()
      message = 'Réglage enregistré.'
    } catch (err) {
      if (err.champ) erreurs = { [err.champ]: err.message }
      else message = err.message
    }
    envoi = false
  }
  async function effacer(c) {
    message = ''; erreurs = {}
    try {
      await api.put('/api/reglages', { [c]: null })
      await lire()
      message = 'Adresse effacée : rien n\'est plus envoyé.'
    } catch (err) { message = err.message }
  }
  onMount(lire)
</script>

{#if valeurs}
  <form class="mt-4 flex min-w-0 flex-col gap-3 rounded-2xl border bg-card p-5" aria-label={titre} onsubmit={enregistrer} data-extras="reglages-lien">
    <h2 class="text-intertitre font-semibold">{titre}</h2>
    {#each reglages as r (r.cle)}
      {#if estSecret(r.cle)}
        <Champ label={r.nom} aide={AIDES[r.cle] ?? ''} erreur={erreurs[r.cle] ?? ''}>
          <p class="text-secondaire" data-secret-etat={r.cle}>{valeurs[r.cle]?.regle ? `Réglée (…${valeurs[r.cle].fin})` : 'Pas réglée'}</p>
          <input class="saisie min-w-0" type="text" inputmode="url" bind:value={brouillon[r.cle]} autocomplete="off" spellcheck="false" maxlength="300"
                 placeholder={valeurs[r.cle]?.regle ? "Remplacer l'adresse" : 'http://…/api/webhook/…'} disabled={lectureSeule} />
        </Champ>
        {#if valeurs[r.cle]?.regle}
          <div><BoutonMaintenu forme="bouton" nom="Effacer l'adresse" disabled={lectureSeule} onconfirme={() => effacer(r.cle)} /></div>
        {/if}
      {:else if typeof valeurs[r.cle] === 'boolean'}
        <div class="flex items-center justify-between gap-3 text-secondaire">
          <span id={'lien-' + r.cle}>{r.nom}</span>
          <Interrupteur bind:coche={brouillon[r.cle]} libelleId={'lien-' + r.cle} />
        </div>
        {#if AIDES[r.cle]}<p class="text-petit text-muted-foreground">{AIDES[r.cle]}</p>{/if}
      {:else}
        <Champ label={r.nom} aide={AIDES[r.cle] ?? ''} erreur={erreurs[r.cle] ?? ''}>
          <input class="saisie min-w-0" bind:value={brouillon[r.cle]} maxlength="60" />
        </Champ>
      {/if}
    {/each}
    <div class="flex flex-wrap items-center gap-3">
      <Button type="submit" attente={!modifie} disabled={envoi}>{envoi ? 'Enregistrement…' : 'Enregistrer'}</Button>
      {#if message}<span class="text-secondaire" role="status">{message}</span>{/if}
    </div>
  </form>
{/if}
