<script>
  // 1.61 (demande du propriétaire du 29/12/2026) : l'arrivée d'un invité en grand spectacle, à la place du sachet : « Le Coffre » ou « La
  // Coulée » (lib/arrivees). Mêmes appels que lib/Sachet.svelte (`onpose`, `onfini`, `cibles`) : la soirée ne voit pas la différence.
  // `onpanne` : pas de carte graphique, décor illisible ou trop long à charger : le sachet prend la suite, rien n'a encore été montré.
  import { onDestroy, onMount } from 'svelte'
  import { prefersReducedMotion } from 'svelte/motion'
  import '@fontsource/barlow-condensed/700.css'
  import '@fontsource/barlow-condensed/600.css'
  import { chargerPortraits } from './dessinPhotos.js'
  import { creer, SCENES } from './arrivees/moteur.js'
  import { doux, dureeDe, finDe, quiEst, SORTIE } from './arrivees/temps.js'
  import { jouer } from './arrivees/son.js'
  let { genre = 'coffre', cartes = [], qr = null, cibles = {}, onpose = () => {}, onfini = () => {}, onpanne = () => {}, ondebut = () => {}, forcerSon = false } = $props()
  const ATTENTE = 4000                     // au-delà, la soirée n'attend plus les images
  const n = cartes.length, duree = dureeDe(genre, n), depart = finDe(genre, n), disque = SCENES[genre].DISQUE
  let boite = $state(null), pret = $state(false), qui = $state(0), ecrit = $state(0), sortie = $state(0), medailles = $state([]), qrCasse = $state(false), taille = $state(18)
  let moteur = null, boucle = 0, fini = false, debut = 0, taire = () => {}, minuterie
  const bienvenue = n <= 1 ? `Bienvenue ${cartes[0]?.prenom ?? ''} !` : `Bienvenue ${cartes.slice(0, -1).map((c) => c.prenom).join(', ')} et ${cartes.at(-1).prenom} !`

  // le prénom aussi grand que possible dans sa place (44 % de la largeur), en parts de la hauteur
  function mesurer(prenom) {
    const g = document.createElement('canvas').getContext('2d'); g.font = '700 100px "Barlow Condensed", Inter, sans-serif'
    return Math.min(25, (43 * 16 / 9) / (g.measureText(prenom || ' ').width / 100))
  }
  // l'envol : le visage quitte le décor et rejoint sa place à l'accueil
  function vol(c, j) {
    const k = doux(0.1 + j * 0.06, 1.05 + j * 0.06, sortie), H = innerHeight, x0 = innerWidth / 2 + (disque.x - 8 / 9) * H, y0 = disque.y * H, d0 = disque.r * 2 * H, z = cibles[c.id]
    const x1 = z ? innerWidth / 2 + z.x : innerWidth / 2, y1 = z ? H / 2 + z.y : H / 2, d1 = z ? z.l : H * 0.2
    const d = d0 + (d1 - d0) * k, x = x0 + (x1 - x0) * k, y = y0 + (y1 - y0) * k - Math.sin(Math.PI * k) * H * 0.07
    return `width:${d}px;height:${d}px;transform:translate(${x - d / 2}px,${y - d / 2}px);opacity:${doux(0, 0.12, sortie) * (1 - doux(1.2, 1.45, sortie))}`
  }
  onMount(async () => {
    const abandon = (e) => { if (fini || pret) return; fini = true; clearTimeout(minuterie); moteur?.detruire(); onpanne(e?.message ?? '') }
    minuterie = setTimeout(() => abandon(new Error('images trop longues à charger')), ATTENTE)
    try {
      const essai = globalThis.__DOUZE_POINTS_ARRIVEE ?? {}
      const [photos] = await Promise.all([chargerPortraits(cartes, 2500), document.fonts.load('700 40px "Barlow Condensed"', 'Aéł').catch(() => {})])
      const m = await creer(genre, cartes.map((c) => ({ ...c, photo: photos.get(c.id) })), { largeur: essai.largeur ?? 1920 })
      if (fini) { m.detruire(); return }
      moteur = m; medailles = m.carres.map((x) => x.toDataURL('image/jpeg', 0.85)); m.peindre(0); boite.append(m.toile); m.toile.style.cssText = 'position:absolute;inset:0;width:100%;height:100%'
      clearTimeout(minuterie); pret = true
      const calme = prefersReducedMotion.current; let vu = 0, avant = 0, mesures = [], poses = 0
      debut = performance.now(); ondebut(duree * 1000); taire = jouer(genre, n, { force: forcerSon })
      const tour = (ms) => {
        if (fini) return
        boucle = requestAnimationFrame(tour)
        const t = Math.max(0, (performance.now() - debut) / 1000) * (essai.vitesse ?? 1)
        if (calme && ms - vu < 400 && t < depart) return
        vu = ms
        const q = quiEst(genre, t, n)
        qui = q.m < 0.5 ? q.k : q.suivant; ecrit = q.nom; sortie = Math.max(0, t - depart)
        if (sortie < 0.7) { try { if (!m.perdu) m.peindre(calme ? Math.max(t, depart - 0.5) : t) } catch { /* la dernière image reste */ } }
        while (poses < n && sortie > 1.05 + poses * 0.06) onpose([cartes[poses++].id])
        if (t >= duree) { fini = true; cancelAnimationFrame(boucle); onfini(); return }
        // trop lent : une image plus petite, sans rien arrêter
        if (!essai.largeur && avant && !document.hidden) { mesures.push(ms - avant); if (mesures.length >= 24) { const tri = mesures.sort((a, b) => a - b); if (tri[12] > 27 && m.largeur > 960) m.taille(m.largeur > 1280 ? 1280 : 960); mesures = [] } }
        avant = ms
      }
      boucle = requestAnimationFrame(tour)
    } catch (e) { abandon(e) }
  })
  $effect(() => { if (pret) taille = mesurer(cartes[qui]?.prenom) })
  onDestroy(() => { fini = true; clearTimeout(minuterie); cancelAnimationFrame(boucle); taire(); moteur?.detruire() })
</script>

<div class="arrivee" class:pret role="status" aria-label={bienvenue} data-arrivee-spectacle={genre} data-qui={cartes[qui]?.prenom ?? ''}>
  <div class="scene" bind:this={boite} style:opacity={1 - doux(0.05, 0.7, sortie)} aria-hidden="true"></div>
  <div class="nom" class:jury={cartes[qui]?.jury} aria-hidden="true" style="opacity: {ecrit * (1 - doux(0, 0.35, sortie))}; transform: translateX({(1 - ecrit) * 3}vh); --t: {taille}vh">
    <small>Bienvenue</small><b data-nom-arrivee>{cartes[qui]?.prenom ?? ''}</b><i>{cartes[qui]?.jury ? 'Au jury' : 'Dans le public'}</i>
  </div>
  {#if sortie > 0}
    {#each cartes as c, j (c.id)}<img class="medaille" class:jury={c.jury} src={medailles[j]} alt="" style={vol(c, j)} />{/each}
  {/if}
</div>
{#if qr && !qrCasse}
  <!-- le même que sur le sachet : hors de l'animation, net et immobile pour être scanné -->
  <div class="qr" class:pret style:opacity={1 - doux(0.05, 0.6, sortie)} data-qr-arrivee><img src={qr} alt="QR code des invités, pendant l'arrivée" onerror={() => (qrCasse = true)} /><span>Scanne pour noter</span></div>
{/if}

<style>
  .arrivee { position: fixed; inset: 0; z-index: 45; overflow: hidden; visibility: hidden; pointer-events: none; }
  .arrivee.pret { visibility: visible; }
  .scene { position: absolute; inset: 0; background: #030305; }
  .nom { position: absolute; left: 53.5%; top: 14%; width: 44%; height: 50%; display: flex; flex-direction: column; justify-content: center; font-family: 'Barlow Condensed', Inter, sans-serif; line-height: 1; --a: #ffffff; --b: #b7c6dd; --c: #f4f8ff; --d: #7f90ab; }
  .nom.jury { --a: #fff3cf; --b: #e3ac49; --c: #ffe9b0; --d: #a8701f; }
  .nom::before { content: ''; position: absolute; inset: -8% -12% -8% -14%; z-index: -1; background: radial-gradient(closest-side, rgb(3 3 6 / 0.78), rgb(3 3 6 / 0.55) 55%, transparent); }
  small, i { font-style: normal; font-weight: 600; font-size: 5.2vh; color: var(--b); }
  b { display: block; margin: 0.6vh 0 -1.4vh; padding: 0.04em 0 0.2em; font-weight: 700; font-size: var(--t); line-height: 0.98; white-space: nowrap; color: transparent; background: linear-gradient(180deg, var(--a) 12%, var(--b) 48%, var(--c) 54%, var(--d) 92%); background-clip: text; -webkit-background-clip: text; }
  .medaille { position: absolute; left: 0; top: 0; border-radius: 50%; object-fit: cover; box-shadow: 0 0 0 0.5vh #c6d2e6, 0 1.5vh 5vh rgb(0 0 0 / 0.6); }
  .medaille.jury { box-shadow: 0 0 0 0.5vh #e3ac49, 0 1.5vh 5vh rgb(0 0 0 / 0.6); }
  .qr { position: fixed; right: 3vmin; bottom: 3vmin; z-index: 46; width: min(26vh, 20vw); visibility: hidden; padding: calc(min(26vh, 20vw) * 0.07); border-radius: 1.4vmin; background: #fff;
    display: flex; flex-direction: column; align-items: center; gap: 0.6vh; box-shadow: 0 1vh 3vh rgb(0 0 0 / 0.45); }
  .qr.pret { visibility: visible; }
  .qr img { display: block; width: 100%; height: auto; image-rendering: pixelated; }
  .qr span { font-size: clamp(0.7rem, 2vh, 1.1rem); font-weight: 700; color: #120f22; }
</style>
