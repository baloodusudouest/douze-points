<script>
  // 1.9, refait en 1.33 : la saisie des vrais votes d'une soirée dévoilée, puis sa clôture. Les points du vrai jury et du
  // vrai public, le rang officiel (ex æquo départagés par le concours), et pour une demi-finale les qualifiés.
  // « Clôturer » envoie la soirée à carnet et fige le résultat officiel (lu par Gazette pour « Good Evening Europe! »).
  // Clôturer avec ce qui est saisi est permis ; ce qui manque est affiché, et une nouvelle clôture complète plus tard.
  // Employé par « À traiter » (soirée à clôturer) et par « Soirées » (liste « Passées » : clôturer à nouveau).
  //   soiree : { id, nom, demi, manques, a_cloturer }    onferme() : Retour    onfait(phrase) : après une clôture
  import { onMount } from 'svelte'
  import { api } from '$lib/api.js'
  import { normaliser } from '$lib/pays.js'
  import { Button } from '$lib/components/ui/button/index.js'
  import Champ from '$lib/components/Champ.svelte'
  import Drapeau from '$lib/Drapeau.svelte'

  let { soiree, onferme, onfait = () => {}, onmaj = () => {} } = $props()

  let chansons = $state([])
  let saisie = $state({})
  let erreur = $state('')
  let message = $state('')
  let occupe = $state(false)
  let dateFinale = $state('')
  let pret = $state(false)

  onMount(async () => {
    try {
      const d = await api.get(`/api/soirees/${soiree.id}`)
      chansons = d.chansons.map(normaliser)
      saisie = Object.fromEntries(chansons.map((c) => [c.id, {
        jury: c.officiel_jury ?? '', public: c.officiel_public ?? '', rang: c.officiel_rang ?? '',
        qualifie: c.officiel_qualifie === null || c.officiel_qualifie === undefined ? null : !!c.officiel_qualifie,
      }]))
      pret = true
    } catch (e) { erreur = e.message }
  })

  // 1.73 : les vrais votes lus sur GitHub. Ils remplissent les cases vides, à relire avant d'enregistrer ; une case déjà saisie reste.
  async function trouver() {
    erreur = ''; message = ''; occupe = true
    try {
      const { votes, total } = await api.get(`/api/soirees/${soiree.id}/officiel/catalogue`)
      let remplis = 0, gardes = 0
      if (soiree.demi) {
        const connus = Object.values(votes).filter((v) => v.qualifie !== null && v.qualifie !== undefined)
        if (connus.length && Object.values(saisie).some((v) => v.qualifie !== null)) gardes = 1
        else for (const [id, v] of Object.entries(votes)) if (saisie[id] && v.qualifie !== null && v.qualifie !== undefined) { saisie[id].qualifie = v.qualifie; remplis++ }
      } else for (const [id, v] of Object.entries(votes)) {
        if (!saisie[id]) continue
        let neuf = false
        for (const k of ['jury', 'public', 'rang']) {
          if (v[k] === null || v[k] === undefined) continue
          if (saisie[id][k] === '' || saisie[id][k] === null) { saisie[id][k] = v[k]; neuf = true }
          else if (Number(saisie[id][k]) !== v[k]) gardes++
        }
        if (neuf) remplis++
      }
      message = remplis ? `${remplis} pays sur ${total} remplis. Relis, puis enregistre.` + (gardes ? ' Tes saisies différentes sont gardées.' : '')
        : gardes ? 'Rien à remplir : tes saisies sont gardées, même là où elles diffèrent.'
        : Object.keys(votes).length ? (soiree.demi ? 'Les qualifiés ne sont pas encore connus.' : 'Tout est déjà rempli.')
        : 'Pas encore publiés. En 2026, ils sont arrivés six jours après la finale.'
    } catch (e) { erreur = e.message } finally { occupe = false }
  }

  const corps = () => ({ resultats: Object.entries(saisie).map(([id, v]) => soiree.demi
    ? { chanson_id: +id, qualifie: !!v.qualifie }
    : { chanson_id: +id, jury: v.jury, public: v.public, rang: v.rang }) })
  async function enregistrer() {
    erreur = ''; message = ''; occupe = true
    try {
      await api.put(`/api/soirees/${soiree.id}/officiel`, corps())
      message = 'Vrais votes enregistrés.'
      onmaj()
    } catch (e) { erreur = e.message } finally { occupe = false }
  }
  async function cloturer() {
    erreur = ''; message = ''; occupe = true
    try {
      await api.put(`/api/soirees/${soiree.id}/officiel`, corps())
      const r = await api.post(`/api/soirees/${soiree.id}/cloturer`, soiree.demi && dateFinale ? { date_finale: dateFinale } : {})
      onfait(`Soirée clôturée : le résultat officiel est enregistré · ${r.carnet || 'carnet : rien à envoyer'}.` + (r.film ? ` ${r.film}` : ''))
    } catch (e) { erreur = e.message } finally { occupe = false }
  }
  const qualifies = $derived(soiree.demi ? Object.values(saisie).filter((v) => v.qualifie).length : 0)
</script>

<section class="rounded-2xl border bg-card p-5" aria-label="Vrais votes de {soiree.nom}">
  <div class="flex flex-wrap items-start gap-3">
    <div class="mr-auto min-w-0">
      <h2 class="text-intertitre font-semibold">{soiree.nom}</h2>
      <p class="text-secondaire text-muted-foreground">{soiree.demi
        ? 'Demi-finale : le soir même, l\'Europe ne publie que les qualifiés. Coche-les ; les points arriveront après la finale (nouvelle clôture).'
        : 'Les points du vrai jury et du vrai public. Le rang officiel ne sert qu\'en cas d\'ex æquo départagé par le concours.'}</p>
    </div>
    <Button variant="outline" onclick={onferme}>Retour</Button>
  </div>

  {#if erreur}<p class="mt-3 text-secondaire text-destructive" role="alert">{erreur}</p>{/if}
  {#if message}<p class="mt-3 text-secondaire text-app-texte" role="status">{message}</p>{/if}

  {#if pret}
    {#if soiree.demi}
      <p class="mt-3 text-secondaire" role="status">{qualifies} qualifié{qualifies > 1 ? 's' : ''} coché{qualifies > 1 ? 's' : ''} (en général 10).</p>
      <ul class="mt-2 grid gap-1 sm:grid-cols-2" aria-label="Qualifiés">
        {#each chansons as c (c.id)}
          <li>
            <label class="ligne-q">
              <input type="checkbox" checked={!!saisie[c.id].qualifie} onchange={(e) => (saisie[c.id].qualifie = e.currentTarget.checked)} />
              <span class="truncate">{c.ordre}. <Drapeau pays={c.pays} code={c.code_pays} />{c.pays}</span>
            </label>
          </li>
        {/each}
      </ul>
      <Champ class="mt-4" label="Date de la finale" aide="Pour « Rendez-vous samedi » dans le magazine. Facultatif.">
        <input type="date" class="saisie" bind:value={dateFinale} />
      </Champ>
    {:else}
      <div class="mt-3 grid grid-cols-[minmax(0,1fr)] gap-1" role="table" aria-label="Vrais votes">
        <div class="vrai text-petit text-muted-foreground" role="row"><span></span><span>Jury</span><span>Public</span><span>Rang</span></div>
        {#each chansons as c (c.id)}
          <div class="vrai" role="row">
            <span class="truncate">{c.ordre}. <Drapeau pays={c.pays} code={c.code_pays} />{c.pays}</span>
            <input class="saisie nombre" type="number" min="0" inputmode="numeric" bind:value={saisie[c.id].jury} aria-label="{c.pays} : vrais points du jury" />
            <input class="saisie nombre" type="number" min="0" inputmode="numeric" bind:value={saisie[c.id].public} aria-label="{c.pays} : vrais points du public" />
            <input class="saisie nombre" type="number" min="1" inputmode="numeric" bind:value={saisie[c.id].rang} aria-label="{c.pays} : rang officiel (si ex æquo)" />
          </div>
        {/each}
      </div>
    {/if}

    {#if soiree.manques?.length}<p class="mt-3 text-secondaire text-muted-foreground">Encore à saisir : {soiree.manques.join(' ; ')}. Tu peux clôturer quand même et compléter plus tard.</p>{/if}
    <div class="mt-4 flex flex-wrap gap-2">
      <Button onclick={enregistrer} disabled={occupe}>Enregistrer</Button>
      <Button variant="outline" onclick={trouver} disabled={occupe} data-trouver-votes>Chercher les vrais votes</Button>
      <Button variant="valider" onclick={cloturer} disabled={occupe}>{soiree.a_cloturer ? 'Clôturer la soirée' : 'Clôturer à nouveau'}</Button>
    </div>
    <p class="mt-2 text-petit text-muted-foreground">La clôture envoie la soirée à carnet et fige le résultat officiel lu par Gazette. Une nouvelle clôture remplace la soirée dans carnet et refait le résultat officiel.</p>
  {/if}
</section>

<style>
  .vrai { display: grid; grid-template-columns: minmax(0, 1fr) 4.5rem 4.5rem 3.5rem; gap: 0.4rem; align-items: center; }
  .nombre { width: 100%; padding: 0 0.5rem; text-align: right; }
  .ligne-q { display: flex; min-height: 2.75rem; align-items: center; gap: 0.6rem; border-radius: 0.6rem; border: 1px solid var(--border); padding: 0 0.75rem; }
  .ligne-q input { width: 1.2rem; height: 1.2rem; accent-color: var(--primary); }
</style>
