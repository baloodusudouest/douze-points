<script>
  // 1.21 : la musique de « La Terre la nuit », seulement quand elle est en choix (variable DOUZE_POINTS_TERRE_EN_CHOIX). Sorti des Réglages en 1.82.
  import { onDestroy, onMount } from 'svelte'
  import { api } from '../api.js'
  import * as sons from '../sons.js'
  import { Button } from '../components/ui/button/index.js'
  let { volume: volumeSons = 70 } = $props()
  let listeSons = $state([]), sonsMessage = $state(''), sonsMessageDe = $state(''), sonsErreur = $state(false), enCours = $state('')
  const libelle = (nom) => sons.LIBELLES[nom] ?? nom
  async function lireSons() { try { listeSons = (await api.get('/api/sons')).filter((s) => s.nom === 'carte') } catch (x) { sonsMessage = x.message } }
  onMount(lireSons)
  async function remplacer(nom, ev) {
    const fichier = ev.currentTarget.files?.[0]
    ev.currentTarget.value = ''
    if (!fichier) return
    sonsMessage = ''; sonsMessageDe = nom; sonsErreur = false
    if (fichier.size > 5 * 1024 * 1024) { sonsMessage = 'Fichier trop lourd : 5 Mo au plus.'; sonsErreur = true; return }
    enCours = nom
    try {
      const octets = await fichier.arrayBuffer()
      try { await sons.decoder(octets) }          // avis du conseil : un fichier illisible ici est refusé avant l'envoi
      catch { throw new Error(`« ${fichier.name} » ne se lit pas dans ce navigateur : rien n'est envoyé.`) }
      const titre = fichier.name.replace(/\.[a-z0-9]{2,4}$/i, '').replaceAll('_', ' ')
      const r = await fetch(`/api/sons/${nom}?${new URLSearchParams({ titre })}`, { method: 'PUT', credentials: 'same-origin', body: octets,
        headers: { 'Content-Type': fichier.type || 'application/octet-stream' } })
      if (!r.ok) throw new Error((await r.json().catch(() => null))?.detail || `Le serveur a répondu ${r.status}.`)
      sons.oublier(nom)
      await sons.chargerFichiers()
      sonsMessage = `${libelle(nom)} : remplacé par « ${fichier.name} ».`
      await lireSons()
    } catch (x) { sonsMessage = x.message; sonsErreur = true } finally { enCours = '' }
  }
  // 1.41 (demande du propriétaire du 23/12/2026) : tous les fichiers déposés pour un son sont gardés ; on passe de l'un à
  // l'autre, on écoute avant de choisir. Une seule écoute à la fois.
  let ecoute = null, ecouteDe = $state('')
  function arreterEcoute() { ecoute?.pause(); ecoute = null; ecouteDe = '' }
  onDestroy(arreterEcoute)
  function ecouterGarde(nom, g) {
    const meme = ecouteDe === g.id
    arreterEcoute()
    if (meme) return
    ecoute = new Audio(`/api/sons/${nom}/gardes/${g.id}`)
    ecoute.volume = volumeSons / 100
    ecouteDe = g.id
    ecoute.onended = arreterEcoute
    ecoute.play().catch(() => { sonsMessage = 'Ce fichier ne se lit pas dans ce navigateur.'; sonsMessageDe = nom; sonsErreur = true; arreterEcoute() })
  }
  // 1.75 : le fichier d'une émission s'écoute tel quel ; le repli passe par lib/sons.js, comme sur la télé
  function ecouterFichier(s) {
    if (!s.emission) { sons.ecouterSon(s.nom); return }
    const meme = ecouteDe === s.nom
    arreterEcoute()
    if (meme) return
    ecoute = new Audio(`/api/sons/${s.nom}?v=${s.version}`)
    ecoute.volume = volumeSons / 100
    ecouteDe = s.nom
    ecoute.onended = arreterEcoute
    ecoute.play().catch(() => { sonsMessage = 'Ce fichier ne se lit pas dans ce navigateur.'; sonsMessageDe = s.nom; sonsErreur = true; arreterEcoute() })
  }
  async function surGarde(nom, g, supprimer = false) {
    sonsMessage = ''; sonsMessageDe = nom; sonsErreur = false; enCours = nom; arreterEcoute()
    try {
      const r = await fetch(`/api/sons/${nom}/gardes/${g.id}${supprimer ? '' : '/choisir'}`, { method: supprimer ? 'DELETE' : 'POST', credentials: 'same-origin' })
      if (!r.ok) throw new Error((await r.json().catch(() => null))?.detail || `Le serveur a répondu ${r.status}.`)
      if (!supprimer) { sons.oublier(nom); await sons.chargerFichiers() }
      sonsMessage = supprimer ? `« ${g.titre} » supprimé.` : `${libelle(nom)} : c'est maintenant « ${g.titre} ».`
      await lireSons()
    } catch (x) { sonsMessage = x.message; sonsErreur = true } finally { enCours = '' }
  }
  async function revenir(nom) {
    sonsMessage = ''; sonsMessageDe = nom; sonsErreur = false
    try {
      const r = await fetch(`/api/sons/${nom}`, { method: 'DELETE', credentials: 'same-origin' })
      if (!r.ok) throw new Error(`Le serveur a répondu ${r.status}.`)
      sons.oublier(nom)
      await sons.chargerFichiers()
      sonsMessage = `${libelle(nom)} : plus de fichier joué, il reste dans la liste.`
      await lireSons()
    } catch (x) { sonsMessage = x.message; sonsErreur = true }
  }
</script>

<ul class="mt-3 grid gap-2" aria-label="Les sons" id="liste-sons">
  {#each listeSons as s (s.nom)}
        <li class="flex flex-wrap items-center gap-2 rounded-xl border px-3 py-2">
          <span class="min-w-0 flex-1 basis-48"><span class="block text-secondaire font-medium">{libelle(s.nom)}</span>
            <span class="block text-petit text-muted-foreground">{s.fichier ? `Fichier de l'hôte${s.nivele ? ', mis au niveau' : ''} (${Math.max(1, Math.round(s.taille / 1024))} Ko)` : 'Aucun son tant que tu ne déposes pas de fichier'}</span></span>
          {#if s.fichier}<Button variant="outline" size="sm" onclick={() => ecouterFichier(s)} aria-label="Écouter : {libelle(s.nom)}">{ecouteDe === s.nom ? 'Arrêter' : 'Écouter'}</Button>{/if}
          <label class="remplacer">
            <input type="file" accept="audio/mpeg,audio/mp4,audio/x-m4a,audio/ogg,audio/wav,audio/x-wav,.mp3,.m4a,.ogg,.wav" class="sr-only"
                   aria-label="Remplacer par un fichier : {libelle(s.nom)}" disabled={!!enCours} onchange={(ev) => remplacer(s.nom, ev)} />
            <span>{enCours === s.nom ? 'Envoi…' : s.fichier ? 'Remplacer par un fichier' : 'Déposer un fichier'}</span>
          </label>
          {#if s.fichier}<Button variant="outline" size="sm" onclick={() => revenir(s.nom)} aria-label="Ne plus utiliser : {libelle(s.nom)}">Ne plus utiliser</Button>{/if}
          {#if s.gardes?.length > (s.fichier ? 1 : 0)}
            <!-- 1.41 : les fichiers gardés pour ce son ; celui qui joue est marqué -->
            <ul class="grid basis-full gap-1 border-t pt-2" aria-label="Fichiers gardés : {libelle(s.nom)}" data-gardes={s.nom}>
              {#each s.gardes as g (g.id)}
                <li class="flex flex-wrap items-center gap-2 text-secondaire">
                  <span class="min-w-0 flex-1 basis-40 truncate">{g.titre} {#if g.joue}<span class="rounded-full bg-primary/15 px-2 py-0.5 text-petit font-medium text-primary">Joué</span>{/if}</span>
                  <Button variant="ghost" size="sm" onclick={() => ecouterGarde(s.nom, g)} aria-label="{ecouteDe === g.id ? 'Arrêter' : 'Écouter'} : {g.titre}">{ecouteDe === g.id ? 'Arrêter' : 'Écouter'}</Button>
                  {#if !g.joue}
                    <Button variant="outline" size="sm" disabled={!!enCours} onclick={() => surGarde(s.nom, g)} aria-label="Utiliser : {g.titre}">Utiliser</Button>
                    <Button variant="ghost" size="sm" disabled={!!enCours} onclick={() => surGarde(s.nom, g, true)} aria-label="Supprimer : {g.titre}">Supprimer</Button>
                  {/if}
                </li>
              {/each}
            </ul>
          {/if}
          {#if sonsMessage && sonsMessageDe === s.nom}<p class="basis-full text-secondaire {sonsErreur ? 'text-destructive' : 'text-muted-foreground'}" role={sonsErreur ? 'alert' : 'status'} data-message-son={s.nom}>{sonsMessage}</p>{/if}
        </li>
  {/each}
</ul>

<style>
  .remplacer { display: inline-flex; min-height: var(--hauteur-bouton); align-items: center; border-radius: 0.5rem; border: 1px solid var(--primary); padding: 0 0.75rem; font-size: var(--text-secondaire); cursor: pointer; }
  .remplacer:focus-within { outline: 3px solid color-mix(in oklab, var(--primary) 55%, transparent); outline-offset: 2px; }
</style>
