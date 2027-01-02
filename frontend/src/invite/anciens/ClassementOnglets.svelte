<script>
  // « Mon classement » d'avant la 1.83, avec les écrans de note gardés au choix (NoteOnglets.svelte) : flèches, poignée, et le mot dans une
  // feuille. `historique` : sans les vues par passage et par note (1.72).
  import { flip } from 'svelte/animate'
  import ChevronUp from '@lucide/svelte/icons/chevron-up'
  import ChevronDown from '@lucide/svelte/icons/chevron-down'
  import Grip from '@lucide/svelte/icons/grip-vertical'
  import ThumbsUp from '@lucide/svelte/icons/thumbs-up'
  import Bookmark from '@lucide/svelte/icons/bookmark'
  import Drapeau from '$lib/Drapeau.svelte'
  import BoutonNu from '$lib/components/ui/button/bouton-nu.svelte'
  import { Button } from '$lib/components/ui/button/index.js'
  import { BAREME, note, pointsDuClassement } from '$lib/pays.js'
  import { direPlus } from '$lib/plus.js'
  let { chansons, parId, notes, ordre: recu, hors, envies = [], envoye, main, historique = false, tri = $bindable('classement'), onordre, onauto, onouvrir, onglisse } = $props()
  let vue = $derived(historique ? 'classement' : tri)
  let local = $state.raw(null)          // l'ordre pendant un glisser
  let ordre = $derived(local ?? recu)
  let pointsMiens = $derived(pointsDuClassement(ordre, hors))
  let dixieme = $derived(ordre.filter((id) => pointsMiens[id] === BAREME[BAREME.length - 1])[0])
  let glisse = $state(null)
  let triees = $derived(vue === 'passage' ? chansons : chansons.filter((c) => notes[c.id])
    .sort((a, b) => notes[b.id].valeur - notes[a.id].valeur || !!notes[b.id].plus - !!notes[a.id].plus || a.ordre - b.ordre))
  const place = (id) => { const i = ordre.indexOf(id); return i < 0 ? '' : `${i + 1}${i ? 'e' : 'er'} de ton classement${pointsMiens[id] ? `, ${pointsMiens[id]} point${pointsMiens[id] > 1 ? 's' : ''}` : ''}` }
  const HAUTEUR = 72               // fixe : le glisser compte en lignes
  let feuille = $state(null)       // la chanson dont on lit le mot entier
  function deplacer(id, vers) {
    const de = ordre.indexOf(id)
    vers = Math.max(0, Math.min(ordre.length - 1, vers))
    if (de === vers) return false
    const nouveau = ordre.filter((x) => x !== id)
    nouveau.splice(vers, 0, id)
    local = nouveau
    return true
  }
  async function valider() { const o = local; if (o) await onordre(o); local = null }
  function fleche(id, d) { if (deplacer(id, ordre.indexOf(id) + d)) valider() }
  function saisir(ev, id) {
    try { ev.currentTarget.setPointerCapture(ev.pointerId) } catch { /* le doigt d'un film (lib/filmInvite.js) */ }
    glisse = { id, depart: ordre.indexOf(id), y: ev.clientY, bouge: false }
    onglisse(true)
  }
  function tirer(ev) {
    if (!glisse) return
    if (deplacer(glisse.id, glisse.depart + Math.round((ev.clientY - glisse.y) / HAUTEUR))) glisse.bouge = true
  }
  function lacher() {
    if (!glisse) return
    const bouge = glisse.bouge
    glisse = null
    onglisse(false)
    if (bouge) valider()
  }
</script>

<svelte:window onkeydown={(ev) => { if (ev.key === 'Escape') feuille = null }} />

{#snippet marques(id)}
  {#if notes[id]?.plus}<ThumbsUp class="size-4 shrink-0 text-primary" aria-label="Petit plus" />{/if}
  {#if envies.includes(id)}<Bookmark class="size-4 shrink-0 text-muted-foreground" aria-label="À télécharger" />{/if}
{/snippet}

          {#if !historique}<div class="mb-3 grid grid-cols-3 gap-1 rounded-xl border p-1" role="group" aria-label="Afficher par">
            {#each [['passage', 'Passage'], ['note', 'Note'], ['classement', 'Classement']] as [cle, nom] (cle)}
              <BoutonNu class="nu-invite-onglet" aria-pressed={vue === cle} onclick={() => (tri = cle)} data-tri={cle}>{nom}</BoutonNu>
            {/each}
          </div>{/if}
          {#if vue !== 'classement'}
          <ol class="grid grid-cols-[minmax(0,1fr)] gap-1.5" data-liste-triee={vue}>
            {#each triees as c (c.id)}
              <li><BoutonNu class="nu-invite-chanson" onclick={() => onouvrir(c)}>
                <span class="w-6 shrink-0 text-right text-secondaire text-muted-foreground">{c.ordre}</span>
                <span class="shrink-0 text-grand"><Drapeau pays={c.pays} code={c.code_pays} seul /></span>
                <span class="min-w-0 flex-1 text-left"><span class="block truncate font-medium">{c.pays}</span>
                  <span class="block truncate text-secondaire text-muted-foreground">{c.artiste}{c.titre ? ', ' + c.titre : ''}</span>
                  <span class="block truncate text-petit text-muted-foreground">{notes[c.id] ? [place(c.id), direPlus(notes[c.id].plus)].filter(Boolean).join(' · ') : 'Pas encore notée'}</span></span>
                {@render marques(c.id)}
                {#if notes[c.id]}<span class="chiffre text-grand">{note(notes[c.id].valeur)}</span>{:else}<span class="text-secondaire text-primary">Noter</span>{/if}
              </BoutonNu></li>
            {/each}
          </ol>
          <p class="mt-3 text-secondaire text-muted-foreground">Pour déplacer une chanson, reviens à « Classement ».</p>
          {:else}
          <p class="text-justify hyphens-auto mb-3 text-secondaire text-muted-foreground">Rangé d'après tes notes{historique ? '' : ' ; à égalité, le petit plus passe devant'}. Glisse une ligne par sa poignée, ou utilise les flèches : tes notes ne changent pas.</p>
          <ol class="grid" style="touch-action: pan-y; grid-template-columns: minmax(0, 1fr)">
            {#each ordre as id, i (id)}
              {@const c = parId[id]}
              <li animate:flip={{ duration: 180 }} class="rang" class:tenu={glisse?.id === id} class:dixieme={id === dixieme && i < ordre.length - 1} class:notre={hors.has(id)} style="height: {HAUTEUR}px">
                <span class="chiffre w-8 shrink-0 text-right text-intertitre {pointsMiens[id] ? 'text-primary' : 'text-muted-foreground'}" title={hors.has(id) ? 'notre pays : aucun point' : pointsMiens[id] ? `${pointsMiens[id]} points` : 'aucun point'}>{hors.has(id) ? '0' : pointsMiens[id] || '·'}</span>
                {#if notes[id]?.commentaire || notes[id]?.plus}
                  <!-- 1.11 : le début de son commentaire ; un toucher montre tout -->
                  <BoutonNu class="nu-invite-ligne-avis min-w-0 flex-1 text-left" aria-label="Voir {notes[id].commentaire ? 'le commentaire' : 'le petit plus'} sur {c.pays}" aria-haspopup="dialog" onclick={() => (feuille = id)}>
                    <span class="flex min-w-0 items-center gap-1.5"><span class="truncate"><Drapeau pays={c.pays} code={c.code_pays} />{c.pays}</span>{#if notes[id].plus}<ThumbsUp class="size-4 shrink-0 text-primary" aria-label="Petit plus" />{/if}</span>
                    <span class="block truncate text-petit text-muted-foreground">{i + 1}{i ? 'e' : 'er'} · noté {note(notes[id]?.valeur)}{#if hors.has(id)} · <span class="notre-marque">Notre pays · 0 pt</span>{/if}</span>
                    <span class="avis block truncate text-petit">{notes[id].commentaire ? `« ${notes[id].commentaire} »` : direPlus(notes[id].plus)}</span>
                  </BoutonNu>
                {:else}
                  <span class="min-w-0 flex-1"><span class="block truncate"><Drapeau pays={c.pays} code={c.code_pays} />{c.pays}</span>
                    <span class="block truncate text-petit text-muted-foreground">{i + 1}{i ? 'e' : 'er'} · noté {note(notes[id]?.valeur)}{#if hors.has(id)} · <span class="notre-marque">Notre pays · 0 pt</span>{/if}</span></span>
                {/if}
                {#if !envoye}
                  <BoutonNu class="nu-ancienne-fleche" aria-label="Monter {c.pays}" disabled={i === 0} onclick={() => fleche(id, -1)}><ChevronUp class="size-5" /></BoutonNu>
                  <BoutonNu class="nu-ancienne-fleche" aria-label="Descendre {c.pays}" disabled={i === ordre.length - 1} onclick={() => fleche(id, 1)}><ChevronDown class="size-5" /></BoutonNu>
                  <BoutonNu class="nu-ancienne-fleche nu-ancienne-poignee" aria-label="Glisser {c.pays}" data-poignee={id} onpointerdown={(ev) => saisir(ev, id)} onpointermove={tirer} onpointerup={lacher} onpointercancel={lacher}><Grip class="size-5" /></BoutonNu>
                {/if}
              </li>
            {/each}
          </ol>
          {#if main}<BoutonNu class="mt-3 text-secondaire text-muted-foreground underline" onclick={onauto}>Reclasser d'après mes notes</BoutonNu>{/if}
          {/if}

{#if feuille !== null && parId[feuille]}
  {@const c = parId[feuille]}
  {@const r = ordre.indexOf(feuille)}
  <!-- 1.11 : la feuille du commentaire entier ; un toucher à côté, « Fermer » ou Échap la referment -->
  <BoutonNu class="fixed inset-0 z-20 cursor-default bg-black/50" aria-label="Fermer le commentaire" onclick={() => (feuille = null)}></BoutonNu>
  <div class="feuille fixed inset-x-0 bottom-0 z-30 mx-auto max-w-lg rounded-t-2xl border bg-card px-5 pt-4 pb-[calc(1rem+env(safe-area-inset-bottom))]"
       role="dialog" aria-modal="true" aria-label="Commentaire sur {c.pays}">
    <div class="flex items-start gap-3">
      <span class="text-titre leading-none"><Drapeau pays={c.pays} code={c.code_pays} seul /></span>
      <div class="min-w-0 flex-1">
        <p class="truncate text-intertitre font-medium">{c.pays}</p>
        <p class="truncate text-secondaire text-muted-foreground">{c.artiste}{c.titre ? ', ' + c.titre : ''}</p>
      </div>
      <span class="chiffre text-titre">{note(notes[feuille]?.valeur)}</span>
    </div>
    <p class="mt-1 text-petit text-muted-foreground">{r + 1}{r ? 'e' : 'er'} de ton classement · noté {note(notes[feuille]?.valeur)} sur 20</p>
    {#if notes[feuille]?.plus}<p class="mt-3 flex items-center gap-2 text-secondaire"><ThumbsUp class="size-4 shrink-0 text-primary" aria-hidden="true" />{direPlus(notes[feuille].plus)}</p>{/if}
    {#if notes[feuille]?.commentaire}<p class="mt-3 max-h-[40dvh] overflow-y-auto text-courant break-words whitespace-pre-line">« {notes[feuille].commentaire} »</p>{/if}
    <Button class="mt-4 w-full" variant="outline" size="lg" onclick={() => (feuille = null)}>Fermer</Button>
  </div>
{/if}

<style>
  .rang { display: flex; align-items: center; gap: 0.6rem; border-bottom: 1px solid var(--border); background: var(--background); }
  .rang.dixieme { border-bottom: 2px solid var(--primary); }
  /* 1.12 : notre pays, classé sans points */
  .notre-marque { color: var(--foreground); }
  .rang.tenu { position: relative; z-index: 1; background: var(--card); box-shadow: 0 6px 18px rgb(0 0 0 / 0.45); }
  :global(.nu-ancienne-fleche) { display: grid; width: 2.75rem; height: 2.75rem; place-items: center; border-radius: 0.6rem; color: var(--muted-foreground); }
  :global(.nu-ancienne-fleche):disabled { opacity: 0.25; cursor: default; }
  :global(.nu-ancienne-poignee) { touch-action: none; cursor: grab; }
  :global(.nu-invite-ligne-avis) { display: block; align-self: stretch; padding: 0.35rem 0; border-radius: 0.5rem; }
  :global(.nu-invite-ligne-avis):focus-visible { outline: 2px solid var(--primary); outline-offset: 2px; }
  :global(.nu-invite-ligne-avis) .avis { color: color-mix(in oklab, var(--foreground) 72%, var(--muted-foreground)); font-style: italic; }
  .feuille { animation: monter-feuille 0.22s cubic-bezier(0.2, 0.8, 0.2, 1) both; }
  @keyframes monter-feuille { from { transform: translateY(100%); } to { transform: none; } }
  @media (prefers-reduced-motion: reduce) { .feuille { animation: none; } }
</style>
