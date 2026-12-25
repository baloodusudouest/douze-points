<script>
  // 1.48 : « Tout est prêt ? » : l'essai du salon avant l'arrivée des invités, par le même chemin que la vraie soirée (le PC, l'écran,
  // la recopie et les lampes, le son, l'appli de l'émission). Rien de la soirée ne bouge ; le salon revient comme avant à la fin.
  import { onDestroy, onMount } from 'svelte'
  import { api } from '$lib/api.js'
  import { Button } from '$lib/components/ui/button/index.js'
  let { soiree, maison = false } = $props()
  let lu = $state(null), message = $state(''), occupe = $state(false)
  const c = $derived(lu?.controle ?? null), enCours = $derived(!!c && c.etape !== 'fini')
  async function lire() { if (!document.hidden) try { lu = await api.get(`/api/soirees/${soiree}/controle`) } catch { /* plus tard */ } }
  let minuterie
  onMount(() => { lire(); minuterie = setInterval(() => { if (enCours) lire() }, 1000) })
  onDestroy(() => clearInterval(minuterie))
  async function agir(action) {
    message = ''; occupe = true
    try { lu = await api.post(`/api/soirees/${soiree}/controle`, { action }) } catch (e) { message = e.message } finally { occupe = false }
  }
  const DIT = {
    pc: { ok: 'répond', verrouille: 'session Windows verrouillée : ouvre-la', echec: 'ne répond pas : allume-le', sans: 'programme pas installé (Réglages)' },
    ecran: { ok: 'allumé', echec: "ne s'est pas ouvert sur le PC" },
    recopie: { ok: 'vues à la télé', refus: "la recopie n'est pas arrivée : vérifie AirParrot", muet: 'Home Assistant ne répond pas', sans: 'à vérifier à la main (pas de Home Assistant)' },
    son: { ok: 'entendu', echec: 'pas entendu : volume de la télé, sortie son du PC', sans: 'pas essayé' },
    appli: { ok: 'ouverte', refus: "ne s'est pas ouverte : change à la télécommande", muet: 'Home Assistant ne répond pas', sans: 'à la main' },
  }
  const ORDRE = ['pc', 'recopie', 'son', 'appli', 'fini']
  const lignes = $derived(!c ? [] : [['pc', 'PC', 'pc'], ['ecran', 'Écran de la télé', 'recopie'], ['recopie', 'Recopie et lampes', 'recopie'], ['son', 'Son', 'son'], ['appli', "Appli de l'émission", 'appli']]
    .map(([cle, nom, etape]) => ({ cle, nom, v: c[cle], maintenant: c.etape === etape && !c[cle], apres: ORDRE.indexOf(c.etape) < ORDRE.indexOf(etape) })))
  const rates = $derived(lignes.filter((l) => !['ok', 'sans'].includes(l.v)))
</script>

<div class="grid gap-3" data-controle={c?.etape ?? ''}>
  {#if !enCours}<Button size="lg" variant="outline" class="w-full" disabled={occupe} onclick={() => agir('lancer')} data-controle-lancer>{c ? "Refaire l'essai" : 'Tout est prêt ? Essayer le salon'}</Button>{/if}
  {#if c}
    <p class="text-secondaire" role="status">{enCours ? (c.etape === 'pc' && lu.pc.reveil ? 'Le PC se réveille, deux ou trois minutes…' : 'Essai en cours, ne touche pas au PC.')
      : rates.length ? 'À revoir avant la soirée :' : 'Tout est prêt.'}</p>
    <ul class="grid gap-1 text-secondaire">
      {#each lignes as l (l.cle)}
        <li class="flex items-baseline gap-3" data-point={l.cle} data-etat={l.v}><span class="point" class:ok={l.v === 'ok'} class:rate={l.v && !['ok', 'sans'].includes(l.v)} class:court={l.maintenant} aria-hidden="true"></span>
          <span>{l.nom}</span><span class="ml-auto text-right text-muted-foreground">{l.v ? DIT[l.cle][l.v] ?? l.v : l.maintenant ? 'essai…' : 'ensuite'}</span></li>
      {/each}
    </ul>
    {#if c.etape === 'son' && !c.son}
      <p>Tu entends le son sur la télé ?</p>
      <div class="grid grid-cols-2 gap-2">
        <Button disabled={occupe} onclick={() => agir('son_ok')} data-son-oui>Oui</Button>
        <Button variant="outline" disabled={occupe} onclick={() => agir('son_non')}>Non</Button>
      </div>
    {/if}
    {#if enCours && c.etape !== 'appli'}<Button variant="ghost" disabled={occupe} onclick={() => agir('arreter')}>Arrêter l'essai</Button>{/if}
  {:else if maison}<p class="text-petit text-muted-foreground">Deux minutes, avant l'arrivée des invités. Avec une date et une heure, tu reçois un rappel une heure avant.</p>{/if}
  {#if message}<p class="text-secondaire" role="alert">{message}</p>{/if}
</div>

<style>
  .point { width: 0.6rem; height: 0.6rem; flex: none; border-radius: 999px; border: 1.5px solid var(--muted-foreground); }
  .point.ok { border-color: var(--primary); background: var(--primary); }
  .point.rate { border-color: var(--destructive); background: var(--destructive); }
  .point.court { border-color: var(--primary); animation: battre 1s ease-in-out infinite alternate; }
  @keyframes battre { to { transform: scale(1.5); opacity: 0.4; } }
  @media (prefers-reduced-motion: reduce) { .point.court { animation: none; } }
</style>
