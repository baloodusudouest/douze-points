<script>
  // 1.52 : l'habillage de la télé se choisit pour chaque soirée, au-dessus des images de l'évènement, jusqu'au dévoilement ; la télé le prend dans
  // la seconde. 1.82 : ici, le décor choisi ; il se change dans « Importer l'habillage » (lib/habillage/Importer.svelte), comme à la création.
  import ApercuHabillage from './ApercuHabillage.svelte'
  import ChoixDouze from './ChoixDouze.svelte'
  import { Button } from './components/ui/button/index.js'
  let { soiree } = $props()
  const choisi = $derived(soiree.habillage?.id ?? '')
  const actuel = $derived(soiree.habillage ? { id: choisi, nom: soiree.habillage.donnees.nom, description: soiree.habillage.donnees.description, donnees: soiree.habillage.donnees } : { id: '', nom: 'Cœurs', description: "La trame de cœurs de l'appli." })
</script>

<section class="mt-4 rounded-2xl border bg-card p-5" aria-label="Habillage de la télé" data-choix-habillage={choisi || 'coeurs'}>
  <h2 class="text-intertitre font-semibold">Habillage de la télé</h2>
  <p class="text-secondaire text-muted-foreground">Le décor de tous les écrans de la télé, pour cette soirée. Il se change jusqu'au dévoilement ; une vidéo de l'ouverture déjà tournée est alors à refaire.</p>
  <div class="mt-3 flex flex-wrap items-center gap-4">
    <div class="w-48 max-w-full">{#key choisi}<ApercuHabillage habillage={actuel} />{/key}</div>
    <p class="min-w-0 flex-1 basis-40"><span class="block font-medium" data-habillage-actuel>{actuel.nom}</span><span class="block text-petit text-muted-foreground">{actuel.description}</span></p>
    <Button variant="outline" href={`#/habillage/importer?soiree=${soiree.id}`} data-changer-habillage>{choisi ? "Changer l'habillage" : "Importer l'habillage"}</Button>
    <ChoixDouze soiree={soiree.id} version={`${choisi}-${soiree.ville}-${soiree.pays_hote}-${soiree.annee}`} />
  </div>
</section>
