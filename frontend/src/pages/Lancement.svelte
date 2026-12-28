<script>
  // Avant de démarrer : la salle est dans le noir, le « 12 » éteint. Le bouton allume les projecteurs.
  import Logo from '$lib/Logo.svelte'
  import { Button } from '$lib/components/ui/button/index.js'
  import * as generique from '$lib/generique.js'
  // 1.20 : `tele` : sur l'écran télé, le bouton est sur la télécommande du téléphone
  let { soiree, ondemarre = async () => {}, onferme = () => {}, erreur = '', tele = false } = $props()
  let enCours = $state(false)

  async function demarrer() {
    generique.amorcer()            // 1.21 (Ultron 3) : ce clic donne au générique de l'ouverture le droit au son
    enCours = true
    await ondemarre()
    enCours = false
  }
</script>

<div class="fixed inset-0 z-30 grid place-items-center bg-[#0b0a09] p-6 text-center">
  <div>
    <p class="flex justify-center" style="font-size: clamp(7rem, 38vh, 16rem); line-height: 1"><Logo eteint net /></p>
    <h1 class="mt-4 text-grand font-light tracking-tight text-muted-foreground">{soiree.nom}</h1>
    {#if erreur}<p class="mt-3 text-secondaire text-destructive" role="alert">{erreur}</p>{/if}
    {#if !tele}
    <div class="mt-6 flex flex-col items-center gap-3">
      <Button size="lg" onclick={demarrer} disabled={enCours}>Démarrer la soirée</Button>
      <Button variant="link" class="text-muted-foreground" onclick={onferme}>Pas encore</Button>
    </div>
    {/if}
  </div>
</div>
