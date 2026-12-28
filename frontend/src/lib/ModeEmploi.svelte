<script>
  // Le mode d'emploi sur la télé. 1.50 (choix du propriétaire du 25/12/2026) : les deux téléphones animés de la 1.9, de retour
  // (la 1.48 les avait remplacés par trois cœurs), sur la trame de cœurs. À gauche la note qui glisse entre ses
  // voisines, à droite le classement où une chanson monte ; les pays sont ceux de la soirée, les notes suivent son pas.
  import Drapeau from '$lib/Drapeau.svelte'
  import Trame from './Trame.svelte'
  import { onMount, onDestroy } from 'svelte'
  import { prefersReducedMotion } from 'svelte/motion'
  import { note, BAREME } from '$lib/pays.js'
  import { notesExemple } from '$lib/dernier.js'
  import { aVif } from './habillage.js'
  let { chansons, cran = 0.5, presents = 0, attendus = 0, leger = false } = $props()

  // la chanson notée en exemple, et cinq autres déjà notées (notes au pas de la soirée)
  const liste = $derived(chansons.length >= 6 ? chansons : [...chansons, ...REPLI.filter((r) => !chansons.some((c) => c.pays === r.pays))].slice(0, 6))       // 1.58 : jamais deux fois le même pays (l'écran plantait)
  const REPLI = [{ pays: 'France', code_pays: 'fr', titre: 'Chanson' }, { pays: 'Suède', code_pays: 'se', titre: 'Chanson' },
    { pays: 'Italie', code_pays: 'it', titre: 'Chanson' }, { pays: 'Espagne', code_pays: 'es', titre: 'Chanson' },
    { pays: 'Grèce', code_pays: 'gr', titre: 'Chanson' }, { pays: 'Malte', code_pays: 'mt', titre: 'Chanson' }]
  const arrondi = (n) => Math.round(n / cran) * cran
  const COMMENTAIRES = ['Quelle voix !', 'Le refrain reste en tête', 'Tenue incroyable', 'Un peu long…', 'Je danse déjà']
  const notees = $derived(liste.slice(0, 5).map((c, i) => ({ c, note: arrondi([18.5, 17, 15, 13, 12][i]), com: COMMENTAIRES[i] })))
  const comDe = (c) => notees.find((x) => x.c === c)?.com ?? (c === exemple ? 'Mon coup de cœur' : '')
  const exemple = $derived(liste[5])
  const suite = $derived(notesExemple(cran))
  let k = $state(0)
  let minuterie
  onMount(() => { if (!prefersReducedMotion.current) minuterie = setInterval(() => k++, 1600) })
  onDestroy(() => clearInterval(minuterie))
  const v = $derived(suite[k % suite.length])
  const dessus = $derived(notees.filter((x) => x.note > v).sort((a, b) => a.note - b.note)[0] ?? null)
  const dessous = $derived(notees.filter((x) => x.note < v).sort((a, b) => b.note - a.note)[0] ?? null)
  // le classement : la chanson exemple remonte de la 3e à la 1re place, puis redescend
  const classement = $derived.by(() => {
    const base = [...notees.slice(0, 2).map((x) => x.c), exemple, ...notees.slice(2).map((x) => x.c), ...liste.slice(6, 11)]
    const ordre = [...base]
    const place = [2, 1, 0, 0, 1][k % 5]
    ordre.splice(2, 1)
    ordre.splice(place, 0, exemple)
    return base.map((c) => ({ c, i: ordre.indexOf(c), tenue: c === exemple }))
  })
</script>

<div class="mode" class:ton-vif={aVif()} role="region" aria-label="Mode d'emploi">
  <Trame dessin={() => ({ vif: true })} cle="mode-emploi" {leger} nom="mode-emploi" />
  <div class="bloc" data-trou>
  <h1 class="titre-tele">{attendus && presents >= attendus ? 'Comment ça marche' : 'Comment noter'}</h1>
  <div class="milieu">
    <div class="explication droite-texte">
      <p class="titre-tele titre"><span class="rose-tele">1.</span> Note</p>
      <p class="aide">Chaque chanson sur 20.</p>
      <p class="aide">Tu vois autour les chansons que tu as déjà notées.</p>
      <p class="aide">Ajoute un mot si tu veux.</p>
    </div>
    <div class="tel" aria-label="Exemple d'écran de notation">
      <p class="petit">Chanson {exemple.ordre ?? 6} sur {chansons.length || 15}</p>
      <p class="pays"><Drapeau pays={exemple.pays} code={exemple.code_pays} />{exemple.pays}</p>
      <div class="pile">
        <p class="reste">{dessus ? 'Juste au-dessus' : 'Ta meilleure note pour l\'instant'}</p>
        {#if dessus}<div class="voisine"><span><Drapeau pays={dessus.c.pays} code={dessus.c.code_pays} seul /></span><span class="nom">{dessus.c.pays}<small class="com">« {dessus.com} »</small></span><span class="n">{note(dessus.note)}</span></div>{/if}
        <div class="carte"><span><Drapeau pays={exemple.pays} code={exemple.code_pays} seul /></span><span class="nom">{exemple.pays}</span><span class="grand">{note(v)}</span></div>
        {#if dessous}<div class="voisine"><span><Drapeau pays={dessous.c.pays} code={dessous.c.code_pays} seul /></span><span class="nom">{dessous.c.pays}<small class="com">« {dessous.com} »</small></span><span class="n">{note(dessous.note)}</span></div>{/if}
        <p class="reste">{dessous ? 'Juste en dessous' : 'Ta plus petite note pour l\'instant'}</p>
      </div>
      <div class="curseur"><i style="width: {v * 5}%"></i><b style="left: {v * 5}%"></b></div>
      <p class="saisie-com">💬 Mon coup de cœur</p>
    </div>
    <div class="tel" aria-label="Exemple d'écran de classement">
      <p class="petit">Rangé d'après tes notes. Glisse une ligne par sa poignée.</p>
      <ol class="rangs" style="height: {classement.length * 1.9}em">
        {#each classement as l (l.c.pays)}
          <li class:tenue={l.tenue} style="top: {l.i * 1.9}em"><span class="pts">{l.i < 10 ? BAREME[l.i] : '·'}</span><span class="nom"><Drapeau pays={l.c.pays} code={l.c.code_pays} />{l.c.pays}{#if comDe(l.c) && l.i < 6}<small class="com-ligne">« {comDe(l.c)} »</small>{/if}</span></li>
        {/each}
      </ol>
      <span class="bouton">Envoyer mon classement</span>
    </div>
    <div class="explication">
      <p class="titre-tele titre"><span class="rose-tele">2.</span> Range</p>
      <p class="aide">Tes dix premières reçoivent 12, 10, 8, 7… jusqu'à 1 point.</p>
      <p class="titre-tele titre trois"><span class="rose-tele">3.</span> Envoie</p>
      <p class="aide">C'est ce classement qui compte.</p>
    </div>
  </div>
  </div>
</div>

<style>
  .com { display: block; font-size: 0.72em; font-style: italic; opacity: 0.75; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .com-ligne { margin-left: 0.5em; font-size: 0.72em; font-style: italic; opacity: 0.7; white-space: nowrap; }
  .saisie-com { margin-top: 0.6em; border: 1px solid rgb(255 255 255 / 0.18); border-radius: 0.5em; padding: 0.35em 0.6em; font-size: 0.8em; opacity: 0.85; }
  .mode { position: fixed; inset: 0; z-index: 40; display: grid; place-items: center; background: var(--e-nuit,#0b0a09); }
  .bloc { position: relative; display: flex; flex-direction: column; align-items: center; gap: 2vh; width: 82vw; height: 84vh; }
  h1 { font-size: clamp(1.5rem, 8vh, 6rem); }
  .milieu { flex: 1; min-height: 0; width: 100%; display: grid; grid-template-columns: minmax(0, 1fr) auto auto minmax(0, 1fr); gap: 2.4vw; align-items: center; }
  .titre { font-size: calc(clamp(1.1rem, 6.6vh, 4.6rem) * var(--e-serre, 1)); }
  .titre.trois { margin-top: 4vh; }
  .aide { margin-top: 1vh; font-size: clamp(0.85rem, 3.1vh, 2.1rem); line-height: 1.35; color: var(--e-doux,#e4d8d1); }
  .droite-texte { text-align: right; }
  /* 1.10.3 : le téléphone est dessiné à l'échelle. Tout ce qu'il contient est en em, et sa taille de texte suit sa
     largeur (24 em de large) : sur un petit écran en paysage, il rapetisse en entier au lieu de couper les textes. */
  .tel { color: var(--foreground); --l: min(38vh, 21vw); width: var(--l); height: min(69vh, 40vw); background: #14110f; font-size: calc(var(--l) / 19); box-sizing: border-box; border-radius: 2.4em;
    border: 0.38em solid #2f2a26; padding: 1.4em 0.8em 1em; display: flex; flex-direction: column; box-shadow: 0 1.2em 4em rgba(0, 0, 0, 0.55); overflow: hidden; }
  .petit { font-size: 0.7em; color: var(--muted-foreground); }
  .pays { font-size: 1.25em; font-weight: 300; }
  .pile { margin: auto 0; display: grid; gap: 0.35em; }
  .reste { text-align: center; font-size: 0.65em; color: #8b8276; }
  .voisine, .carte { display: flex; align-items: center; gap: 0.45em; border-radius: 0.6em; padding: 0.35em 0.6em; background: var(--card); border: 1px solid var(--border); font-size: 0.8em; }
  .voisine .nom, .carte .nom { flex: 1; min-width: 0; display: flex; flex-direction: column; font-weight: 600; }
  .carte { background: color-mix(in oklab, var(--primary) 22%, var(--background)); border: 2px solid var(--primary); padding: 0.55em 0.7em; }
  .carte .grand { font-size: 2.4em; font-weight: 600; line-height: 1; font-variant-numeric: tabular-nums; transition: opacity 0.2s; }
  .n { font-weight: 600; font-variant-numeric: tabular-nums; }
  .curseur { position: relative; height: 0.38em; border-radius: 0.19em; background: var(--muted); margin: 0.8em 0.4em 0.4em; }
  .curseur i { position: absolute; inset: 0 auto 0 0; border-radius: 0.19em; background: var(--primary); transition: width 0.4s; }
  .curseur b { position: absolute; top: 50%; width: 1em; height: 1em; margin-left: -0.5em; transform: translateY(-50%); border-radius: 999px; background: var(--foreground); border: 2px solid var(--primary); transition: left 0.4s; }
  .rangs { position: relative; margin-top: 0.5em; flex-shrink: 0; }
  .rangs li { position: absolute; left: 0; right: 0; height: 1.7em; display: flex; align-items: center; gap: 0.5em; padding: 0 0.5em; border-radius: 0.45em;
    background: var(--card); font-size: 1em; transition: top 0.6s cubic-bezier(0.3, 0.7, 0.3, 1); }
  .rangs li.tenue { z-index: 1; background: color-mix(in oklab, var(--primary) 22%, var(--background)); box-shadow: 0 0.3em 1em rgba(0, 0, 0, 0.5), inset 0 0 0 2px var(--primary); }
  .rangs .pts { width: 1.4em; text-align: right; font-weight: 600; color: var(--primary); font-variant-numeric: tabular-nums; }
  .rangs .nom { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .bouton { margin-top: auto; flex-shrink: 0; display: grid; min-height: 2.6em; place-items: center; border-radius: 0.6em; background: var(--primary); color: var(--primary-foreground); font-size: 0.85em; font-weight: 600; }
  @media (orientation: portrait) { .milieu { grid-template-columns: 1fr 1fr; } .explication { display: none; } .tel { --l: 39vw; height: 60vh; } }
  @media (prefers-reduced-motion: reduce) { .rangs li, .curseur i, .curseur b { transition: none; } }
</style>
