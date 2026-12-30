<script>
  // 1.39 (demande du propriétaire du 23/12/2026) : la photo apéro envoyée, la vidéo de l'ouverture se fait toute seule, sur
  // le premier écran de l'hôte ouvert sur un ordinateur en https (régie, même à l'arrière-plan, ou écran télé). Le
  // serveur note la demande et ne la confie qu'à une page à la fois. `tele` : rien ne s'affiche, une image par
  // rafraîchissement. Partout, le tournage s'efface devant une arrivée, l'ouverture ou le dévoilement sur la télé.
  import { onMount } from 'svelte'
  import { api } from './api.js'
  import { ordinateurCapable } from './ordinateur.js'

  let { tele = false } = $props()
  let suivi = $state(null)          // { texte, pourcent }
  let fini = false
  const onglet = globalThis.crypto?.randomUUID?.() ?? `${Date.now()}-${Math.random()}`
  const attendre = (ms) => new Promise((ok) => setTimeout(ok, ms))
  const occupe = () => !!document.querySelector('[data-sachet], [data-arrivee], [data-ouverture], [data-tele][data-ecran="devoilement"], [data-tele][data-ecran="projecteurs"]')

  async function tourner(soireeId, quoi = 'ouverture') {
    const chemin = `/api/soirees/${soireeId}/${quoi}/film/tournage`, devoilement = quoi === 'devoilement'
    const pris = await api.post(chemin, { action: 'prendre', onglet })
    if (!pris.continuer) { await attendre(1000); return }
    const demande = pris.demande
    let pourcent = 0, attendreTele = false, dernier = Date.now(), bon = true
    const nouvelles = async () => {
      dernier = Date.now()
      try { const r = await api.post(chemin, { action: 'avance', onglet, demande, pourcent }); bon = r.continuer; attendreTele = !!r.attendre } catch { /* le NAS reprendra */ }
    }
    const continuer = async () => {
      if (Date.now() - dernier > 800) await nouvelles()
      // 1.62 : la télé peut jouer dans une autre fenêtre de ce PC : le serveur le dit (`attendre`)
      while ((occupe() || attendreTele) && !fini && bon) { await attendre(1000); await nouvelles() }
      return bon && !fini
    }
    try {
      suivi = { texte: devoilement ? 'Vidéo du dévoilement' : 'Vidéo de l’ouverture : ajout de la photo apéro', pourcent: 0 }
      const donnees = await api.get(`/api/soirees/${soireeId}/${devoilement ? 'devoilement/apercu' : 'ouverture'}`)
      if (devoilement) { /* rien à dire de plus : ni pays, ni points */ }
      else if (!donnees.film.raccord) suivi = { texte: 'Vidéo de l’ouverture en cours', pourcent: 0 }
      else if (donnees.film.raccord === 'invites') suivi = { texte: 'Vidéo de l’ouverture : ajout des photos de la soirée', pourcent: 0 }
      const filmer = devoilement ? (await import('./filmDevoilement.js')).tournerDevoilement : (await import('./filmHymne.js')).tournerHymne
      const r = await filmer(donnees, {
        continuer, menager: tele,
        surImage: (n, total) => { pourcent = Math.floor((n / total) * 95); if (suivi) suivi.pourcent = pourcent },
        surEnvoi: () => { if (Date.now() - dernier > 5000) nouvelles() },
      })
      if (r) { suivi = { texte: devoilement ? 'Vidéo du dévoilement prête' : 'Vidéo de l’ouverture prête', pourcent: 100 }; await attendre(4000) }
      else await api.post(chemin, { action: 'lacher', onglet, demande }).catch(() => {})
    } catch (e) {
      await api.post(chemin, { action: 'echec', onglet, demande, erreur: e?.message || String(e) }).catch(() => {})
      await attendre(3000)
    } finally { suivi = null }
  }

  onMount(() => {
    if (!ordinateurCapable()) return
    ;(async () => {
      while (!fini) {
        try {
          const r = await api.get('/api/ouverture/a-tourner?attendre=8')
          if (fini) continue
          if (r.devoilement) {              // 1.70 : tous les classements sont là : le dévoilement se filme
            if (tele) { await attendre(2500); if (!(await api.get('/api/ouverture/a-tourner')).devoilement) continue }
            if (!fini) await tourner(r.devoilement.soiree_id, 'devoilement')
            continue
          }
          if (!r.soiree_id) continue
          // la régie d'abord ; l'écran télé ne prend le film que si personne d'autre ne l'a pris
          if (tele) { await attendre(2500); if (!(await api.get('/api/ouverture/a-tourner')).soiree_id) continue }
          if (!fini) await tourner(r.soiree_id)
        } catch (e) { await attendre(e?.statut === 401 ? 30000 : 5000) }
      }
    })()
    return () => { fini = true }
  })
</script>

{#if suivi && !tele}
  <p class="film-auto" role="status" data-film-auto>{suivi.texte}{suivi.pourcent < 100 ? ` — ${suivi.pourcent} %` : ''}</p>
{/if}

<style>
  .film-auto { position: fixed; right: 1rem; bottom: calc(1rem + env(safe-area-inset-bottom)); z-index: 40; border-radius: 999px; border: 1px solid rgb(255 255 255 / 0.14);
    background: #1d1a17; padding: 0.5rem 1rem; font-size: 0.85rem; box-shadow: 0 6px 20px rgb(0 0 0 / 0.4); }
  @media (max-width: 767px) { .film-auto { bottom: calc(5.5rem + env(safe-area-inset-bottom)); } }
</style>
