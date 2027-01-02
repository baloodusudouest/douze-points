<script>
  // 1.58 (propositions A du 28/12/2026) : une fois le dévoilement fini, les invités explorent la soirée par quatre onglets : « La soirée »
  // (l'écran d'avant, donné par `children`), « Les pays » (toutes les notes et tous les mots sur un pays), « Les invités » (tout ce qu'un
  // invité a noté) et « Le décor » (l'explication de la télé, pour l'année de la soirée seulement). On passe d'un pays à un invité d'un toucher.
  import { tick } from 'svelte'
  import ChevronLeft from '@lucide/svelte/icons/chevron-left'
  import ChevronRight from '@lucide/svelte/icons/chevron-right'
  import BoutonNu from '$lib/components/ui/button/bouton-nu.svelte'
  import Drapeau from '$lib/Drapeau.svelte'
  import PhotoCoeur from '$lib/PhotoCoeur.svelte'
  import { note } from '$lib/pays.js'
  import ThumbsUp from '@lucide/svelte/icons/thumbs-up'
  import Bookmark from '@lucide/svelte/icons/bookmark'
  import BookmarkCheck from '@lucide/svelte/icons/bookmark-check'
  import { direPlus } from '$lib/plus.js'
  import TexteDecor from './TexteDecor.svelte'
  let { appel, resultats, parId, moi = null, decor = false, envies = [], onvoulue = null, portrait = () => null, children } = $props()

  let vue = $state('soiree')
  let gens = $state(null), erreur = $state('')
  let pays = $state(null), invite = $state(null)
  let clins = $state(null), erreurDecor = $state('')

  // le classement de la soirée, puis notre pays (sans points)
  let rangs = $derived([...resultats.classement.map((l) => ({ id: l.chanson, rang: l.rang, total: l.total })),
    ...Object.values(parId).filter((c) => c.hors_points).map((c) => ({ id: c.id, rang: null, total: 0 }))])
  let i = $derived(Math.max(0, rangs.findIndex((r) => r.id === pays)))
  let ici = $derived(rangs[i]), chanson = $derived(ici && parId[ici.id])
  let votes = $derived((gens || []).flatMap((g) => { const n = g.notes.find((x) => x.chanson === ici?.id); return n ? [{ ...n, id: g.id, prenom: g.prenom, jury: g.jury }] : [] })
    .sort((a, b) => b.note - a.note || b.points - a.points))
  let lui = $derived((gens || []).find((g) => g.id === invite) ?? null)
  let sansNote = $derived(!lui ? [] : Object.values(parId).filter((c) => !lui.notes.some((n) => n.chanson === c.id)).sort((a, b) => a.ordre - b.ordre))          // 1.83
  const moyenne = (l) => Math.round(l.reduce((t, x) => t + x.note, 0) / l.length * 10) / 10
  const rangDit = (r) => (r === 1 ? '1er' : `${r}e`)
  const pointsDits = (n) => (n ? `${n} point${n > 1 ? 's' : ''}` : 'aucun point')

  async function charger() {
    if (gens) return
    erreur = ''
    try {
      gens = await appel('GET', 'notes')
      invite ??= (gens.find((g) => g.id === moi) ?? gens[0])?.id ?? null
    } catch { erreur = 'Les notes ne se chargent pas. Réessaie dans un instant.' }
  }
  async function chargerDecor() {
    erreurDecor = ''
    try { clins = await appel('GET', 'decor') }
    catch { if (!clins) erreurDecor = "L'explication ne se charge pas. Réessaie dans un instant." }
  }
  function aller(cle) {
    vue = cle
    if (cle === 'decor') chargerDecor()
    else if (cle !== 'soiree') charger()
    tick().then(() => { scrollTo(0, 0); document.querySelector('[data-choix-invite] [aria-pressed="true"]')?.scrollIntoView({ block: 'nearest', inline: 'center' }) })
  }
  export function voirPays(id) { pays = id; aller('pays') }
  function voirInvite(id) { invite = id; aller('invites') }
  const voisin = (d) => { pays = rangs[(i + d + rangs.length) % rangs.length].id; scrollTo(0, 0) }

  const ONGLETS = $derived([['soiree', 'La soirée'], ['pays', 'Les pays'], ['invites', 'Les invités'], ...(decor ? [['decor', 'Le décor']] : [])])
</script>

{#snippet valeurs(v)}
  <span class="shrink-0 text-right"><span class="chiffre block text-grand leading-tight font-light">{note(v.note)}</span>
    <span class="block text-petit {v.points ? 'text-primary' : 'text-muted-foreground'}">{pointsDits(v.points)}</span></span>
{/snippet}
{#snippet mot(v)}
  {#if v.plus}<span class="flex items-center gap-1.5 text-petit"><ThumbsUp class="size-3.5 shrink-0 text-primary" aria-label="Petit plus" />{direPlus(v.plus)}</span>{/if}
  {#if v.commentaire}<span class="block text-secondaire break-words whitespace-pre-line italic">«&nbsp;{v.commentaire}&nbsp;»</span>
  {:else}<span class="block text-secondaire text-muted-foreground">Pas de commentaire</span>{/if}
{/snippet}

{#if vue === 'soiree'}
  {@render children?.()}

{:else if vue === 'decor'}
  <section aria-label="Le décor" data-explorer="decor">
    {#if clins}
      <TexteDecor d={clins} />
    {:else}<p class="py-10 text-center text-secondaire text-muted-foreground" role="status">{erreurDecor || 'Lecture…'}</p>{/if}
  </section>

{:else if !gens}
  <div class="py-10 text-center text-secondaire text-muted-foreground" role="status">{erreur || 'Lecture des notes…'}
    {#if erreur}<BoutonNu class="mx-auto mt-3 block min-h-11 underline" onclick={charger}>Réessayer</BoutonNu>{/if}</div>

{:else if vue === 'pays' && chanson}
  <section aria-label="Les notes de {chanson.pays}" data-explorer="pays">
    <div class="flex items-center gap-2">
      <BoutonNu class="nu-explorer-rond" aria-label="Pays précédent" onclick={() => voisin(-1)}><ChevronLeft class="size-5" /></BoutonNu>
      <div class="min-w-0 flex-1 text-center">
        <h2 class="truncate text-grand font-light tracking-tight"><Drapeau pays={chanson.pays} code={chanson.code_pays} />{chanson.pays}</h2>
        <p class="truncate text-secondaire text-muted-foreground">{chanson.artiste}{chanson.titre ? ', ' + chanson.titre : ''}</p>
        <p class="text-secondaire text-muted-foreground">{ici.rang ? `${rangDit(ici.rang)} de la soirée, ${pointsDits(ici.total)}` : 'Notre pays, sans points'}</p>
        {#if onvoulue}{@const voulue = envies.includes(chanson.id)}<BoutonNu class="nu-explorer-envie" aria-pressed={voulue} onclick={() => onvoulue(chanson.id, !voulue)} data-envie>{#if voulue}<BookmarkCheck class="size-4" aria-hidden="true" />{:else}<Bookmark class="size-4" aria-hidden="true" />{/if} À télécharger</BoutonNu>{/if}
      </div>
      <BoutonNu class="nu-explorer-rond" aria-label="Pays suivant" onclick={() => voisin(1)}><ChevronRight class="size-5" /></BoutonNu>
    </div>
    {#if votes.length}
      <dl class="mt-4 grid grid-cols-3 rounded-xl bg-card px-2 py-3 text-center">
        {#each [['Moyenne', moyenne(votes)], ['La plus haute', votes[0].note], ['La plus basse', votes.at(-1).note]] as [nom, v]}
          <div><dt class="text-petit text-muted-foreground">{nom}</dt><dd class="chiffre text-intertitre">{note(v)}</dd></div>
        {/each}
      </dl>
      <ul class="mt-2">
        {#each votes as v (v.id)}
          <li class="border-b"><BoutonNu class="nu-explorer-ligne" onclick={() => voirInvite(v.id)}>
            <span class="size-10 shrink-0"><PhotoCoeur src={portrait(v.id)} prenom={v.prenom} jury={v.jury} /></span>
            <span class="min-w-0 flex-1"><span class="block truncate font-medium">{v.prenom}{#if v.id === moi}<span class="ml-2 text-petit font-normal text-muted-foreground">toi</span>{/if}</span>{@render mot(v)}</span>
            {@render valeurs(v)}
          </BoutonNu></li>
        {/each}
      </ul>
      <p class="mt-3 text-secondaire text-muted-foreground">Touche un prénom pour voir toutes ses notes.</p>
    {:else}<p class="mt-6 rounded-2xl border bg-card p-4 text-secondaire text-muted-foreground">Personne n'a noté cette chanson.</p>{/if}
  </section>

{:else if vue === 'invites' && lui}
  <section aria-label="Les notes de {lui.prenom}" data-explorer="invites">
    <div class="choix" data-choix-invite>
      {#each gens as g (g.id)}
        <BoutonNu class="nu-explorer-invite" aria-pressed={g.id === lui.id} onclick={() => (invite = g.id)}>
          <span class="block size-11"><PhotoCoeur src={portrait(g.id)} prenom={g.prenom} jury={g.jury} /></span><span class="block w-full truncate">{g.prenom}</span></BoutonNu>
      {/each}
    </div>
    <h2 class="mt-4 text-grand font-light tracking-tight">{lui.id === moi ? 'Tes notes' : `Les notes de ${lui.prenom}`}</h2>
    <p class="text-secondaire text-muted-foreground">{lui.notes.length} chanson{lui.notes.length > 1 ? 's' : ''} notée{lui.notes.length > 1 ? 's' : ''}, {note(moyenne(lui.notes))} sur 20 en moyenne</p>
    <ul class="mt-2">
      {#each lui.notes as v (v.chanson)}
        {@const c = parId[v.chanson]}
        {#if c}<li class="border-b"><BoutonNu class="nu-explorer-ligne" onclick={() => voirPays(v.chanson)}>
          <span class="shrink-0 text-grand leading-none"><Drapeau pays={c.pays} code={c.code_pays} seul /></span>
          <span class="min-w-0 flex-1"><span class="block truncate font-medium">{c.pays}</span>{@render mot(v)}</span>
          {@render valeurs(v)}
        </BoutonNu></li>{/if}
      {/each}
      {#each sansNote as c (c.id)}
        <li class="flex min-h-15 items-center gap-3 border-b" data-non-notee><span class="shrink-0 text-grand leading-none"><Drapeau pays={c.pays} code={c.code_pays} seul /></span>
          <span class="min-w-0 flex-1 truncate font-medium">{c.pays}</span><span class="text-secondaire text-muted-foreground">Non notée</span></li>
      {/each}
    </ul>
    <p class="mt-3 text-secondaire text-muted-foreground">Touche un pays pour voir ce que les autres en ont dit.</p>
  </section>
{:else}<p class="py-10 text-center text-secondaire text-muted-foreground">Aucune note ce soir.</p>{/if}

<nav class="fixed inset-x-0 bottom-0 z-10 border-t bg-background/95 px-4 pt-2 pb-[calc(0.5rem+env(safe-area-inset-bottom))] backdrop-blur" aria-label="Explorer la soirée">
  <div class="mx-auto grid max-w-lg auto-cols-fr grid-flow-col gap-1">
    {#each ONGLETS as [cle, nom] (cle)}
      <BoutonNu class="nu-invite-onglet" aria-current={vue === cle ? 'page' : undefined} onclick={() => aller(cle)}>{nom}</BoutonNu>
    {/each}
  </div>
</nav>

<style>
  .choix { display: flex; gap: 0.5rem; overflow-x: auto; margin-inline: -1rem; padding: 0.25rem 1rem 0.5rem; scrollbar-width: none; overscroll-behavior-x: contain; }
  :global(.nu-explorer-invite) { display: grid; width: 4.25rem; flex: none; justify-items: center; gap: 0.2rem; border-radius: 0.8rem; padding: 0.4rem 0.2rem; font-size: 0.75rem;
    text-align: center; color: var(--muted-foreground); }
  :global(.nu-explorer-invite[aria-pressed="true"]) { background: var(--secondary); color: var(--foreground); box-shadow: inset 0 0 0 1.5px var(--primary); }
  :global(.nu-explorer-ligne) { display: flex; width: 100%; min-height: 3.75rem; align-items: center; gap: 0.75rem; padding: 0.6rem 0; text-align: left; }
  :global(.nu-explorer-envie) { display: inline-flex; min-height: 2.75rem; align-items: center; gap: 0.4rem; margin-top: 0.4rem; border-radius: 999px; border: 1px solid var(--border); padding: 0 1rem; font-size: 0.85rem; color: var(--muted-foreground); }
  :global(.nu-explorer-envie[aria-pressed="true"]) { border-color: var(--primary); color: var(--foreground); }
  :global(.nu-explorer-rond) { display: grid; width: 2.75rem; height: 2.75rem; flex: none; place-items: center; border-radius: 999px; border: 1px solid var(--border); }
  :global(.nu-explorer-ligne):focus-visible, :global(.nu-explorer-rond):focus-visible, :global(.nu-explorer-invite):focus-visible { outline: 2px solid var(--primary); outline-offset: 2px; }
</style>
