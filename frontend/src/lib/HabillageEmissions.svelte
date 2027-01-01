<script>
  // 1.75 (demande et maquette validées par le propriétaire le 31/12/2026) : tout ce qui se joue pour chaque émission, dans l'ordre de la soirée :
  // sons, vidéos, calages. Le même habillage chaque année ; celui de la ville se choisit toujours dans la soirée. Le serveur dit d'où vient
  // chaque élément (GET /api/emissions) : le fichier de l'émission, sinon le repli, sinon l'appli.
  import { pave } from '$lib/pave.svelte.js'
  import { onDestroy, onMount, tick } from 'svelte'
  import ArrowDown from '@lucide/svelte/icons/arrow-down'
  import Music from '@lucide/svelte/icons/music'
  import Video from '@lucide/svelte/icons/video'
  import { api } from './api.js'
  import * as sons from './sons.js'
  import { Button } from './components/ui/button/index.js'
  import BoutonMaintenu from './components/BoutonMaintenu.svelte'
  import MontrerAppli, { amorcer } from './MontrerAppli.svelte'
  import ApercuHabillage from './ApercuHabillage.svelte'
  import GrilleHabillages from './GrilleHabillages.svelte'
  // `volume` : celui des Réglages ; `onchange` : un fichier ou un nom a changé (le reste de la page se relit)
  let { volume = 70, onchange = () => {} } = $props()

  const ETATS = { propre: "Propre à l'émission", repli: 'Vient du repli', appli: "Son de l'appli", vide: 'Rien de déposé' }
  const CALAGES = { fait: ['Calage fait', 'Revoir le calage'], a_refaire: ['Calage à refaire : la musique a changé', 'Refaire le calage'],
    herite: ['Calage hérité du repli, pas encore réglé pour cette musique', 'Caler'], repli: ['Calage du repli, avec sa musique', 'Voir le calage du repli'],
    appli: ["Repères de l'appli, pas encore calé", 'Caler'] }
  const SONS = '.mp3,.m4a,.ogg,.wav,audio/mpeg,audio/mp4,audio/x-m4a,audio/ogg,audio/wav,audio/x-wav', FILMS = '.mp4,.m4v,.webm,video/mp4,video/webm'
  const SON_MAX = 5, VIDEO_MAX = 400          // Mo

  let toutes = $state([]), essai = $state(null), erreur = $state(''), sur = $state('demi1'), racine = $state(null)
  let dit = $state({}), envoi = $state(null), vue = $state(''), ecouteDe = $state(''), montre = $state(null), essaiDit = $state('')
  const e = $derived(toutes.find((x) => x.cle === sur))
  const repli = $derived(sur === 'repli')
  const nomme = $derived(e ? `${e.emission} · ${e.nom}` : '')

  // 1.79.2 (demande du propriétaire du 01/01/2027) : le décor de « Essayer sur cet appareil » se choisit ici ; l'appareil le retient. Aucune soirée ne change.
  const GARDE = 'douze-points:habillage-essai'
  let habillages = $state.raw([]), lieux = $state.raw([]), choix = $state(''), choisir = $state(false)
  try { choix = localStorage.getItem(GARDE) ?? '' } catch { /* stockage fermé */ }
  const decor = $derived(habillages.find((h) => h.id === choix) ?? { id: '', nom: 'Cœurs' })
  const charges = api.get('/api/habillages?donnees=1').then((r) => { habillages = r.habillages; lieux = r.lieux }).catch((x) => (erreur = x.message))
  async function prendre(h) {
    choix = h.id; choisir = false
    try { localStorage.setItem(GARDE, h.id) } catch { /* stockage fermé */ }
    await tick()
    racine?.querySelector('[data-changer-decor]')?.focus()
  }

  async function lire() {
    try { const r = await api.get('/api/emissions'); toutes = r.emissions; essai = r.essai; erreur = '' } catch (x) { erreur = x.message }
  }
  const duree = (s) => { const n = Math.round(s); return n < 1 ? '' : n < 60 ? `${n} s` : `${Math.floor(n / 60)} min ${String(n % 60).padStart(2, '0')}` }
  const decrit = (f) => [f.titre, duree(f.duree)].filter(Boolean).join(' · ')

  // ---- l'onglet : « #/reglages?emission=demi1 » l'ouvre (la soirée, les pages de calage)
  const ouvert = pave(location.hash.startsWith('#/reglages?'))          // un lien mène ici : le pavé s'ouvre
  function demande() { return location.hash.startsWith('#/reglages?') ? location.hash.match(/[?&]emission=(demi1|demi2|finale|repli)/)?.[1] : null }
  let placer = 0
  async function suivre() {
    const d = demande()
    if (!d) return
    aller(d)
    await tick()
    // les sections du dessus se remplissent après : on reste sur celle-ci deux secondes, sauf si l'hôte fait défiler
    const fin = Date.now() + 2000
    clearInterval(placer)
    const poser = () => { if (Date.now() > fin) clearInterval(placer); else if (Math.abs(racine?.getBoundingClientRect().top ?? 0) > 60) racine.scrollIntoView({ block: 'start' }) }
    poser()
    placer = setInterval(poser, 100)
  }
  const lacher = () => clearInterval(placer)
  function aller(cle) { if (cle !== sur) { taire(); vue = ''; dit = {}; essaiDit = '' } sur = cle }

  async function renommer(ev) {
    const c = ev.currentTarget
    try { await api.put('/api/reglages', { noms_habillages: { [sur]: c.value } }); await lire(); c.value = e.nom; onchange() } catch (x) { erreur = x.message }
  }

  // ---- déposer, retirer, choisir un fichier gardé
  const dire = (cle, texte, souci = false) => (dit = { ...dit, [cle]: { texte, souci } })
  async function change(...noms) {
    for (const n of noms) sons.oublier(n)
    await Promise.all([lire(), sons.chargerFichiers()])
    onchange()
  }
  function envoyer(sorte, nom, fichier) {
    const titre = fichier.name.replace(/\.[a-z0-9]{2,4}$/i, '').replaceAll('_', ' ')
    return new Promise((ok, non) => {
      const x = new XMLHttpRequest()
      x.open('PUT', `/api/${sorte === 'video' ? 'videos' : 'sons'}/${nom}?${new URLSearchParams({ titre })}`)
      x.withCredentials = true
      x.setRequestHeader('Content-Type', fichier.type || 'application/octet-stream')
      x.upload.onprogress = (p) => { if (p.lengthComputable && envoi) envoi = { ...envoi, part: Math.round((p.loaded / p.total) * 100) } }
      x.onload = () => {
        if (x.status >= 200 && x.status < 300) return ok()
        let d = ''; try { d = JSON.parse(x.responseText).detail } catch { /* pas du JSON */ }
        non(new Error(typeof d === 'string' && d ? d : `Le serveur a répondu ${x.status}.`))
      }
      x.onerror = () => non(new Error("L'envoi a échoué : rien n'est remplacé."))
      x.send(fichier)
    })
  }
  async function deposer(l, ev) {
    const fichier = ev.currentTarget.files?.[0]
    ev.currentTarget.value = ''
    if (!fichier || envoi) return
    taire(); vue = ''
    const film = /\.(mp4|m4v|webm)$/i.test(fichier.name) || (fichier.type.startsWith('video/') && !/\.(m4a|ogg)$/i.test(fichier.name))
    const sorte = film ? 'video' : 'son', nom = l.places[sorte]
    if (!nom) return dire(l.cle, film ? 'Il faut un son ici : mp3, m4a, ogg ou wav.' : 'Il faut une vidéo ici : mp4 ou webm.', true)
    const max = film ? VIDEO_MAX : SON_MAX
    if (fichier.size > max * 1048576) return dire(l.cle, `Fichier trop lourd : ${max} Mo au plus pour ${film ? 'une vidéo' : 'un son'}.`, true)
    envoi = { cle: l.cle, part: 0 }
    try {
      if (!film) try { await sons.decoder(await fichier.arrayBuffer()) } catch { throw new Error(`« ${fichier.name} » ne se lit pas dans ce navigateur : rien n'est envoyé.`) }
      await envoyer(sorte, nom, fichier)
      await change(nom)
      const sous = !film && l.places.video && e.elements.find((x) => x.cle === l.cle)?.fichier?.sorte === 'video'
      dire(l.cle, `« ${fichier.name} » est déposé.${sous ? ' La vidéo passe devant : ce son sert si tu la retires.' : ''}`)
    } catch (x) { dire(l.cle, x.message, true) } finally { envoi = null }
  }
  async function retirer(l) {
    const f = l.fichier
    taire(); vue = ''
    try {
      await api.del(`/api/${f.sorte === 'video' ? 'videos' : 'sons'}/${f.nom}`)
      await change(f.nom)
      dire(l.cle, f.sorte === 'video' ? `« ${f.titre} » est retiré.` : `« ${f.titre} » ne joue plus. Il reste dans les fichiers gardés.`)
    } catch (x) { dire(l.cle, x.message, true) }
  }
  async function garde(l, g, supprimer) {
    const adresse = `/api/sons/${l.places.son}/gardes/${g.id}`
    taire()
    try {
      if (supprimer) await api.del(adresse); else await api.post(`${adresse}/choisir`, {})
      await change(l.places.son)
      dire(l.cle, supprimer ? `« ${g.titre} » est supprimé.` : `« ${g.titre} » est maintenant déposé ici.`)
    } catch (x) { dire(l.cle, x.message, true) }
  }

  // ---- écouter, voir : un seul à la fois
  let lecteur = null
  function taire() { lecteur?.pause(); lecteur = null; ecouteDe = '' }
  function ecouter(l, adresse, cle) {
    const meme = ecouteDe === cle
    taire()
    if (meme) return
    if (!adresse) { sons.ecouterSon(l.places.son.replace(/_(demi1|demi2|finale)$/, '')); return }          // le son de l'appli
    const a = (lecteur = new Audio(adresse))
    a.volume = volume / 100
    a.onended = taire
    ecouteDe = cle
    a.play().catch(() => { if (lecteur === a) { taire(); dire(l.cle, 'Ce fichier ne se lit pas dans ce navigateur.', true) } })
  }

  // ---- « Essayer cette émission »
  async function essayer() {
    essaiDit = ''
    try { await api.post(`/api/emissions/${sur}/essai`, {}); essaiDit = "L'essai passe à la télé : un court extrait de chaque moment." } catch (x) { essaiDit = x.message }
    lire()
  }
  async function arreterEssai() { try { await api.post('/api/tele/essai-fini', {}); essaiDit = '' } catch (x) { essaiDit = x.message } lire() }
  async function ici() { taire(); amorcer(); await charges; montre = repli ? 'unique' : sur }          // `amorcer` d'abord : le son veut le geste

  let minuterie = 0
  onMount(async () => {
    await lire(); suivre()
    // la télé s'allume, une soirée s'ouvre : le bouton d'essai suit
    minuterie = setInterval(async () => { if (!document.hidden && !montre) try { essai = (await api.get('/api/emissions')).essai } catch { /* au prochain tour */ } }, 5000)
  })
  onDestroy(() => { clearInterval(minuterie); lacher(); taire() })
</script>

<svelte:window onhashchange={suivre} onwheel={lacher} ontouchstart={lacher} onkeydown={lacher} onpointerdown={lacher} />

<section {@attach ouvert} class="mt-4 rounded-2xl border bg-card p-5" aria-label="Habillage des émissions" bind:this={racine} data-habillage-emissions>
  <h2 class="text-intertitre font-semibold">Habillage des émissions</h2>
  <p class="mt-1 text-secondaire text-muted-foreground">Les sons et les vidéos de chaque émission, les mêmes chaque année. Le décor de la ville se choisit toujours dans la soirée.</p>
  {#if erreur}<p class="mt-2 text-secondaire text-destructive" role="alert">{erreur}</p>{/if}
  {#if e}
    <div class="onglets" role="group" aria-label="Émission">
      {#each toutes as o (o.cle)}
        <Button variant="outline" class="h-auto min-h-15 w-full flex-col items-start justify-center gap-0 rounded-xl px-3.5 py-2 text-left whitespace-normal {o.cle === sur ? 'border-primary! bg-primary/22!' : 'border-border! bg-transparent!'} text-foreground!"
                aria-pressed={o.cle === sur} onclick={() => aller(o.cle)} data-onglet-emission={o.cle}>
          <span class="text-petit font-normal {o.cle === sur ? '' : 'text-muted-foreground'}">{o.emission}</span><span class="max-w-full font-semibold break-words">{o.nom}</span>
        </Button>
      {/each}
    </div>

    <div class="mt-4 grid items-end gap-x-6 gap-y-3 sm:grid-cols-2">
      <label class="grid gap-1 text-secondaire">Nom de cet habillage
        {#key sur}<input class="saisie w-full" value={e.nom} maxlength="40" onchange={renommer} data-nom-habillage />{/key}</label>
      <div data-prets={e.prets}>
        <p><span class="text-grand font-light">{e.prets}</span> sur {e.total} {repli ? 'déposés' : 'prêts'}</p>
        <div class="traits" aria-hidden="true">{#each e.elements as l (l.cle)}<span class:plein={l.etat === 'propre'}></span>{/each}</div>
      </div>
    </div>
    <div class="mt-4 flex flex-wrap items-center gap-3">
      {#if essai?.en_cours}<Button variant="outline" onclick={arreterEssai} data-arreter-essai>Arrêter l'essai à la télé</Button>
      {:else}<Button disabled={!essai?.possible} aria-describedby={essai?.possible ? undefined : 'essai-raison'} onclick={essayer} data-essayer-emission>Essayer cette émission</Button>{/if}
      <Button variant="outline" onclick={ici} data-essayer-ici>Essayer sur cet appareil</Button>
      {#if essai && !essai.possible}<p id="essai-raison" class="basis-full text-secondaire text-muted-foreground" data-essai-raison>Essai à la télé impossible. {essai.raison}</p>
      {:else if essaiDit}<p class="basis-full text-secondaire text-muted-foreground" role="status">{essaiDit}</p>{/if}
    </div>
    <div class="mt-4 flex flex-wrap items-center gap-4 rounded-xl border p-3" data-decor-essai={decor.id || 'coeurs'}>
      <div class="w-32 shrink-0">{#key decor.id}<ApercuHabillage habillage={decor} />{/key}</div>
      <p class="min-w-0 flex-1 basis-40"><span class="block text-petit text-muted-foreground">Décor pour essayer sur cet appareil</span><span class="block font-medium">{decor.nom}</span></p>
      <Button variant="outline" aria-expanded={choisir} disabled={!habillages.length} onclick={() => (choisir = !choisir)} data-changer-decor>{choisir ? 'Fermer' : 'Changer'}</Button>
      {#if choisir}<div class="min-w-0 basis-full"><GrilleHabillages tous={habillages} {lieux} choisi={decor.id} onprendre={prendre} /></div>{/if}
    </div>

    <p class="mt-4 text-secondaire text-muted-foreground">L'icône dit ce qu'il faut : une note pour un son, une caméra pour une vidéo. Touche-la pour récupérer le fichier.</p>
    <ol class="lignes" aria-label="Dans l'ordre de la soirée : {nomme}">
      {#each e.elements as l (l.cle)}
        {@const film = l.fichier?.sorte === 'video'}
        <li data-element={l.cle} data-etat={l.etat}>
          <div class="icones">
            {#each ['video', 'son'].filter((s) => s in l.places) as s (s)}
              {@const f = l.fichiers[s]}
              {@const Icone = s === 'video' ? Video : Music}
              {#if f}<a class="icone" class:propre={l.etat === 'propre'} href={f.recuperer} download={f.titre} aria-label={`Récupérer ${s === 'video' ? 'la vidéo' : 'le son'} : ${f.titre}`} data-recuperer={s}>
                <Icone class="size-6" aria-hidden="true" /><span class="fleche" aria-hidden="true"><ArrowDown class="size-3" strokeWidth={3} /></span></a>
              {:else}<span class="icone" role="img" aria-label={s === 'video' ? 'Une vidéo, pas déposée' : 'Un son, pas déposé'}><Icone class="size-6" aria-hidden="true" /></span>{/if}
            {/each}
          </div>
          <div class="texte">
            <p><span class="font-semibold">{l.titre}</span> <span class="text-petit text-muted-foreground">{l.genre}</span></p>
            <p class="text-secondaire break-words" data-fichier>{l.fichier ? decrit(l.fichier) : l.dit}</p>
            <p class="etat" class:propre={l.etat === 'propre'}><span class="point" aria-hidden="true"></span>{l.etat === 'propre' && repli ? 'Fichier du repli' : ETATS[l.etat]}</p>
          </div>
          <div class="gestes">
            {#if film}<Button variant="outline" aria-expanded={vue === l.cle} aria-label={`${vue === l.cle ? 'Fermer' : 'Voir'} : ${l.titre}`} onclick={() => { taire(); vue = vue === l.cle ? '' : l.cle }}>{vue === l.cle ? 'Fermer' : 'Voir'}</Button>
            {:else if l.fichier || l.etat === 'appli'}<Button variant="outline" aria-label={`${ecouteDe === l.cle ? 'Arrêter' : 'Écouter'} : ${l.titre}`} onclick={() => ecouter(l, l.fichier?.adresse, l.cle)}>{ecouteDe === l.cle ? 'Arrêter' : 'Écouter'}</Button>{/if}
            <label class="deposer" class:occupe={!!envoi}>
              <input type="file" class="sr-only" accept={[l.places.video && FILMS, l.places.son && SONS].filter(Boolean).join(',')} disabled={!!envoi}
                     aria-label={`${l.etat === 'propre' ? 'Remplacer' : 'Déposer'} : ${l.titre}`} onchange={(ev) => deposer(l, ev)} data-deposer={l.cle} />
              <span>{envoi?.cle === l.cle ? (envoi.part >= 100 ? 'Vérification…' : `Envoi… ${envoi.part} %`) : l.etat === 'propre' ? 'Remplacer' : 'Déposer'}</span>
            </label>
            {#if l.etat === 'propre'}
              {#if film}<BoutonMaintenu forme="bouton" nom="Retirer" onconfirme={() => retirer(l)} />
              {:else}<Button variant="outline" aria-label={`Retirer : ${l.titre}`} onclick={() => retirer(l)}>Retirer</Button>{/if}
            {/if}
          </div>
          {#if l.calage}
            <div class="calage" data-calage-de={l.calage.etat}>
              <span class="min-w-0 flex-1 basis-56 text-secondaire" class:alerte={l.calage.etat === 'a_refaire'}>{CALAGES[l.calage.etat][0]}{l.calage.etat === 'a_refaire' ? (repli ? ", l'ancien sert en attendant" : ', celui du repli sert en attendant') : ''}</span>
              <a class="caler" href={l.calage.page} data-caler={l.cle}>{CALAGES[l.calage.etat][1]}</a>
            </div>
          {/if}
          {#if vue === l.cle && film}
            <!-- svelte-ignore a11y_media_has_caption : l'hôte la fabrique -->
            <video class="w-full rounded-xl bg-black" src={l.fichier.adresse} controls autoplay playsinline></video>
          {/if}
          {#if dit[l.cle]}<p class="basis-full text-secondaire {dit[l.cle].souci ? 'text-destructive' : 'text-muted-foreground'}" role={dit[l.cle].souci ? 'alert' : 'status'} data-dit>{dit[l.cle].texte}</p>{/if}
          {#if l.gardes.length}
            <details class="basis-full" data-gardes={l.places.son}>
              <summary class="cursor-pointer text-secondaire text-muted-foreground">Autres sons gardés ({l.gardes.length})</summary>
              <ul class="mt-2 grid gap-1">
                {#each l.gardes as g (g.id)}
                  <li class="flex flex-wrap items-center gap-2 text-secondaire">
                    <span class="min-w-0 flex-1 basis-40 break-words">{g.titre}</span>
                    <Button variant="ghost" size="sm" aria-label={`${ecouteDe === g.id ? 'Arrêter' : 'Écouter'} : ${g.titre}`} onclick={() => ecouter(l, `/api/sons/${l.places.son}/gardes/${g.id}`, g.id)}>{ecouteDe === g.id ? 'Arrêter' : 'Écouter'}</Button>
                    <Button variant="outline" size="sm" aria-label={`Utiliser : ${g.titre}`} onclick={() => garde(l, g, false)}>Utiliser</Button>
                    <BoutonMaintenu nom={`Supprimer ${g.titre}`} onconfirme={() => garde(l, g, true)} />
                  </li>
                {/each}
              </ul>
            </details>
          {/if}
        </li>
      {/each}
    </ol>
    <p class="mt-3 text-secondaire text-muted-foreground">{repli ? "Ce qui sert quand une émission n'a pas son fichier, et pour une soirée hors demi-finales et finale." : "Un élément sans fichier propre prend celui du repli, sinon le son de l'appli."} Sons : 5 Mo au plus. Vidéos : 400 Mo au plus, gardées sur le NAS.</p>
  {/if}
</section>

{#if montre}<MontrerAppli entier habillage={decor.donnees ? { id: decor.id, donnees: decor.donnees } : null} emission={montre} onferme={() => { montre = null; lire() }} />{/if}

<style>
  .onglets { display: grid; grid-template-columns: repeat(auto-fit, minmax(8.5rem, 1fr)); gap: 0.5rem; margin-top: 1rem; }
  .icone:focus-visible, .caler:focus-visible, .deposer:focus-within { outline: 3px solid color-mix(in oklab, var(--primary) 55%, transparent); outline-offset: 2px; }
  .traits { display: flex; gap: 0.25rem; margin-top: 0.35rem; }
  .traits span { flex: 1; height: 0.4rem; border-radius: 1rem; background: var(--border); }
  .traits .plein { background: var(--primary); }
  .lignes { margin-top: 0.75rem; border: 1px solid var(--border); border-radius: 1rem; }
  .lignes > li { display: flex; flex-wrap: wrap; align-items: center; gap: 0.65rem 0.9rem; padding: 0.9rem 1rem; }
  .lignes > li + li { border-top: 1px solid var(--border); }
  .icones { display: grid; gap: 0.75rem; align-self: flex-start; }
  .icone { position: relative; display: grid; width: 3.25rem; height: 3.25rem; place-items: center; border: 1px dashed var(--muted-foreground); border-radius: 0.85rem; color: var(--muted-foreground); }
  a.icone { color: var(--foreground); }
  .icone.propre { border: 1px solid var(--primary); background: color-mix(in oklab, var(--primary) 25%, transparent); }
  .fleche { position: absolute; right: -0.35rem; bottom: -0.35rem; display: grid; width: 1.25rem; height: 1.25rem; place-items: center; border-radius: 1rem; background: var(--primary); color: var(--primary-foreground); }
  .texte { flex: 1 1 12rem; min-width: 0; }
  .etat { display: flex; align-items: center; gap: 0.45rem; margin-top: 0.2rem; font-size: 0.85rem; color: var(--muted-foreground); }
  .etat.propre { color: var(--foreground); }
  .point { width: 0.55rem; height: 0.55rem; border: 2px solid currentColor; border-radius: 1rem; }
  .etat.propre .point { border-color: var(--primary); background: var(--primary); }
  .gestes { display: flex; flex-wrap: wrap; gap: 0.5rem; }
  .deposer, .caler { display: inline-flex; min-height: var(--hauteur-bouton); align-items: center; border: 1px solid var(--primary); border-radius: 0.5rem; padding: 0 0.75rem; font-size: var(--text-secondaire); white-space: nowrap; cursor: pointer; }
  .occupe { opacity: 0.6; }
  .calage { display: flex; flex: 1 1 100%; flex-wrap: wrap; align-items: center; gap: 0.5rem 0.9rem; border-radius: 0.75rem; background: var(--background); padding: 0.5rem 0.5rem 0.5rem 0.9rem; }
  .calage .alerte { color: #ffb45e; }
  @media (max-width: 40rem) { .texte { flex-basis: calc(100% - 4.5rem); } }
</style>
