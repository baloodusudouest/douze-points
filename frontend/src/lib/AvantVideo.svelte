<script>
  // 1.75 : la vidéo avant le dévoilement (lib/avant.svelte.js), plein écran, sans rien par-dessus.
  import { onMount } from 'svelte'
  import { avant, enPanne, jouer } from './avant.svelte.js'
  let v = $state(null), part = $state(false)
  $effect(() => {
    if (!v || !avant.url) return
    let arret = null, fini = false
    jouer(v).then((a) => { part = true; if (fini) a(); else arret = a }).catch(() => { if (!fini) enPanne() })
    return () => { fini = true; arret?.() }
  })
  // rien ne vient (réseau, format) : l'écran habituel, au bout de douze secondes
  onMount(() => { const garde = setTimeout(() => { if (!part) enPanne() }, 12000); return () => clearTimeout(garde) })
</script>

<div class="avant" class:sort={avant.sort} data-avant-video={part ? 'joue' : 'charge'}>
  <!-- svelte-ignore a11y_media_has_caption : l'hôte la fabrique, ses mots sont dans l'image -->
  {#if avant.url}<video bind:this={v} src={avant.url} playsinline onerror={enPanne}></video>{/if}
</div>

<style>
  .avant { position: fixed; inset: 0; z-index: 55; background: #000; transition: opacity 0.5s linear; }
  .avant.sort { opacity: 0; }
  video { width: 100%; height: 100%; object-fit: contain; }
</style>
