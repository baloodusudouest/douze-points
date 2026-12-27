<script>
  // La grille papier de secours (1.3) : une page par invité attendu (son prénom en tête) et une page vierge. Si l'appli tombe, la
  // soirée continue sur papier ; sinon, l'hôte recopie une grille remplie avec « Saisir sa grille » (écran Soirée), au nom de l'invité.
  // 1.56 (choix du propriétaire du 27/12/2026, proposition A) : tout sur une page A4, avec la bannière, le logo et le poster ; la note,
  // le rang et un commentaire. Plus de points à écrire : l'appli les calcule quand la grille est recopiée. Les lignes se partagent la
  // hauteur qui reste ; une image absente laisse sa place. L'aperçu est la vraie page, réduite à la largeur de l'écran.
  import { normaliser } from '$lib/pays.js'
  import { tenir } from '$lib/tenir.js'
  import { Button } from '$lib/components/ui/button/index.js'
  import Drapeau from '$lib/Drapeau.svelte'
  let { soiree, onferme } = $props()

  let chansons = $derived(soiree.chansons.map(normaliser))
  let pages = $derived([...soiree.participants.map((p) => p.prenom), ''])
  const image = (sorte) => (soiree.images?.[sorte] ? `/api/soirees/${soiree.id}/image/${sorte}?v=${soiree.images[sorte]}` : null)
  let largeur = $state(0)
  const A4 = 210 * (96 / 25.4)                       // la largeur de la page, en px
  let echelle = $derived(largeur ? Math.min(1, largeur / A4) : 1)

  /** 1.56.1 (capture du propriétaire du 27/12/2026) : un dessin sur fond uni qui va jusqu'au bord du fichier paraît coupé, et les coins
   * arrondis le rognent : la couleur du fond à prolonger autour, ou null. */
  function fondAProlonger(img) {
    const L = 240, H = Math.max(8, Math.round((L * img.naturalHeight) / img.naturalWidth))
    const c = Object.assign(document.createElement('canvas'), { width: L, height: H }), g = c.getContext('2d')
    g.drawImage(img, 0, 0, L, H)
    const q = g.getImageData(0, 0, L, H).data, bord = []
    for (let x = 0; x < L; x++) for (const y of [0, H - 1]) bord.push((y * L + x) * 4)
    for (let y = 1; y < H - 1; y++) for (const x of [0, L - 1]) bord.push((y * L + x) * 4)
    if (bord.some((i) => q[i + 3] < 250)) return null                       // détouré : `lisible` s'en occupe
    const paquets = new Map()
    for (const i of bord) { const k = [q[i] >> 4, q[i + 1] >> 4, q[i + 2] >> 4].join(); paquets.set(k, [...(paquets.get(k) ?? []), i]) }
    const plus = [...paquets.values()].sort((a, b) => b.length - a.length)[0]
    const [r, v, b] = [0, 1, 2].map((k) => Math.round(plus.reduce((s, i) => s + q[i + k], 0) / plus.length))
    const pareils = bord.filter((i) => Math.abs(q[i] - r) + Math.abs(q[i + 1] - v) + Math.abs(q[i + 2] - b) < 60).length / bord.length
    return pareils > 0.6 && pareils < 0.997 ? `rgb(${r} ${v} ${b})` : null    // fond uni, mais le dessin touche le bord
  }
  /** Un logo clair et détouré, fait pour un fond sombre, disparaîtrait sur le papier : il reçoit une plaque sombre. */
  function lisible(img) {
    const voir = () => {
      try {
        const fond = fondAProlonger(img)
        if (fond) { img.style.background = fond; img.dataset.marge = 'oui'; return }
        const c = Object.assign(document.createElement('canvas'), { width: 40, height: 40 }), g = c.getContext('2d')
        g.drawImage(img, 0, 0, 40, 40)
        const q = g.getImageData(0, 0, 40, 40).data
        let clair = 0, vus = 0
        for (let i = 0; i < q.length; i += 4) if (q[i + 3] > 128) { vus++; if (0.3 * q[i] + 0.59 * q[i + 1] + 0.11 * q[i + 2] > 200) clair++ }
        if (vus && vus < 1500 && clair / vus > 0.5) img.dataset.plaque = 'oui'
      } catch { /* image illisible : telle quelle */ }
    }
    if (img.complete && img.naturalWidth) voir(); else img.addEventListener('load', voir, { once: true })
  }
</script>

<div class="grille-papier" bind:clientWidth={largeur}>
  <div class="mb-4 flex flex-wrap items-center gap-2 print:hidden">
    <Button variant="outline" onclick={onferme}>Retour</Button>
    <p class="mr-auto text-secondaire text-muted-foreground">{pages.length - 1} grille{pages.length > 2 ? 's' : ''} au prénom des invités attendus, et une vierge. Une page A4 chacune.</p>
    <Button onclick={() => window.print()}>Imprimer</Button>
  </div>

  {#each pages as prenom}
    <section class="page" class:serree={chansons.length > 28} class:longue={chansons.length > 42} style="--echelle: {echelle}" aria-label={prenom ? `Grille de ${prenom}` : 'Grille vierge'}>
      <header>
        <div class="gauche">
          {#if image('banniere')}<img class="banniere" src={image('banniere')} alt="" use:lisible />{/if}
          <div class="titre">
            {#if image('logo')}<img class="logo" src={image('logo')} alt="" use:lisible />{/if}
            <div class="qui">
              <h1 use:tenir>{soiree.nom}</h1>
              <p class="prenom">Prénom <span class="ecrit" use:tenir>{prenom}</span></p>
            </div>
          </div>
        </div>
        {#if image('poster')}<img class="poster" src={image('poster')} alt="" use:lisible />{/if}
      </header>

      <div class="liste" role="table" aria-label="Chansons">
        <div class="tete" role="row"><span></span><span></span><span></span><b role="columnheader">Note / 20</b><b role="columnheader">Rang</b><b class="g" role="columnheader">Commentaire</b></div>
        {#each chansons as c (c.id)}
          <div class="chanson" role="row">
            <span class="n">{c.ordre}</span>
            <span class="drapeau"><Drapeau pays={c.pays} code={c.code_pays} seul /></span>
            <span class="texte"><strong use:tenir>{c.pays}</strong>{#if c.artiste || c.titre}<span class="sous" use:tenir>{c.artiste}{c.titre ? (c.artiste ? ', ' : '') + c.titre : ''}</span>{/if}</span>
            <span class="case"></span><span class="case"></span><span class="mot"></span>
          </div>
        {/each}
      </div>
      <p class="aide">Note : de 0 à 20. Rang : 1 pour ta préférée, {chansons.length} pour la dernière.</p>
    </section>
  {/each}
</div>

<style>
  .page { display: flex; flex-direction: column; box-sizing: border-box; width: 210mm; height: 296.5mm; margin: 0 auto 8mm; padding: 8mm 10mm 5mm; border-radius: 2mm; background: #fff; color: #111;
    color-scheme: light; zoom: var(--echelle); print-color-adjust: exact; -webkit-print-color-adjust: exact; }
  header { display: flex; flex-shrink: 0; gap: 6mm; align-items: flex-start; justify-content: space-between; margin-bottom: 2mm; }
  .gauche { display: grid; flex: 1; min-width: 0; gap: 3mm; }
  .banniere { display: block; justify-self: start; max-width: 100%; max-height: 24mm; border-radius: 2mm; object-fit: contain; }
  .titre { display: flex; min-width: 0; gap: 4mm; align-items: center; }
  .logo { flex-shrink: 0; max-width: 42mm; max-height: 23mm; border-radius: 1mm; }
  .poster { flex-shrink: 0; max-width: 46mm; max-height: 50mm; border-radius: 2mm; }
  img:global([data-marge]) { padding: 2.2mm; }
  img:global([data-plaque]) { padding: 1.5mm; background: #1b1035; }
  .qui { flex: 1; min-width: 0; }
  h1 { overflow: hidden; font-size: 6mm; font-weight: 400; line-height: 1.3; letter-spacing: -0.01em; white-space: nowrap; }
  .prenom { display: flex; align-items: flex-end; gap: 2mm; margin-top: 3mm; color: #555; font-size: 3.4mm; line-height: 1.6; }
  .ecrit { box-sizing: border-box; flex: 1; max-width: 78mm; min-width: 0; height: 7.5mm; overflow: hidden; border-bottom: 0.35mm solid #111; padding: 0 2mm; color: #111; font-size: 5mm; font-weight: 700; line-height: 7mm; white-space: nowrap; }

  /* les lignes se partagent la hauteur qui reste, jusqu'à 13 mm chacune */
  .liste { display: flex; flex: 1; flex-direction: column; }
  .tete, .chanson { display: grid; grid-template-columns: 5mm 7mm 60mm 15mm 13mm minmax(0, 1fr); column-gap: 2mm; align-items: center; }
  .tete { flex-shrink: 0; height: 6mm; font-size: 3mm; text-align: center; }
  .tete b { font-weight: 600; } .tete .g { text-align: left; }
  .chanson { flex: 1 1 0; min-height: 5.1mm; max-height: 13mm; break-inside: avoid; border-top: 0.2mm solid #c4c4c4; }
  .n { color: #777; font-size: 3.2mm; text-align: right; }
  .drapeau { font-size: 4.9mm; line-height: 1; }
  .texte { display: grid; min-width: 0; line-height: 1.15; }
  .texte strong { overflow: hidden; font-size: 3.9mm; font-weight: 700; white-space: nowrap; }
  .sous { overflow: hidden; color: #555; font-size: 2.6mm; white-space: nowrap; }
  .case { height: calc(100% - 1.4mm); max-height: 9mm; border: 0.35mm solid #444; border-radius: 1.4mm; }
  .mot { height: 100%; border-left: 0.2mm solid #c4c4c4; }
  /* plus de 28 chansons (une demi-finale chargée) : le pays et la chanson sur une seule ligne ; plus de 42 : deux pages */
  .serree .texte { grid-template-columns: auto minmax(0, 1fr); column-gap: 1.5mm; align-items: baseline; }
  .serree .texte strong { max-width: 34mm; font-size: 3.5mm; }
  .serree .drapeau { font-size: 4.2mm; }
  .serree .case { height: calc(100% - 0.9mm); }
  .longue { height: auto; } .longue .chanson { flex: none; height: 6mm; }
  .aide { flex-shrink: 0; margin-top: 1.5mm; color: #444; font-size: 3mm; text-align: center; }

  /* À l'impression : la page entière, sans l'adresse ni la date que le navigateur ajoute dans les marges */
  @page grille { size: A4 portrait; margin: 0; }
  @media print {
    :global(*:has(.grille-papier)) { margin: 0 !important; padding: 0 !important; min-height: 0 !important; max-width: none !important; }
    .page { page: grille; zoom: 1; margin: 0; border-radius: 0; break-after: page; }
    .page:last-child { break-after: auto; }
  }
</style>
