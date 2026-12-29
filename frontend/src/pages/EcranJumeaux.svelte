<script>
  import { Button } from '$lib/components/ui/button/index.js'
  // 1.6 : le dernier écran de la télé, après le podium : tous les duos de jumeaux de vote d'un coup (choix du propriétaire).
  // Relu toutes les 3 s : un duo s'allume dès qu'une photo de lui est arrivée. Les invités sans jumeau
  // n'apparaissent pas (personne n'est montré seul). Jamais de note ni de pourcentage : la tranche seule.
  // 1.8 (choix du propriétaire du 20/11/2026) : le selfie d'un duo s'affiche. Arrivé pendant que cet écran est ouvert, il
  // passe d'abord en grand 6 s (polaroïd), puis se range dans la carte du duo ; un à la fois, les suivants attendent
  // leur tour. Ceux déjà là à l'ouverture vont directement dans leur carte. Image illisible : « 📸 immortalisés ».
  // La télé montre la vignette d'écran (JPEG réduit fait à la réception), jamais l'original.
  import { onMount, onDestroy } from 'svelte'
  import { prefersReducedMotion } from 'svelte/motion'
  import Camera from '@lucide/svelte/icons/camera'
  import { api, image } from '$lib/api.js'
  import Trame from '$lib/Trame.svelte'
  import { aVif, E, ID } from '$lib/habillage.js'
  import { etat as volume } from '$lib/spectacles/direct.svelte.js'
  import EcranDessin from '$lib/EcranDessin.svelte'
  import { estPlat, M } from '$lib/spectacles/index.js'
  import { deEcran } from '$lib/spectacles/donnees.js'
  import PhotoCoeur from '$lib/PhotoCoeur.svelte'
  // 1.9 : le temps du selfie en grand se règle (Réglages › Dévoilement, « Selfie d'un duo en grand »)
  let { soiree, onferme = () => {}, dureeSelfie = 5, tele = '', debout = 0, essai = false } = $props()      // 1.20 : écran télé, sans bouton

  const EN_GRAND = $derived(dureeSelfie * 1000)
  let j = $state(null)
  let erreur = $state('')
  let vues = null                  // photos déjà connues (null : pas encore lu)
  let file = $state([])            // duos dont le selfie attend son passage en grand
  let enGrand = $state(null)       // le duo montré en grand
  let rangees = $state(new Set())  // duos dont la photo est dans la carte
  let illisibles = $state(new Set())
  let minuteGrand

  // 1.50 (demande du propriétaire du 25/12/2026) : « Tout le monde debout ! » dix secondes avant les duos, quand cet écran suit le
  // podium (`debout`, en secondes) ; jamais quand on y revient.
  let reste = $state(0)
  let minuteDebout
  onMount(() => {
    if (!debout) return
    reste = debout
    minuteDebout = setInterval(() => { if (--reste <= 0) clearInterval(minuteDebout) }, 1000)
  })
  onDestroy(() => clearInterval(minuteDebout))

  const portrait = (i) => image(`/api/soirees/${soiree}/invites/${i.id}/portrait`)
  const adresse = (d) => image(`/api/soirees/${soiree}/photos/${d.photo}`)

  async function lire() {
    try {
      j = await api.get(`/api/soirees/${soiree}/jumeaux`)
      const avec = j.duos.filter((d) => d.photo)
      if (vues === null) {                                   // à l'ouverture : tout va dans les cartes
        vues = new Map(avec.map((d) => [d.cle, d.photo]))
        rangees = new Set(avec.map((d) => d.cle))
        return
      }
      for (const d of avec) {
        if (vues.get(d.cle) === d.photo) continue
        vues.set(d.cle, d.photo)
        if (prefersReducedMotion.current) rangees = new Set([...rangees, d.cle])
        else if (!file.some((x) => x.cle === d.cle) && enGrand?.cle !== d.cle) file = [...file, d]
      }
      suivant()
    } catch (e) { erreur = e.message }
  }
  function suivant() {
    if (enGrand || !file.length) return
    enGrand = file[0]
    file = file.slice(1)
    minuteGrand = setTimeout(() => {
      rangees = new Set([...rangees, enGrand.cle])
      enGrand = null
      suivant()
    }, EN_GRAND)
  }
  function illisible(cle) { illisibles = new Set([...illisibles, cle]) }
  let minuterie
  onMount(() => { lire(); minuterie = setInterval(() => { if (!document.hidden) lire() }, 3000) })
  onDestroy(() => { clearInterval(minuterie); clearTimeout(minuteGrand) })
  let immortalises = $derived(j ? j.duos.filter((d) => d.photos > 0).length : 0)
  // 1.69 : un décor dessiné à plat joue « Tout le monde debout ! » puis les duos, un par un ; le selfie qui arrive passe toujours en grand par-dessus
  // 1.69.1 : l'essai depuis les Réglages, sur un ordinateur, montre les mêmes écrans que la télé
  const plat = (['ecran', 'visite'].includes(tele) || (essai && window.innerWidth >= 1100)) && estPlat(E.decor.scene)
  let gens = $state([]), dessine = $state(false)
  const ouvertA = performance.now(), direct = { reste: () => Math.max(0, debout - (performance.now() - ouvertA) / 1000) }
  onMount(() => { if (plat) api.get(`/api/soirees/${soiree}`).then((s) => (gens = s.participants.filter((g) => g.etat !== 'ecarte'))).catch(() => {}) })
  const tous = $derived(gens.length ? gens : [...new Map((j?.duos ?? []).flatMap((d) => d.invites).map((g) => [g.id, g])).values()])
  const montree = (d) => (d.photo && rangees.has(d.cle) && !illisibles.has(d.cle) ? adresse(d) : null)
  const scene = $derived(plat ? deEcran({ gens: tous, direct, prets: !!j, selfies: !!j?.photos.possibles, duos: (j?.duos ?? []).map((d) => ({ ...d, selfie: montree(d) })) }) : null)
  const versionScene = $derived(plat ? [!!j, tous.length, ...(j?.duos ?? []).map((d) => `${d.cle}${montree(d) ?? ''}`)].join('|') : 0)
  const image_ = (src) => new Promise((ok) => { const i = new Image(); i.onload = () => ok(i); i.onerror = () => ok(null); i.src = src })
  const enrichir = async (A, D) => { await Promise.all(D.duos.map(async (d) => { if (typeof d.selfie === 'string') d.selfie = await image_(d.selfie) })); return A }
  const noms = (d) => `${d.invites[0].prenom} et ${d.invites[1].prenom}`
</script>

<!-- 1.48 : la trame de cœurs, et un duo en deux cœurs qui se rejoignent ; leur selfie prend la place, en cœur lui aussi -->
<div class="fixed inset-0 z-30 bg-[var(--e-nuit,#0b0a09)]" class:ton-vif={aVif()}>
<Trame dessin={() => ({ vif: true })} leger={tele !== 'ecran' && tele !== 'visite'} nom="jumeaux" cle={reste > 0 ? 'debout' : 'jumeaux'} />
{#if plat && tous.length}<EcranDessin moment={reste > 0 ? M.debout : M.jumeaux} donnees={scene} version={versionScene} portraits={tous.map((g) => ({ id: g.id, portrait: portrait(g) }))} {enrichir} onpret={() => (dessine = true)} nom="jumeaux" z={0} />{/if}
{#if reste > 0}
<div class="cadre" class:sous={dessine && !volume.panne} data-trou data-debout>
  <h1 class="titre-tele debout">Tout le monde<br />debout !</h1>
  <p class="consigne">Les jumeaux de vote arrivent.</p>
  {#key reste}<p class="titre-tele or-tele compte" role="timer">{reste}</p>{/key}
</div>
{:else}
<div class="cadre" class:sous={dessine && !volume.panne} class:dense={ID && j?.duos.length > 4} data-trou>
  <h1 class="titre-tele">Les jumeaux de vote</h1>

  {#if erreur}<p class="mt-6" role="alert">{erreur}</p>
  {:else if j && !j.duos.length}
    <p class="mt-10 text-center text-intertitre text-muted-foreground">Pas assez de chansons notées en commun pour former des duos.</p>
  {:else if j}
    <ul class="mosaique" aria-label="Duos de jumeaux de vote" style="--n: {j.duos.length > 4 ? Math.ceil(j.duos.length / 2) : j.duos.length}; --r: {j.duos.length > 4 ? 2 : 1}">
      {#each j.duos as d, i (d.cle)}
        {@const montree = d.photo && rangees.has(d.cle) && !illisibles.has(d.cle)}
        <li class="duo" class:allume={d.photos > 0} style="animation-delay: {0.3 + i * 0.5}s">
          <div class="coeurs">
            {#if montree}
              <span class="selfie"><img class="photo-duo" src={adresse(d)} alt="Selfie de {noms(d)}" onerror={() => illisible(d.cle)} /></span>
            {:else}
              <span class="un"><PhotoCoeur src={portrait(d.invites[0])} prenom={d.invites[0].prenom} jury={d.invites[0].jury} /></span>
              <span class="autre"><PhotoCoeur src={portrait(d.invites[1])} prenom={d.invites[1].prenom} jury={d.invites[1].jury} /></span>
            {/if}
          </div>
          <span class="noms titre-tele" aria-label="{d.invites[0].prenom} {d.reciproques ? 'et' : 'a pour jumeau'} {d.invites[1].prenom}">
            {#if d.reciproques}<span class="nom">{d.invites[0].prenom}</span> <span class="ensemble">et <span class="nom">{d.invites[1].prenom}</span></span>{:else}<span class="ensemble"><span class="nom">{d.invites[0].prenom}</span> <span class="lien" aria-hidden="true">→</span></span> <span class="nom">{d.invites[1].prenom}</span>{/if}
          </span>
          <span class="tranche or-tele">{d.tranche}{d.reciproques ? ', réciproques' : ''}</span>
          {#if d.photos > 0 && !montree}<span class="photo">Immortalisés</span>{/if}
        </li>
      {/each}
    </ul>
    <p class="invite">
      {#if j.photos.possibles}
        <strong>Immortalisez vos jumeaux de vote !</strong><br />Un selfie à deux avec votre téléphone, et il remplace vos {ID ? 'portraits' : 'cœurs'}{immortalises ? ` · ${immortalises} duo${immortalises > 1 ? 's' : ''} sur ${j.duos.length}` : ''}.
      {:else}Bravo aux jumeaux de la soirée !{/if}
    </p>
  {/if}

  {#if enGrand}
    {#key enGrand.cle}
      <div class="voile" role="status" aria-live="polite">
        <figure class="polaroid">
          {#if illisibles.has(enGrand.cle)}
            <div class="sans-image"><Camera class="size-12" /></div>
          {:else}
            <img src={adresse(enGrand)} alt="Selfie de {noms(enGrand)}" onerror={() => illisible(enGrand.cle)} />
          {/if}
          <figcaption>{noms(enGrand)}</figcaption>
        </figure>
        <p class="legende">Immortalisés · {enGrand.tranche}</p>
        <div class="eclair" aria-hidden="true"></div>
      </div>
    {/key}
  {/if}
</div>
{/if}
{#if !tele}<div class="absolute top-[max(0.75rem,env(safe-area-inset-top))] right-[max(0.75rem,env(safe-area-inset-right))]"><Button variant="outline" class="nu-ecranjumeaux-commande" onclick={onferme}>Fermer</Button></div>{/if}
</div>

<style>
  :global(.nu-ecranjumeaux-commande) { min-height: 2.75rem; border-radius: 999px; border: 1px solid var(--border); background: var(--background); padding: 0 1rem; color: var(--muted-foreground); }
  /* le décor à plat a pris l'écran : seul le selfie en grand passe devant */
  .sous > :global(:not(.voile)) { visibility: hidden; }
  .cadre { position: absolute; left: 50%; top: 50%; display: grid; max-width: 88vw; max-height: 92vh; transform: translate(-50%, -50%); justify-items: center; gap: 2.6vh; text-align: center; }
  h1 { font-size: clamp(1.6rem, 10vh, 7.5rem); white-space: nowrap; }
  .mosaique { display: grid; grid-template-columns: repeat(var(--n), auto); gap: 2vh 2.4vw; }
  .duo { --c: min(calc(30vh / var(--r)), calc(44vw / var(--n))); display: flex; width: calc(var(--c) * 1.78); flex-direction: column; align-items: center; animation: entrer 0.5s ease-out both; }
  .coeurs { position: relative; width: calc(var(--c) * 1.78); height: var(--c); }
  .coeurs .un, .coeurs .autre { position: absolute; top: 0; width: var(--c); height: var(--c); animation: joindre 0.8s 0.5s cubic-bezier(0.3, 1.2, 0.4, 1) both; }
  .coeurs .un { --de: calc(var(--c) * -0.5); left: 0; } .coeurs .autre { --de: calc(var(--c) * 0.5); right: 0; }
  /* 1.50 : le selfie en entier (jamais rogné : dans un cœur, les visages du bord étaient coupés), à la place des deux cœurs */
  .selfie { position: absolute; inset: 0; display: grid; place-items: center; animation: poser 0.6s cubic-bezier(0.2, 0.8, 0.2, 1) both; }
  .photo-duo { box-sizing: border-box; max-width: 100%; height: var(--c); object-fit: contain; border: 0.45vh solid var(--e-or,#ffc93c); border-radius: 1.6vh; }
  /* 1.51 : huit duos, dans une police plus large : tout tient encore dans l'écran */
  .dense { gap: 1.5vh; } .dense h1 { font-size: 7.6vh; } .dense .duo { --c: min(12.6vh, calc(44vw / var(--n))); width: 21vw; } .dense .noms { margin-top: 1vh; font-size: calc(3.3vh * var(--e-serre, 1)); } .dense .tranche { font-size: 2.5vh; } .dense .mosaique { gap: 1.4vh 0.6vw; }
  .debout { font-size: clamp(2rem, 17vh, 12rem); }
  .consigne { font-size: clamp(1rem, 4.4vh, 3rem); }
  .compte { font-size: 20vh; animation: poser 0.35s ease-out both; }
  .noms { margin-top: 1.4vh; font-size: clamp(0.95rem, calc(6.2vh / var(--r) + 0.6vh), 4rem); line-height: 1.12; text-wrap: balance; overflow-wrap: anywhere; }
  .tranche, .photo, .invite { font-size: clamp(0.8rem, 3vh, 2rem); }
  .ensemble { white-space: nowrap; }
  .tranche { margin-top: 0.6vh; }
  .photo, .invite { color: var(--e-doux,#e4d8d1); }
  .invite strong { color: var(--e-or,#ffc93c); font-size: 1.45em; font-weight: 600; }
  .ton-vif .invite strong { color: var(--v-texte); }
  @media (orientation: portrait) { .mosaique { grid-template-columns: 1fr; } .cadre { overflow-y: auto; } .duo { --c: 13vh; } h1 { white-space: normal; } }
  .voile { position: fixed; left: -50vw; right: -50vw; top: -60vh; bottom: -60vh; z-index: 5; display: grid; place-content: center; justify-items: center; background: rgba(12, 10, 9, 0.85); }
  .polaroid { margin: 0; padding: 1.4vh 1.4vh 2vh; border-radius: 0.4rem; background: #f6f0ff; box-shadow: 0 3vh 8vh rgba(0, 0, 0, 0.6);
    animation: grand 0.8s cubic-bezier(0.2, 0.8, 0.2, 1) both; }
  .polaroid img { display: block; max-width: 74vw; height: 70vh; object-fit: contain; border-radius: 2px; }
  .sans-image { display: grid; width: 70vh; height: 60vh; place-items: center; background: #2a2530; color: #c9bfb2; }
  .polaroid figcaption { margin-top: 1.2vh; text-align: center; color: #1b1035; font-size: clamp(1.1rem, 4vh, 1.9rem); font-weight: 600; }
  .legende { margin-top: 2.4vh; color: var(--primary); font-size: clamp(1rem, 3.2vh, 1.5rem); }
  .eclair { pointer-events: none; position: absolute; inset: 0; background: #fff; animation: eclair 0.7s ease-out both; }
  @keyframes entrer { from { opacity: 0; } }
  @keyframes joindre { from { transform: translateX(var(--de)); } }
  @keyframes poser { from { opacity: 0; transform: scale(0.6); } to { opacity: 1; transform: none; } }
  @keyframes grand { 0% { opacity: 0; transform: scale(0.4) rotate(-4deg); } 60% { opacity: 1; transform: scale(1.03) rotate(1deg); } 100% { opacity: 1; transform: rotate(-1deg); } }
  @keyframes eclair { from { opacity: 0.9; } to { opacity: 0; } }
  @media (prefers-reduced-motion: reduce) { .duo, .coeurs span, .polaroid { animation: none; } .eclair { display: none; } }
</style>
