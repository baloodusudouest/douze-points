<script>
  // 1.83 : la note en grand entre − et + (un cran ; garder le doigt répète), et la phrase qui dit sa place parmi les autres.
  import { onDestroy } from 'svelte'
  import BoutonNu from '$lib/components/ui/button/bouton-nu.svelte'
  import { note } from '$lib/pays.js'
  import { direPlace } from '$lib/rang.js'
  let { ici, autres, cran = 0.25, permis = () => true, onregler } = $props()
  let attente
  const arreter = () => clearTimeout(attente)
  onDestroy(arreter)
  function bouger(sens) { if (!permis()) return false; onregler(Math.max(0, Math.min(20, (ici.valeur ?? 10) + sens * cran))); return true }
  function appuyer(ev, sens) {
    if (ev.button) return
    arreter()
    if (!bouger(sens)) return
    const encore = () => { bouger(sens); attente = setTimeout(encore, 110) }
    attente = setTimeout(encore, 450)
  }
  const auClavier = (ev, sens) => { if (ev.detail === 0) bouger(sens) }          // clavier, lecteur d'écran, films : un clic sans doigt
</script>

{#snippet bouton(sens, signe, nom, fini)}
  <BoutonNu class="nu-invite-demi" aria-label={nom} disabled={fini} onpointerdown={(ev) => appuyer(ev, sens)} onpointerup={arreter} onpointerleave={arreter} onpointercancel={arreter}
            oncontextmenu={(ev) => ev.preventDefault()} onclick={(ev) => auClavier(ev, sens)}>{signe}</BoutonNu>
{/snippet}

<div class="reglage">
  {@render bouton(-1, '−', 'Un cran de moins', ici.valeur === 0)}
  <strong class="chiffre" class:notee={ici.valeur !== null} data-note>{ici.valeur === null ? '—' : note(ici.valeur)}</strong>
  {@render bouton(1, '+', 'Un cran de plus', ici.valeur === 20)}
</div>
<p class="place" class:notee={ici.valeur !== null} aria-live="polite" data-place>{ici.valeur === null ? 'Fais glisser la bande : il faut une note pour continuer.' : direPlace(ici, autres)}</p>

<style>
  .reglage { display: flex; height: 62px; flex: none; align-items: center; justify-content: space-between; }
  strong { flex: 1; text-align: center; font-size: 58px; line-height: 56px; font-weight: 750; letter-spacing: -0.04em; color: var(--muted-foreground); } strong.notee { color: var(--foreground); }
  @media (max-width: 350px) { strong { font-size: 48px; } }
  .place { display: flex; height: 36px; flex: none; align-items: center; justify-content: center; overflow: hidden; margin-top: -4px; text-align: center; text-wrap: balance; font-size: 13.5px; line-height: 18px; color: var(--muted-foreground); } .place.notee { color: var(--foreground); }
  :global(.nu-invite-demi) { width: 68px; height: 60px; flex: none; border-radius: 1rem; background: var(--card); font-size: 27px; font-weight: 500; user-select: none; -webkit-user-select: none; -webkit-touch-callout: none; }
  :global(.nu-invite-demi):active { background: #39332d; } :global(.nu-invite-demi):disabled { opacity: 0.4; cursor: default; }
  :global(.nu-invite-demi):focus-visible { outline: 2px solid var(--foreground); outline-offset: 2px; }
</style>
