<script>
  // 1.75 : la page du cadre « Un téléphone d'invité » de « Montrer l'application » (« #/tele?invite=noter ») : la vraie page des invités, à qui
  // la soirée inventée (lib/demoInvite.js) répond à la place du serveur.
  import { onMount } from 'svelte'
  import { api, visiter } from '$lib/api.js'
  import { creerSoiree, JETON } from '$lib/demoInvite.js'
  import Invite from '../invite/Invite.svelte'
  let { etape } = $props()
  let depart = $state.raw(null), erreur = $state('')
  onMount(() => {
    const vrai = window.fetch
    api.get('/api/visite').then((donnees) => {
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
    }).catch((x) => (erreur = x.message))
    return () => { window.fetch = vrai }
  })
</script>

{#if erreur}<p class="grid h-screen place-items-center p-6 text-center text-muted-foreground" role="alert">{erreur}</p>
{:else if depart}<Invite jeton={JETON} {depart} />{/if}
