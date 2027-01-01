<script>
  // « À traiter » (charte commune 0.17.0, format.md § 3) : une tuile par sorte de geste attendu, avec son nombre ; une tuile
  // ouvre sa liste. Seul ce qui attend une décision y figure :
  //  - « Soirées à clôturer » : une soirée dévoilée attend ses vrais votes, puis sa clôture (1.9). Une soirée clôturée n'est
  //    plus ici : elle est dans « Soirées », liste « Passées » (choix du propriétaire, 20/12/2026).
  //  - « Hymne manquant » : sans le son d'ouverture, la soirée suivante n'a pas d'ouverture.
  //  - « Dossier de données » : le dossier refuse l'écriture (rien n'est plus gardé).
  // « Rien à traiter » est une bonne nouvelle : une phrase calme, sans bouton.
  import { onMount } from 'svelte'
  import Mic from '@lucide/svelte/icons/mic-vocal'
  import Music from '@lucide/svelte/icons/music'
  import Database from '@lucide/svelte/icons/database'
  import { api } from '$lib/api.js'
  import { Button } from '$lib/components/ui/button/index.js'
  import Repliable from '$lib/components/Repliable.svelte'
  import Attente from '$lib/components/Attente.svelte'
  import Vide from '$lib/components/Vide.svelte'
  import SaisieVraisVotes from '$lib/SaisieVraisVotes.svelte'
  import AllerALaTuile from '$lib/services/AllerALaTuile.svelte'   // 1.23 : contrat 4, « #/a-traiter?tuile=a-cloturer »
  import { dateCourte } from '$lib/dates.ts'
  import { EMISSIONS } from '$lib/pays.js'

  let { onmaj = () => {}, ondeconnecte = () => {} } = $props()

  let t = $state(null)
  let choisi = $state(null)
  let ouverte = $state(null)       // la soirée dont on saisit les vrais votes
  let erreur = $state('')
  let message = $state('')

  // « #/a-traiter?tuile=<id> » ouvre la liste de cette tuile
  const CLES = { 'a-cloturer': 'soirees', hymne: 'hymne', donnees: 'donnees' }
  function tuileVoulue(d) {
    const h = window.location.hash
    const cle = h.includes('?') ? CLES[new URLSearchParams(h.slice(h.indexOf('?') + 1)).get('tuile')] : ''
    return cle && d[cle]?.length ? cle : null
  }
  async function lire() {
    try {
      t = await api.get('/api/a-traiter')
      if (!choisi) choisi = tuileVoulue(t) ?? ['soirees', 'hymne', 'donnees'].find((k) => t[k]?.length) ?? null
      onmaj(t.total)
    } catch (e) {
      if (e.statut === 401) ondeconnecte()
      else erreur = e.message
    }
  }
  onMount(lire)

  const tuiles = [
    { cle: 'soirees', id: 'a-cloturer', nom: 'Soirées à clôturer', icone: Mic, aide: 'les vrais votes, puis la clôture' },
    { cle: 'hymne', id: 'hymne', nom: 'Hymne manquant', icone: Music, aide: 'sans lui, pas d\'ouverture' },
    { cle: 'donnees', id: 'donnees', nom: 'Dossier de données', icone: Database, aide: 'le dossier refuse l\'écriture' },
  ]
  const sous = (s) => `${s.concours} ${s.annee}, ${EMISSIONS[s.emission].toLowerCase()}`
  async function fait(phrase) { message = phrase; ouverte = null; await lire() }
</script>

<header class="mb-5">
  <h1 class="titre">À traiter</h1>
</header>

{#if erreur}<p class="mb-4 text-secondaire text-destructive" role="alert">{erreur}</p>{/if}
{#if message}<p class="mb-4 rounded-xl border px-4 py-2 text-secondaire" role="status">{message}</p>{/if}

<AllerALaTuile pret={t != null} />

{#if ouverte}
  <SaisieVraisVotes soiree={ouverte} onferme={() => (ouverte = null)} onfait={fait} onmaj={lire} />
{:else if t}
  <div class="grid grid-cols-2 gap-3 md:grid-cols-3" role="group" aria-label="Tuiles">
    {#each tuiles as tu (tu.id)}
      {@const Icone = tu.icone}
      {#if t[tu.cle]?.length}
        <Button variant="outline" id={tu.id} data-selection="propre" aria-pressed={choisi === tu.cle} onclick={() => (choisi = tu.cle)}
                class="h-auto min-h-28 w-full flex-col items-stretch justify-start gap-1 rounded-2xl bg-card p-4 text-left font-normal whitespace-normal hover:bg-card aria-pressed:ring-1 aria-pressed:ring-primary">
          <span class="flex items-start justify-between"><Icone class="size-6 text-app-texte" aria-hidden="true" /><span class="chiffre text-grand">{t[tu.cle].length}</span></span>
          <span class="font-medium">{tu.nom}</span>
          <span class="text-secondaire text-muted-foreground">{tu.aide}</span>
        </Button>
      {/if}
    {/each}
  </div>

  {#if t.total === 0}
    <Vide ton="calme" titre="Rien à traiter." texte="Les soirées dévoilées sont clôturées, l'hymne est là et le dossier de données accepte l'écriture." />
  {/if}

  {#if choisi === 'soirees' && t.soirees.length}
    <section class="mt-4" aria-label="Soirées à clôturer">
      <p class="mb-2 text-secondaire text-muted-foreground">Après le dévoilement : les vrais votes du concours, puis la clôture, qui envoie la soirée à carnet et prépare le magazine de Gazette.</p>
      <Repliable titre="Soirées à clôturer" nombre={t.soirees.length}>
        <ul class="grid gap-2 p-2">
          {#each t.soirees as s (s.id)}
            <li class="flex flex-wrap items-center gap-2 rounded-xl border bg-card px-4 py-3">
              <span class="mr-auto min-w-0">
                <span class="block font-medium">{s.nom}</span>
                <span class="block text-secondaire text-muted-foreground">Dévoilée · {dateCourte(s.date ?? s.cree_le)}</span>
                <span class="block text-secondaire">{s.manques.length ? 'Encore à saisir : ' + s.manques.join(' ; ') : 'Vrais votes saisis : prête à clôturer'}</span>
              </span>
              <Button onclick={() => (ouverte = s)} aria-label="Saisir les vrais votes : {s.nom}">Saisir les vrais votes</Button>
            </li>
          {/each}
        </ul>
      </Repliable>
    </section>
  {:else if choisi === 'hymne' && t.hymne.length}
    <section class="mt-4 rounded-2xl border border-destructive/60 bg-card p-4" aria-label="Hymne manquant" data-hymne-manquant>
      <p class="text-courant" role="alert">Sans le son « Hymne d'ouverture », la soirée n'a pas d'ouverture : la télé passe directement au mode d'emploi.</p>
      <Button class="mt-3" variant="outline" href="#/habillage">Déposer l'hymne dans Habillage</Button>
    </section>
  {:else if choisi === 'donnees' && t.donnees.length}
    <section class="mt-4 rounded-2xl border border-destructive/60 bg-card p-4" aria-label="Dossier de données">
      <p class="text-courant" role="alert">Le dossier de données refuse l'écriture : vérifier le volume du NAS (plein, en lecture seule) puis redémarrer Douze points.</p>
    </section>
  {/if}
{:else if !erreur}
  <Attente forme="tuiles" nombre={3} libelle="Lecture de ce qui attend…" />
{/if}
