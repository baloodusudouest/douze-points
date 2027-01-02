<script>
  // 1.83 (maquette validée le 02/01/2027) : « Mon classement ». Deux ordres : celui des notes (ou le sien, rangé par la poignée) et celui du
  // passage, qui ne se range pas. Toucher une ligne montre le mot entier. Une chanson sans note est à la fin : « À noter », puis « Non notée »
  // une fois le vote envoyé. Le glisser ne déplace aucune ligne dans la page avant d'avoir lâché : Safari perdrait le doigt.
  import { onDestroy, tick } from 'svelte'
  import Grip from '@lucide/svelte/icons/grip-vertical'
  import ThumbsUp from '@lucide/svelte/icons/thumbs-up'
  import Drapeau from '$lib/Drapeau.svelte'
  import BoutonNu from '$lib/components/ui/button/bouton-nu.svelte'
  import { note } from '$lib/pays.js'
  import { direPlus } from '$lib/plus.js'
  import Revoir from './Revoir.svelte'
  let { chansons, parId, notes, ordre, points, hors, cran, envoye, main, tri = $bindable('classement'), permis, onordre, onauto, onouvrir, onecrire, onglisse } = $props()

  let passage = $derived(tri === 'passage')
  let manquantes = $derived(chansons.filter((c) => !notes[c.id]))
  let lignes = $derived(passage ? chansons : [...ordre.map((id) => parId[id]).filter(Boolean), ...manquantes])
  let sous = $derived(envoye ? 'Envoyé' : manquantes.length ? 'Provisoire, il te reste des chansons' : main ? 'Ordre changé à la main' : 'Toutes tes chansons sont notées')
  let ouverte = $state(null), revoir = $state(null)
  let liste = $state(), pris = $state(null)          // pris : { id, de, vers, haut, dy }
  let y0 = 0, y = 0, image = 0
  onDestroy(() => cancelAnimationFrame(image))

  const deplace = (de, vers) => { const o = [...ordre]; o.splice(vers, 0, o.splice(de, 1)[0]); onordre(o) }
  async function auClavier(ev, id) {
    const d = { ArrowUp: -1, ArrowDown: 1 }[ev.key]
    if (!d) return
    ev.preventDefault()
    const i = ordre.indexOf(id), j = i + d
    if (j < 0 || j >= ordre.length) return
    deplace(i, j); await tick(); liste.querySelector(`[data-poignee="${id}"]`)?.focus()
  }
  async function saisir(ev, id) {
    if (ev.button || !ev.isPrimary) return
    const p = ev.currentTarget
    ev.preventDefault()
    try { p.setPointerCapture(ev.pointerId) } catch { /* le doigt d'un film (lib/filmInvite.js) */ }
    y = ev.clientY
    if (ouverte !== null) { ouverte = null; await tick() }
    y0 = y + scrollY
    const de = ordre.indexOf(id)
    pris = { id, de, vers: de, haut: p.closest('li').offsetHeight, dy: 0 }
    onglisse(true)
    const defiler = () => { if (!pris) return; const v = y < 90 ? -7 : y > innerHeight - 190 ? 7 : 0; if (v) { scrollBy(0, v); suivre() } image = requestAnimationFrame(defiler) }
    image = requestAnimationFrame(defiler)
  }
  function suivre() {
    const { de, haut } = pris
    pris.dy = Math.max(-de * haut, Math.min((ordre.length - 1 - de) * haut, y + scrollY - y0))
    pris.vers = de + Math.round(pris.dy / haut)
  }
  function tirer(ev) { if (!pris) return; y = ev.clientY; suivre() }
  function lacher(garder = true) {
    if (!pris) return
    const { de, vers } = pris
    cancelAnimationFrame(image); pris = null; onglisse(false)
    if (garder && de !== vers) deplace(de, vers)
  }
  const decale = (i, id) => (!pris ? null : id === pris.id ? pris.dy : i > pris.de && i <= pris.vers ? -pris.haut : i < pris.de && i >= pris.vers ? pris.haut : 0)
</script>

<div class="mb-2 flex min-h-11 items-center gap-3">
  <div class="min-w-0 flex-1"><h2 class="text-grand leading-tight font-bold tracking-tight">Mon classement</h2><p class="text-secondaire text-muted-foreground">{sous}</p></div>
  {#if main && !envoye && !passage}<BoutonNu class="nu-rang-auto" onclick={onauto}>Suivre mes notes</BoutonNu>{/if}
</div>
<div class="tri" role="group" aria-label="Ordre d'affichage">
  {#each [['classement', main ? 'Mon ordre' : 'Ordre de tes notes'], ['passage', 'Ordre de passage']] as [cle, nom] (cle)}
    <BoutonNu class="nu-rang-tri" aria-pressed={tri === cle} onclick={() => { tri = cle; ouverte = null }} data-tri={cle}>{nom}</BoutonNu>
  {/each}
</div>
<ol bind:this={liste} data-liste-triee={tri}>
  {#each lignes as c, i (c.id)}
    {@const n = notes[c.id]}{@const p = points[c.id] ?? 0}{@const d = decale(i, c.id)}
    {#if !n}
      <li class="manque" data-sans-note={c.id}><BoutonNu class="nu-rang-ligne" disabled={envoye} onclick={() => onouvrir(c)}>
        <span class="points passage">{passage ? c.ordre : ''}</span><Drapeau pays={c.pays} code={c.code_pays} seul /><span class="nom min-w-0 flex-1 truncate">{c.pays}</span>
        <span class="text-secondaire text-muted-foreground">{envoye ? 'Non notée' : 'À noter'}</span></BoutonNu></li>
    {:else}
      <li class="rang" class:premier={p === 12 && !passage} class:pris={pris?.id === c.id} class:glisse={pris && pris.id !== c.id} style:transform={d === null ? null : `translateY(${d}px)`}>
        <div class="flex items-center">
          <BoutonNu class="nu-rang-ligne" aria-expanded={ouverte === c.id} onclick={() => (ouverte = ouverte === c.id ? null : c.id)}>
            {#if passage}<span class="points passage">{c.ordre}</span>{:else}<span class="points" class:zero={!p} title={hors.has(c.id) ? 'notre pays : aucun point' : `${p} point${p > 1 ? 's' : ''}`}>{p}</span>{/if}
            <!-- le drapeau à la taille du nom ; le mot prend toute la largeur en dessous (demande du propriétaire, 02/01/2027) -->
            <span class="min-w-0 flex-1">
              <span class="flex items-center gap-2"><Drapeau pays={c.pays} code={c.code_pays} seul /><span class="nom min-w-0 flex-1 truncate">{c.pays}</span>
                {#if n.plus}<ThumbsUp class="size-3.5 shrink-0 text-[var(--ambre)]" aria-label="Petit plus" />{/if}
                <span class="valeur chiffre">{ordre.some((x) => x !== c.id && notes[x]?.valeur === n.valeur) ? '= ' : ''}{note(n.valeur)}</span></span>
              <span class="mt-0.5 block truncate text-petit text-muted-foreground">{hors.has(c.id) ? 'Notre pays, 0 point' : n.commentaire || 'Sans mot'}</span></span>
          </BoutonNu>
          {#if passage}<span class="donnes" class:douze={p === 12} class:zero={!p}><b class="chiffre">{p}</b>{p > 1 ? 'points' : 'point'}</span>
          {:else if !envoye}<BoutonNu class="nu-rang-poignee" aria-label="Glisser {c.pays}, ou flèches haut et bas" onpointerdown={(ev) => saisir(ev, c.id)} onpointermove={tirer} onpointerup={() => lacher()} onpointercancel={() => lacher(false)} onkeydown={(ev) => auClavier(ev, c.id)} data-poignee={c.id}><Grip class="size-5" /></BoutonNu>{/if}
        </div>
        {#if ouverte === c.id}
          <div class="suite" data-deplie>
            <p class="break-words whitespace-pre-line" class:text-muted-foreground={!n.commentaire}>{n.commentaire || "Tu n'as pas écrit de mot."}</p>
            {#if n.plus}<p style="color: var(--ambre)">Petit plus{n.plus.length ? ` : ${direPlus(n.plus).toLowerCase()}` : ''}</p>{/if}
            <BoutonNu class="nu-rang-lien" onclick={() => onouvrir(c)}>Revoir la note</BoutonNu><BoutonNu class="nu-rang-lien" onclick={() => { if (permis()) revoir = c.id }}>{n.commentaire ? 'Modifier le mot' : 'Écrire un mot'}</BoutonNu>
          </div>
        {/if}
      </li>
    {/if}
  {/each}
</ol>
{#if revoir}<Revoir ids={[revoir]} {chansons} {notes} {cran} corriger {permis} onenregistrer={onecrire} onfermer={() => (revoir = null)} />{/if}

<style>
  .tri { display: grid; grid-template-columns: 1fr 1fr; margin-bottom: 0.5rem; border-radius: 12px; background: var(--card); }
  :global(.nu-rang-tri) { height: 44px; border-radius: 12px; font-size: 14px; font-weight: 600; color: var(--muted-foreground); } :global(.nu-rang-tri[aria-pressed="true"]) { box-shadow: inset 0 0 0 1.5px var(--primary); color: var(--foreground); }
  :global(.nu-rang-auto) { height: 44px; flex: none; border-radius: 12px; background: var(--card); padding: 0 13px; font-size: 14px; font-weight: 600; }
  li { position: relative; border-bottom: 1px solid #37312b; background: var(--background); }
  :global(.nu-rang-ligne) { display: flex; width: 100%; min-width: 0; height: 56px; flex: 1; align-items: center; gap: 10px; text-align: left; }
  .points { width: 40px; flex: none; font-size: 23px; font-weight: 750; letter-spacing: -0.03em; } .premier .points { font-size: 30px; color: var(--primary); } .points.zero, .points.passage { font-size: 16px; font-weight: 600; color: var(--muted-foreground); }
  li :global(img) { flex: none; } .nom { font-weight: 650; line-height: 1.25; }
  .valeur { flex: none; font-weight: 700; color: var(--ambre); }
  .donnes { width: 50px; flex: none; text-align: center; font-size: 12px; line-height: 14px; color: var(--muted-foreground); } .donnes b { display: block; font-size: 18px; font-weight: 700; line-height: 20px; color: var(--foreground); } .donnes.douze b { color: var(--primary); } .donnes.zero b { color: var(--muted-foreground); }
  :global(.nu-rang-poignee) { display: grid; width: 44px; height: 56px; flex: none; place-items: center; margin-right: -10px; color: var(--muted-foreground); cursor: grab; touch-action: none; -webkit-touch-callout: none; }
  .suite { padding: 0 0 8px 50px; line-height: 1.45; }
  :global(.nu-rang-lien) { min-height: 44px; margin-right: 18px; font-weight: 600; text-decoration: underline; text-underline-offset: 4px; }
  .pris { z-index: 3; border-radius: 5px; background: var(--card); box-shadow: 0 0 0 6px var(--card), 0 0 0 7.5px var(--primary), 0 12px 30px 8px #000; } .glisse { transition: transform 0.16s; }
  :global([class*="nu-rang-"]):focus-visible { outline: 2px solid var(--primary); outline-offset: 2px; }
  @media (prefers-reduced-motion: reduce) { .glisse { transition: none; } }
</style>
