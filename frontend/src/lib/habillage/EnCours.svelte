<script>
  // 1.63, à part en 1.85 : l'image d'un habillage prévu, pas encore fait : « En cours » en filigrane. Rien à toucher.
  let { src } = $props()
</script>

<div class="attente rounded-lg"><img {src} alt="" loading="lazy" width="480" height="270" /><span>En cours</span></div>

<style>
  .attente { position: relative; aspect-ratio: 16 / 9; overflow: hidden; background: #0a0f1c; container-type: inline-size; }
  .attente img { display: block; width: 100%; height: 100%; object-fit: cover; filter: saturate(0.45) brightness(0.62); }
  .attente span { position: absolute; inset: 0; display: grid; place-items: center; transform: rotate(-16deg); font-size: clamp(1.25rem, 17cqw, 2.4rem); font-weight: 700; letter-spacing: 0.04em; color: rgb(255 255 255 / 0.82); text-shadow: 0 1px 10px rgb(0 0 0 / 0.75); pointer-events: none; }
</style>
