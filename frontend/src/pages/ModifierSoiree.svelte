<script>
  import Drapeau from '$lib/Drapeau.svelte'
  import Repliable from '$lib/components/Repliable.svelte'
  // 1.18 : modifier une soirée déjà créée, au lieu de la supprimer et de la recréer.
  // Jusqu'au dévoilement : informations (concours, ville, année, émission, titre) et chansons (ajouter à sa place,
  // retirer avec confirmation du nombre de notes effacées, monter / descendre dans l'ordre de passage).
  // Après le dévoilement : le titre seul (les images se changent toujours dans leur bloc).
  // Soirée ouverte : une chanson ajoutée rouvre les classements déjà envoyés (bandeau sur les téléphones).
  import { onMount } from 'svelte'
  import { api } from '$lib/api.js'
  import { EMISSIONS, titreEvenement } from '$lib/pays.js'
  import { Button } from '$lib/components/ui/button/index.js'
  import ArrowUp from '@lucide/svelte/icons/arrow-up'
  import ArrowDown from '@lucide/svelte/icons/arrow-down'
  import X from '@lucide/svelte/icons/x'
  let { soiree, onferme = () => {}, onchange = async () => {} } = $props()
  let concours = $state([])            // la liste réglée dans Réglages (lue à l'ouverture du panneau)
  onMount(async () => {
    try { concours = (await api.get('/api/concours')).filter((c) => c.actif).map((c) => c.nom) } catch { /* la soirée garde le sien */ }
  })

  // 1.51 : l'habillage des écrans de la télé. Il part tout de suite, sans « Enregistrer » : la télé le prend dans la seconde
  let habillages = $state([])
  let habillage = $state(soiree.habillage?.id ?? '')
  onMount(async () => { try { habillages = (await api.get('/api/habillages')).habillages } catch { /* le choix ne s'affiche pas */ } })
  const habiller = () => essayer(async () => {
    try { await api.put(`/api/soirees/${soiree.id}/habillage`, { habillage }) } catch (e) { habillage = soiree.habillage?.id ?? ''; throw e }
    message = `La télé prend l'habillage « ${habillages.find((h) => h.id === habillage)?.nom} ».`
    await onchange()
  })

  const modifiable = $derived(soiree.etat === 'brouillon' || soiree.etat === 'ouverte')
  // les champs du formulaire, partis de la soirée telle qu'elle est à l'ouverture du panneau (copie voulue)
  let infos = $state({ concours: soiree.concours, ville: soiree.ville || '', annee: soiree.annee, emission: soiree.emission, nom: soiree.nom, date: soiree.date || '', heure: soiree.heure || '' })
  let chansons = $state(soiree.chansons.map((c) => ({ ...c })))
  let nouvelle = $state({ pays: '', artiste: '', titre: '', apres: '' })   // apres : '' = à la fin, '0' = en premier
  let aRetirer = $state(null)          // { chanson, notes } en attente de confirmation
  let message = $state('')
  let erreur = $state('')
  let occupe = $state(false)

  let depart = { date: soiree.date || '', heure: soiree.heure || '' }   // 1.35 : date et heure ne partent que si elles ont changé
  const titreAuto = $derived(titreEvenement({ concours: infos.concours, annee: infos.annee, emission: infos.emission, ville: infos.ville }))

  async function essayer(action) {
    erreur = ''; message = ''; occupe = true
    try { await action() } catch (e) { erreur = e.message || 'Ça n\'a pas marché.' } finally { occupe = false }
  }
  const enregistrerInfos = (e) => { e.preventDefault(); essayer(async () => {
    const corps = modifiable ? { ...infos, annee: Number(infos.annee) } : { nom: infos.nom }
    for (const k of ['date', 'heure']) if (modifiable && infos[k] === depart[k]) delete corps[k]
    const r = await api.put(`/api/soirees/${soiree.id}`, corps)
    depart = { date: infos.date, heure: infos.heure }
    infos.nom = r.nom
    message = 'Informations enregistrées.'
    await onchange()
  }) }
  const ajouter = (e) => { e.preventDefault(); essayer(async () => {
    const corps = { pays: nouvelle.pays, artiste: nouvelle.artiste, titre: nouvelle.titre }
    if (nouvelle.apres !== '') corps.apres = Number(nouvelle.apres)
    const r = await api.post(`/api/soirees/${soiree.id}/chansons/ajouter`, corps)
    chansons = r.chansons
    message = `${nouvelle.pays} ajoutée.` + (r.rouverts ? ` ${r.rouverts} classement${r.rouverts > 1 ? 's' : ''} envoyé${r.rouverts > 1 ? 's' : ''} rouvert${r.rouverts > 1 ? 's' : ''} : ils la noteront et renverront.` : '')
    nouvelle = { pays: '', artiste: '', titre: '', apres: '' }
    await onchange()
  }) }
  const demanderRetrait = (c) => essayer(async () => {
    aRetirer = { chanson: c, notes: (await api.get(`/api/chansons/${c.id}/notes`)).notes }
  })
  const retirer = () => essayer(async () => {
    const r = await api.del(`/api/chansons/${aRetirer.chanson.id}`)
    message = `${aRetirer.chanson.pays} retirée` + (r.notes_effacees ? ` (${r.notes_effacees} note${r.notes_effacees > 1 ? 's' : ''} effacée${r.notes_effacees > 1 ? 's' : ''}).` : '.')
    chansons = r.chansons; aRetirer = null
    await onchange()
  })
  const deplacer = (i, sens) => essayer(async () => {
    const ids = chansons.map((c) => c.id)
    const j = i + sens
    if (j < 0 || j >= ids.length) return
    ;[ids[i], ids[j]] = [ids[j], ids[i]]
    chansons = (await api.put(`/api/soirees/${soiree.id}/ordre`, { chansons: ids })).chansons
    await onchange()
  })
  function touche(e) { if (e.key === 'Escape') onferme() }
</script>

<svelte:window onkeydown={touche} />

<section class="mb-4 rounded-2xl border border-primary/50 bg-card p-5" aria-label="Modifier la soirée" data-modifier-soiree>
  <div class="flex items-center gap-3">
    <h2 class="mr-auto text-intertitre font-semibold">Modifier la soirée</h2>
    <Button variant="outline" size="sm" onclick={onferme}>Fermer</Button>
  </div>
  {#if !modifiable}
    <p class="mt-1 text-secondaire text-muted-foreground">Le dévoilement a commencé : seul le titre se modifie encore. Les images se changent dans leur bloc.</p>
  {/if}

  {#if modifiable && habillages.length}
    <label class="mt-4 grid gap-1 text-secondaire">Habillage de la télé
      <select class="saisie" bind:value={habillage} onchange={habiller} disabled={occupe} data-habillage>
        <option value="">Cœurs</option>
        {#each [['perso', 'Les tiens'], ['editions', 'Éditions du concours'], ['styles', 'Styles']] as [cle, titre] (cle)}{@const ceux = habillages.filter((h) => h.groupe === cle)}
          {#if ceux.length}<optgroup label={titre}>{#each ceux as h (h.id)}<option value={h.id}>{h.nom}</option>{/each}</optgroup>{/if}
        {/each}
      </select>
      <span class="text-petit text-muted-foreground">{habillages.find((h) => h.id === habillage)?.description} Une vidéo de l'ouverture déjà tournée est à refaire si tu en changes.</span>
    </label>
  {/if}

  <form class="mt-4 grid gap-3 sm:grid-cols-2" onsubmit={enregistrerInfos} aria-label="Informations de la soirée">
    {#if modifiable}
      <label class="grid gap-1 text-secondaire">Concours
        <select class="saisie" bind:value={infos.concours} aria-label="Concours">
          {#each [...new Set([soiree.concours, ...concours])] as c (c)}<option value={c}>{c}</option>{/each}
        </select>
      </label>
      <label class="grid gap-1 text-secondaire">Émission
        <select class="saisie" bind:value={infos.emission} aria-label="Émission">
          {#each Object.entries(EMISSIONS) as [cle, libelle] (cle)}<option value={cle}>{libelle}</option>{/each}
        </select>
      </label>
      <label class="grid gap-1 text-secondaire">Ville
        <input class="saisie" bind:value={infos.ville} maxlength="60" placeholder="Ville du concours" />
      </label>
      <label class="grid gap-1 text-secondaire">Année
        <input class="saisie" type="number" min="1956" max="2100" bind:value={infos.annee} required />
      </label>
      <label class="grid gap-1 text-secondaire">Date de la soirée
        <input class="saisie" type="date" bind:value={infos.date} />
      </label>
      <label class="grid gap-1 text-secondaire">Heure
        <input class="saisie" type="time" bind:value={infos.heure} />
      </label>
    {/if}
    <label class="grid gap-1 text-secondaire sm:col-span-2">Titre
      <input class="saisie" bind:value={infos.nom} maxlength="80" placeholder={titreAuto} />
      <span class="text-petit text-muted-foreground">Vide : « {titreAuto} ».</span>
    </label>
    <div class="sm:col-span-2"><Button type="submit" disabled={occupe}>Enregistrer les informations</Button></div>
  </form>

  {#if modifiable}
    <h3 class="mt-6 font-semibold">Chansons <span class="font-normal text-muted-foreground">{chansons.length}</span></h3>
    {#if soiree.etat === 'ouverte'}
      <p class="mt-1 text-petit text-muted-foreground">Soirée en cours : une chanson ajoutée rouvre les classements déjà envoyés ; une chanson retirée emporte ses notes.</p>
    {/if}
    <Repliable class="mt-2" titre="Ordre de passage" nombre={chansons.length}>
    <ol class="grid gap-1 p-2" aria-label="Ordre de passage">
      {#each chansons as c, i (c.id)}
        <li class="flex items-center gap-2 rounded-lg border px-2 py-1 text-secondaire" data-chanson={c.pays}>
          <span class="w-6 text-right text-muted-foreground">{c.ordre}</span>
          <span class="min-w-0 flex-1 truncate"><Drapeau pays={c.pays} code={c.code_pays} />{c.pays}<span class="text-muted-foreground">{c.artiste ? ` · ${c.artiste}` : ''}{c.titre ? `, ${c.titre}` : ''}</span></span>
          <Button variant="ghost" size="icon" class="text-muted-foreground" aria-label="Monter {c.pays}" disabled={i === 0 || occupe} onclick={() => deplacer(i, -1)}><ArrowUp class="size-4" aria-hidden="true" /></Button>
          <Button variant="ghost" size="icon" class="text-muted-foreground" aria-label="Descendre {c.pays}" disabled={i === chansons.length - 1 || occupe} onclick={() => deplacer(i, 1)}><ArrowDown class="size-4" aria-hidden="true" /></Button>
          <Button variant="ghost" size="icon" class="text-muted-foreground" aria-label="Retirer {c.pays}" disabled={occupe} onclick={() => demanderRetrait(c)}><X class="size-4" aria-hidden="true" /></Button>
        </li>
      {/each}
    </ol>
    </Repliable>
    {#if aRetirer}
      <div class="mt-3 rounded-xl border border-destructive/60 p-4 text-secondaire" role="alertdialog" aria-label="Retirer {aRetirer.chanson.pays}">
        <p class="font-medium">Retirer {aRetirer.chanson.pays} ?</p>
        <p class="mt-1 text-muted-foreground">{aRetirer.notes ? `${aRetirer.notes} note${aRetirer.notes > 1 ? 's' : ''} déjà donnée${aRetirer.notes > 1 ? 's' : ''} seront effacée${aRetirer.notes > 1 ? 's' : ''}, ainsi que sa place dans les classements.` : 'Personne ne l\'a encore notée.'}</p>
        <div class="mt-3 flex gap-2"><Button variant="destructive" onclick={retirer} disabled={occupe}>Retirer</Button><Button variant="outline" onclick={() => (aRetirer = null)}>Annuler</Button></div>
      </div>
    {/if}

    <form class="mt-4 grid gap-3 rounded-xl border p-4 sm:grid-cols-2" onsubmit={ajouter} aria-label="Ajouter une chanson">
      <p class="text-secondaire font-medium sm:col-span-2">Ajouter une chanson</p>
      <label class="grid gap-1 text-secondaire">Pays<input class="saisie" bind:value={nouvelle.pays} maxlength="60" required /></label>
      <label class="grid gap-1 text-secondaire">Place
        <select class="saisie" bind:value={nouvelle.apres} aria-label="Place dans l'ordre de passage">
          <option value="">À la fin</option>
          <option value="0">En premier</option>
          {#each chansons as c (c.id)}<option value={String(c.id)}>Après {c.ordre}. {c.pays}</option>{/each}
        </select>
      </label>
      <label class="grid gap-1 text-secondaire">Artiste<input class="saisie" bind:value={nouvelle.artiste} maxlength="120" /></label>
      <label class="grid gap-1 text-secondaire">Titre de la chanson<input class="saisie" bind:value={nouvelle.titre} maxlength="120" /></label>
      <div class="sm:col-span-2"><Button type="submit" variant="outline" disabled={occupe || !nouvelle.pays.trim()}>Ajouter la chanson</Button></div>
    </form>
  {/if}

  {#if message}<p class="mt-3 text-secondaire text-muted-foreground" role="status">{message}</p>{/if}
  {#if erreur}<p class="mt-3 text-secondaire text-destructive" role="alert">{erreur}</p>{/if}
</section>
