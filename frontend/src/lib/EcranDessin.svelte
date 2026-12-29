<script>
  // 1.69 : un écran d'un décor dessiné à plat (lib/spectacles, `plat`), par-dessus l'écran habituel, qui reste dessous et reprend si le
  // dessin ne marche pas. `moment` : lequel (M) ; son heure part quand il change ; `donnees`, `version`, `portraits`, `enrichir` : voir Spectacle.
  import { untrack } from 'svelte'
  import Spectacle from './Spectacle.svelte'
  import { etat as volume } from './spectacles/direct.svelte.js'
  let { moment, donnees, version = 0, portraits = [], qr = null, enrichir, onrelu, onpret, quand = null, nom = 'ecran', z = 35 } = $props()
  let debut = performance.now(), m = untrack(() => moment)
  const heure = () => { if (m !== moment) { m = moment; debut = performance.now() } return quand?.() ?? { m, t: (performance.now() - debut) / 1000 } }
</script>

{#if !volume.panne}
  <div class="fixed inset-0" style:z-index={z}><Spectacle {donnees} {version} {portraits} {qr} {enrichir} {onrelu} {onpret} quand={heure} {nom} /></div>
{/if}
