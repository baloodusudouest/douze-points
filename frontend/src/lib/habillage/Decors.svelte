<script>
  // 1.82 : Habillage › Les décors. Tous les habillages en images, par mode ; celui qu'on touche s'ouvre à côté (dessus, sur un téléphone).
  import { onMount, tick } from 'svelte'
  import { api } from '../api.js'
  import { Button } from '../components/ui/button/index.js'
  import AjouterIA from './AjouterIA.svelte'
  import DecorOuvert from './DecorOuvert.svelte'
  import Vignette from './Vignette.svelte'
  import { carte, situer } from './moments.js'
  let { session = {} } = $props()
  const MODES = [['graphique', 'Graphiques'], ['volume', '3D'], ['photo', 'Photo'], ['perso', 'Les tiens']]
  let tous = $state.raw([]), lieux = $state.raw([]), mode = $state('graphique'), id = $state(''), erreur = $state(''), ia = $state(false), panneau = $state(null)
  let reglages = $state.raw({}), charges = $state(false), soirees = $state.raw([]), sons = $state.raw([])
  const places = $derived(tous.map((h) => ({ h, ...situer(h, lieux) })))
  const enCours = $derived(lieux.flatMap((l) => (mode === 'perso' ? [] : l[mode]).filter((v) => !v.habillage).map((v) => ({ l, v }))))
  const h = $derived(tous.find((x) => x.id === id) ?? tous[0] ?? null)
  const present = (de) => sons.some((x) => x.nom === de && x.fichier) || ['demi1', 'demi2', 'finale'].every((e) => sons.some((x) => x.nom === `${de}_${e}` && x.fichier))
  async function lire() { try { const r = await api.get('/api/habillages?donnees=1'); tous = r.habillages; lieux = r.lieux } catch (x) { erreur = x.message } }
  const lireSoirees = () => api.get('/api/soirees').then((r) => (soirees = r)).catch(() => {})
  async function ouvrir(x) { id = x.id; await tick(); if (panneau.getBoundingClientRect().top < 0 || innerWidth < 900) panneau.scrollIntoView({ block: 'start', behavior: 'smooth' }) }
  async function supprimer(x) { try { await api.del(`/api/habillages/${x.id}`); id = ''; await lire() } catch (y) { erreur = y.message } }
  onMount(async () => {
    lire(); lireSoirees(); api.get('/api/sons').then((r) => (sons = r)).catch(() => {})
    const s = await api.get('/api/soirees').catch(() => []), prochaine = s.find((x) => ['brouillon', 'ouverte'].includes(x.etat) && x.habillage?.id)
    if (!id && prochaine) id = prochaine.habillage.id          // au départ : celui d'une soirée à venir
    const r = await api.get('/api/reglages').catch(() => null)
    if (r) { reglages = r.reglages ?? r; charges = true }
  })
</script>

{#if erreur}<p class="mb-3 text-secondaire text-destructive" role="alert">{erreur}</p>{/if}
<div class="flex flex-wrap items-center gap-2" data-les-decors>
  {#each MODES as [cle, nom] (cle)}{@const n = places.filter((x) => x.mode === cle).length}
    {#if n || cle !== 'perso'}<Button variant="outline" aria-pressed={mode === cle} onclick={() => (mode = cle)} data-mode={cle}>{nom} <span class="tabular-nums opacity-75">{n}</span></Button>{/if}
  {/each}
  <Button variant="outline" class="ml-auto" aria-expanded={ia} onclick={() => (ia = !ia)} data-ajouter-ia>{ia ? 'Fermer' : 'Ajouter avec une IA'}</Button>
</div>
{#if ia}<div class="mt-4"><AjouterIA {tous} ongarde={async (neuf) => { await lire(); mode = 'perso'; id = neuf }} /></div>{/if}

<div class="deux mt-4">
  <aside bind:this={panneau} class="scroll-mt-4" aria-label="Le décor ouvert">
    {#if h}<DecorOuvert {h} {lieux} {reglages} {charges} {soirees} {lireSoirees} hymneManque={!session.terre_en_choix && !present('hymne')} terreEnChoix={!!session.terre_en_choix}
      onenregistre={(r) => (reglages = r.reglages ?? r)} onsupprimer={supprimer} />{/if}
  </aside>
  <ul class="grille" aria-label="Les décors">
    {#each places.filter((x) => x.mode === mode) as x (x.h.id)}
      <li><Button variant="ghost" class="h-auto w-full flex-col items-stretch justify-start gap-2 rounded-xl border-2 p-2 text-left font-normal whitespace-normal {h?.id === x.h.id ? 'border-primary! bg-primary/22!' : 'border-transparent!'} text-foreground!" aria-pressed={h?.id === x.h.id} onclick={() => ouvrir(x.h)} data-decor={x.h.id || 'coeurs'}>
        <Vignette src={carte(x.h, lieux)} habillage={x.h} />
        <span class="text-secondaire font-medium">{x.vue?.nom || x.h.nom}<span class="block text-petit font-normal text-muted-foreground">{x.vue?.nom ? [x.lieu.ville, x.lieu.annee].filter(Boolean).join(' ') : x.h.id ? (x.h.groupe === 'themes' ? 'Thème personnel' : x.h.groupe === 'perso' ? (x.h.essai ? "À l'essai" : 'Le tien') : "Les couleurs de l'édition") : 'Le principal'}</span></span>
      </Button></li>
    {/each}
    {#each enCours as { l, v } (l.id + v.nom)}
      <li class="grid content-start gap-2 p-2 opacity-60" data-etat="en-cours">{#if v.image}<Vignette src={`/modes/${v.image}.webp`} />{/if}<span class="text-secondaire">{v.nom}<span class="block text-petit text-muted-foreground">{[l.ville, l.annee].filter(Boolean).join(' ')}, pas encore fait</span></span></li>
    {/each}
  </ul>
</div>

<style>
  .deux { display: grid; align-items: start; gap: 1rem; }
  .grille { display: grid; grid-template-columns: repeat(auto-fill, minmax(9.5rem, 1fr)); gap: 0.5rem; }
  @media (min-width: 68rem) {
    .deux { grid-template-columns: minmax(0, 1fr) 21rem; }
    .deux aside { order: 2; }
  }
</style>
