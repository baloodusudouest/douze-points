<script>
  // 1.69 : l'accueil de la soirée joué par un décor dessiné à plat : l'attente et le QR code, les arrivées (treize secondes, mêmes appels
  // et même son que lib/Arrivee.svelte), le mode d'emploi, « Tout le monde est là ». Un seul écran, jamais refait : l'arrivée finit sur l'accueil.
  // `gens` : tous les invités ; `colles` : ceux déjà arrivés ; `courant` : l'arrivée à jouer ({ n, cartes, reperes }) ou null ; `reste()` : le décompte (s), ou null.
  import { onDestroy, untrack } from 'svelte'
  import { api } from './api.js'
  import EcranDessin from './EcranDessin.svelte'
  import { M } from './spectacles/index.js'
  import { deSalle } from './spectacles/donnees.js'
  import { etat as volume } from './spectacles/direct.svelte.js'
  import * as sons from './sons.js'
  import { courbe } from './sachet.js'
  import { codePays } from './pays.js'
  let { soireeId, gens = [], colles = new Set(), courant = null, chansons = [], qr = null, coin = false, mode = false, depart = false, reste = () => null, portrait, onpose = () => {}, onfini = () => {} } = $props()
  const doux = (u) => { const v = Math.min(1, Math.max(0, u)); return v * v * (3 - 2 * v) }

  // quand chacun est arrivé : ceux déjà là à l'ouverture de l'écran ont leur courant tout de suite
  const vus = new Map(untrack(() => [...colles].map((id) => [id, -1e9])))
  $effect(() => { for (const id of colles) if (!vus.has(id)) vus.set(id, performance.now()) })
  let auCoin = untrack(() => (coin ? -1e9 : null))
  $effect(() => { if (coin) auCoin ??= performance.now() })
  const direct = { venu: (i) => { const a = vus.get(gens[i]?.id); return a === undefined ? 0 : doux((performance.now() - a) / 1200) },
                   grand: () => (auCoin === null ? 1 : 1 - doux((performance.now() - auCoin) / 600)), reste: () => reste() }

  // leurs photos « carte postale », demandées dès l'accueil puis à chaque arrivée : elles sont là quand l'arche s'ouvre
  const image = (src) => new Promise((ok) => { const i = new Image(); i.onload = () => ok(i); i.onerror = () => ok(null); i.src = src })
  const photos = new Map(), lues = new Map()
  let lecture = Promise.resolve()
  function lirePhotos() {
    lecture = api.get(`/api/soirees/${soireeId}/ouverture/cartes`).then(({ cartes = {} }) => Promise.all(Object.entries(cartes).map(async ([id, urls]) => {
      photos.set(id, (await Promise.all((urls ?? []).slice(0, 4).map((u) => { if (!lues.has(u)) lues.set(u, image(u)); return lues.get(u) }))).filter(Boolean))
    }))).catch(() => {})
  }
  const presents = $derived(gens.filter((g) => g.arrive).length)
  $effect(() => { void presents; void courant?.n; untrack(lirePhotos) })
  const enrichir = async (A) => { await Promise.race([lecture, new Promise((ok) => setTimeout(ok, 1500))]); return { ...A, cartes: photos } }

  const donnees = $derived(deSalle({ salle: gens, cartes: courant?.cartes ?? [], chansons: chansons.map((c) => ({ ...c, code: codePays(c.pays, c.code_pays) })), direct }))
  const version = $derived([courant?.n ?? '', chansons.length, ...gens.map((g) => `${g.id}${g.prenom}${g.jury}${g.arrive}`)].join('|'))
  const portraits = $derived([...gens.filter((g) => g.arrive), ...(courant?.cartes ?? []).filter((c) => !gens.some((g) => g.id === c.id && g.arrive))].map((g) => ({ id: g.id, portrait: portrait(g) })))

  // l'arrivée part quand ses images sont là, ou au bout de deux secondes et demie : la soirée n'attend pas
  let joue = $state(null)                  // { n, cartes, debut, temps }
  let minuteries = [], finie = 0
  function partir(c) {
    if (!c || joue?.n === c.n || finie === c.n) return
    const temps = courbe(c.reperes)                     // 1.76 : calée sur la musique de l'émission
    joue = { n: c.n, cartes: c.cartes, debut: performance.now(), temps }
    sons.jouer('ouverture')
    minuteries = [setTimeout(() => onpose(c.cartes.map((v) => v.id)), temps.pose), setTimeout(() => { finie = c.n; joue = null; onfini() }, temps.fin + 90 * (c.cartes.length - 1))]
  }
  $effect(() => { const c = courant; if (!c) return; const id = setTimeout(() => partir(c), 2500); return () => clearTimeout(id) })
  const relu = (v) => { if (courant && String(v).startsWith(`${courant.n}|`)) partir(courant) }
  onDestroy(() => { minuteries.forEach(clearTimeout); if (courant && finie !== courant.n && volume.panne) onfini() })          // le dessin a lâché : l'écran habituel reprend, la soirée avance

  const moment = $derived(joue ? M.arrivee : mode ? M.mode : depart ? M.depart : M.accueil)
  const quand = () => (joue ? { m: M.arrivee, t: Math.min(12.99, joue.temps.visuel(performance.now() - joue.debut) / 1000) } : null)
</script>

<div role={joue ? 'status' : null} aria-label={joue ? `Bienvenue ${joue.cartes.map((c) => c.prenom).join(', ')}` : null} data-accueil-dessin data-arrivee={joue ? '' : null}>
  <EcranDessin {moment} {donnees} {version} {portraits} {qr} {enrichir} onrelu={relu} {quand} nom="accueil" />
</div>
