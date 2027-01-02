<script>
  // 1.82 : « Importer l'habillage » : le décor d'une soirée. Les sons et les vidéos suivent l'émission tout seuls. Finale de l'Eurovision : le
  // décor officiel de l'année, en graphique, 3D ou photo. Ce qu'une autre soirée a déjà pris est grisé, à la fin, avec son nom ; il reste possible.
  import { api } from '../api.js'
  import { Button } from '../components/ui/button/index.js'
  import VisiteHabillage from '../VisiteHabillage.svelte'
  import Vignette from './Vignette.svelte'
  import { carte, lieuDit, nommer, officielDe, pris, ranger, situer } from './moments.js'
  const EMISSIONS = [['demi1', '1re demi-finale'], ['demi2', '2e demi-finale'], ['finale', 'Finale']], MODES = [['graphique', 'Graphique'], ['volume', '3D'], ['photo', 'Photo']]
  const OUVERTS = ['brouillon', 'ouverte']          // après le début du dévoilement, le décor ne change plus
  let id = $state(Number(location.hash.match(/[?&]soiree=(\d+)/)?.[1]) || 0)
  let soiree = $state.raw(null), soirees = $state.raw([]), tous = $state.raw([]), lieux = $state.raw([]), noms = $state.raw({})
  let choix = $state(null), mode = $state('graphique'), filtre = $state('graphique'), anime = $state(false), occupe = $state(false), erreur = $state(''), pret = $state(false)

  async function lire() {
    erreur = ''
    try {
      const [s, toutes, r, e] = await Promise.all([id ? api.get(`/api/soirees/${id}`) : null, api.get('/api/soirees'), api.get('/api/habillages?donnees=1'), api.get('/api/emissions')])
      soiree = s; soirees = toutes; tous = r.habillages; lieux = r.lieux; noms = Object.fromEntries(e.emissions.map((x) => [x.cle, x.nom]))
      choix = s?.habillage?.id ?? ''; anime = false
      const o = officielDe(r.lieux, s ?? {})
      // une finale sans décor : l'officiel de l'année est proposé d'avance
      if (s && !choix && s.emission === 'finale' && o) choix = o.graphique[0]?.habillage ?? ''
      const la = o && MODES.find(([m]) => o[m].some((v) => v.habillage === choix))
      mode = la?.[0] ?? 'graphique'
      filtre = choix ? situer(tous.find((h) => h.id === choix) ?? { id: choix }, lieux).mode : 'graphique'
      pret = true
    } catch (x) { erreur = x.message }
  }
  lire()

  const officiel = $derived(soiree?.emission === 'finale' ? officielDe(lieux, soiree) : null)
  const vOfficiel = $derived(officiel?.[mode].find((v) => v.habillage) ?? null)
  const par = (x) => tous.find((h) => h.id === x) ?? null
  const choisi = $derived(par(choix)), dejaPris = $derived(choisi ? pris(choisi, id) : [])
  const places = $derived(ranger(tous, id).map((h) => ({ h, ...situer(h, lieux), pris: pris(h, id) })))
  const nomDe = (p) => (p.lieu ? lieuDit(p.lieu) : p.h.nom), lieuDe = lieuDit
  // les trois soirées de la même édition ; celle qui n'existe pas encore se voit, sans se toucher
  const edition = $derived(soiree ? EMISSIONS.map(([cle, sorte]) => ({ cle, sorte, soiree: cle === soiree.emission ? soiree : soirees.find((x) => x.emission === cle && x.annee === soiree.annee && x.concours === soiree.concours && !x.test) ?? null })) : [])
  const fige = $derived(soiree && !OUVERTS.includes(soiree.etat))

  function passer(s) { if (s.id === id) return; id = s.id; pret = false; history.replaceState(null, '', `#/habillage/importer?soiree=${id}`); lire() }
  async function importer() {
    occupe = true; erreur = ''
    try { await api.put(`/api/soirees/${id}/habillage`, { habillage: choix }); location.hash = `#/soiree/${id}` } catch (x) { erreur = x.message } finally { occupe = false }
  }
</script>

<header class="mb-5 flex flex-wrap items-center gap-3">
  <div class="mr-auto min-w-0">{#if soiree}<p class="text-secondaire text-muted-foreground">{soiree.nom}</p>{/if}<h1 class="titre">Importer l'habillage</h1></div>
  <Button variant="outline" href={id ? `#/soiree/${id}` : '#/soirees'} data-revenir-soiree>Revenir à la soirée</Button>
</header>
{#if erreur}<p class="mb-3 text-secondaire text-destructive" role="alert">{erreur}</p>{/if}
{#if !id}<p class="text-secondaire">Ouvre d'abord une soirée : son décor se choisit ici ensuite.</p>{/if}

{#if pret && soiree}
  <div class="grid gap-5" data-importer={soiree.id}>
    {#if edition.some((e) => e.cle === soiree.emission)}
      <ul class="grid gap-3 sm:grid-cols-3" aria-label="Les émissions de l'édition">
        {#each edition as e (e.cle)}{@const d = e.soiree && (e.soiree.id === id ? choisi : par(e.soiree.habillage?.id ?? ''))}
          <li><Button variant="ghost" class="h-auto w-full justify-start gap-3 rounded-xl border p-2.5 text-left font-normal whitespace-normal {e.soiree?.id === id ? 'border-primary! bg-primary/22!' : 'border-border! bg-card!'} text-foreground!" aria-pressed={e.soiree?.id === id} disabled={!e.soiree} onclick={() => passer(e.soiree)} data-emission={e.cle}>
            <span class="w-24 shrink-0"><Vignette src={carte(d, lieux)} habillage={d} /></span>
            <span class="min-w-0"><span class="block text-petit text-muted-foreground">{e.sorte}</span><span class="block font-semibold">{noms[e.cle]}</span><span class="block text-petit text-muted-foreground">{d ? nommer(d, lieux).filter(Boolean).join(', ') : 'Pas encore créée'}</span></span>
          </Button></li>
        {/each}
      </ul>
    {/if}
    {#if fige}<p class="rounded-xl border px-4 py-3 text-secondaire" role="status">Le dévoilement a commencé : le décor de cette soirée ne change plus.</p>{/if}

    {#if officiel && !fige}
      <section class="officiel" aria-label="L'habillage officiel" data-officiel={officiel.id}>
        <div class="grand"><Vignette src={vOfficiel?.image ? `/modes/${vOfficiel.image}.webp` : ''} habillage={vOfficiel && par(vOfficiel.habillage)} /></div>
        <div class="grid content-center gap-4 p-5">
          <div><p class="text-secondaire text-muted-foreground">L'officiel de l'année</p><h2 class="text-grand font-light">{lieuDe(officiel)}</h2>
            {#if vOfficiel?.nom}<p class="text-secondaire">{vOfficiel.nom}</p>{/if}</div>
          <div class="flex flex-wrap gap-2" role="group" aria-label="Version">
            {#each MODES as [m, nom] (m)}<Button variant="outline" aria-pressed={mode === m} disabled={!officiel[m].some((v) => v.habillage)} onclick={() => (mode = m)} data-version={m}>{nom}</Button>{/each}</div>
          <div><Button disabled={!vOfficiel || choix === vOfficiel.habillage} onclick={() => (choix = vOfficiel.habillage)} data-prendre-officiel>{vOfficiel && choix === vOfficiel.habillage ? 'Choisi pour la finale' : 'Prendre pour la finale'}</Button></div>
        </div>
      </section>
    {/if}

    {#if !fige}
      <section aria-label="Les décors">
        <div class="flex flex-wrap items-center gap-2"><h2 class="mr-auto text-intertitre font-semibold">{officiel ? 'Ou un autre décor' : 'Choisis le décor'}</h2>
          {#each [...MODES, ['perso', 'Les tiens']] as [m, nom] (m)}{#if m !== 'perso' || places.some((p) => p.mode === 'perso')}<Button variant="outline" aria-pressed={filtre === m} onclick={() => (filtre = m)} data-filtre={m}>{nom}</Button>{/if}{/each}</div>
        <ul class="grille mt-3" aria-label="Les décors">
          {#each places.filter((p) => p.mode === filtre) as p (p.h.id)}{@const on = p.h.id === choix}
            <li><Button variant="ghost" class="h-auto w-full flex-col items-stretch justify-start gap-2 rounded-xl border-2 p-2 text-left font-normal whitespace-normal {on ? 'border-primary! bg-primary/22!' : 'border-transparent!'} text-foreground!" aria-pressed={on} onclick={() => { choix = p.h.id; anime = false }} data-habillage={p.h.id || 'coeurs'} data-pris={p.pris.length ? 'oui' : 'non'}>
              <span class:gris={p.pris.length && !on}><Vignette src={carte(p.h, lieux)} habillage={p.h} /></span>
              <span class="text-secondaire font-medium">{nomDe(p)}<span class="block text-petit font-normal text-muted-foreground">{on ? 'Choisi' : p.pris.length ? `Déjà pris : ${p.pris[0].nom}${p.pris.length > 1 ? `, et ${p.pris.length - 1} autre${p.pris.length > 2 ? 's' : ''}` : ''}` : p.vue?.nom ? p.vue.nom : p.h.id ? (p.h.groupe === 'themes' ? 'Thème personnel' : p.h.groupe === 'perso' ? 'Le tien' : 'Libre') : 'Le principal'}</span></span>
            </Button></li>
          {/each}
        </ul>
      </section>

      <section class="choix" aria-label="Ton choix" data-ton-choix={choix || 'coeurs'}>
        {#if anime && choisi}<div class="basis-full"><VisiteHabillage habillage={choisi} /></div>{/if}
        <div class="w-28 shrink-0"><Vignette src={carte(choisi, lieux)} habillage={choisi} /></div>
        <p class="min-w-0 flex-1 basis-40"><span class="block font-semibold">{choisi ? nomDe({ h: choisi, ...situer(choisi, lieux) }) : ''}</span>
          {#if choisi && nommer(choisi, lieux)[1]}<span class="block text-petit text-muted-foreground">{nommer(choisi, lieux)[1]}</span>{/if}
          <span class="block text-petit text-muted-foreground">{noms[soiree.emission] ? `Sons et vidéos : ${noms[soiree.emission]}` : `Sons et vidéos : ${noms.repli ?? 'le repli'}`}</span>
          {#if dejaPris.length}<span class="block text-petit text-relancer" data-deja-pris>Déjà pris : {dejaPris.map((x) => x.nom).join(', ')}. Tu peux le reprendre.</span>{/if}</p>
        <div class="flex flex-wrap gap-2"><Button variant="outline" aria-expanded={anime} onclick={() => (anime = !anime)}>{anime ? 'Arrêter' : 'Voir animé'}</Button>
          <Button disabled={occupe || !choisi} onclick={importer} data-importer-decor>Importer dans la soirée</Button></div>
      </section>
    {/if}
  </div>
{/if}

<style>
  .officiel { display: grid; overflow: hidden; border: 1px solid var(--border); border-radius: 1rem; background: var(--card); }
  .officiel .grand :global(:is(img, canvas)) { border-radius: 0 !important; }
  .grille { display: grid; grid-template-columns: repeat(auto-fill, minmax(9.5rem, 1fr)); gap: 0.5rem; }
  .gris { display: block; filter: grayscale(1) brightness(0.55); }
  .choix { position: sticky; bottom: calc(4.5rem + env(safe-area-inset-bottom)); z-index: 5; display: flex; flex-wrap: wrap; align-items: center; gap: 0.75rem 1rem; max-height: 85dvh; overflow-y: auto; border: 1px solid var(--primary); border-radius: 1rem; background: var(--popover); padding: 0.75rem; }
  @media (min-width: 56.25rem) { .officiel { grid-template-columns: 3fr 2fr; } .choix { bottom: 1rem; } }
</style>
