<script>
  // 1.75 : la page du cadre « Un téléphone d'invité » de « Montrer l'application » (« #/tele?invite=noter ») : la vraie page des invités, à qui
  // la soirée inventée (lib/demoInvite.js) répond à la place du serveur.
  import { onMount } from 'svelte'
  import { api, visiter } from '$lib/api.js'
  import { creerSoiree, JETON } from '$lib/demoInvite.js'
  import Invite from '../invite/Invite.svelte'
  import { FILMS, jouerFilm } from '$lib/filmInvite.js'
  // 1.77 : `film` : la page se joue toute seule, puis le dit à celle qui la montre
  let { etape, film = '' } = $props()
  let depart = $state.raw(null), erreur = $state('')
  onMount(() => {
    const vrai = window.fetch
    let la = true
    const q = new URLSearchParams(location.hash.split('?')[1] ?? ''), garde = new URLSearchParams([...q].filter(([c]) => c === 'emission' || c === 'habillage'))          // 1.84.2
    api.get(`/api/visite${garde.size ? `?${garde}` : ''}`).then((donnees) => {
      const s = creerSoiree(donnees, etape), racine = `/invite/${JETON}/api/`
      visiter({ lire: () => undefined, image: s.image })
      try { localStorage.removeItem('douze-points:' + JETON); sessionStorage.removeItem('douze-points:' + JETON + ':saisie') } catch { /* stockage fermé */ }
      const rendre = ({ statut, corps }) => new Response(JSON.stringify(corps), { status: statut, headers: { 'Content-Type': 'application/json' } })
      window.fetch = async (adresse, o = {}) => {
        const chemin = String(adresse?.url ?? adresse), methode = o.method ?? 'GET'
        if (chemin.startsWith(racine)) return rendre(s.repondre(methode, chemin.slice(racine.length), typeof o.body === 'string' ? JSON.parse(o.body) : undefined))
        if (chemin === '/api/session') return rendre({ statut: 200, corps: { connecte: false } })          // on voit ce que voit un invité, pas l'hôte
        if (methode !== 'GET') return rendre({ statut: 403, corps: { detail: "Démo : rien n'est envoyé." } })
        return vrai(adresse, o)
      }
      depart = s.depart
      const f = FILMS.find((x) => x.cle === film)
      if (f) jouerFilm(f, () => la).then(() => la && window.parent.postMessage({ filmFini: f.cle }, location.origin))
    }).catch((x) => (erreur = x.message))
    return () => { la = false; window.fetch = vrai }
  })
</script>

{#if erreur}<p class="grid h-screen place-items-center p-6 text-center text-muted-foreground" role="alert">{erreur}</p>
{:else if depart}<Invite jeton={JETON} {depart} />{/if}
