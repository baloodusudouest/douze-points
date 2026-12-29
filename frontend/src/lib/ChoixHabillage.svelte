<script>
  // 1.52 (demande du propriétaire du 26/12/2026) : l'habillage de la télé se choisit dans la soirée, au-dessus des images de l'évènement,
  // avec des vignettes. 1.53 : Cœurs d'abord, puis l'Eurovision de la plus récente à la plus ancienne, puis ceux de l'hôte (l'ordre du serveur). Vraie soirée ou soirée test, jusqu'au dévoilement ; la télé le prend dans la seconde.
  // 1.63 : trois modes par édition (ModesHabillage.svelte).
  import { onMount } from 'svelte'
  import { api } from './api.js'
  import ApercuHabillage from './ApercuHabillage.svelte'
  import ModesHabillage from './ModesHabillage.svelte'
  import { Button } from './components/ui/button/index.js'
  let { soiree, onchange = async () => {} } = $props()
  let tous = $state.raw([]), lieux = $state.raw([]), ouvert = $state(false), occupe = $state(''), erreur = $state('')
  const choisi = $derived(soiree.habillage?.id ?? '')
  const actuel = $derived(soiree.habillage ? { id: choisi, nom: soiree.habillage.donnees.nom, description: soiree.habillage.donnees.description, donnees: soiree.habillage.donnees } : { id: '', nom: 'Cœurs', description: "La trame de cœurs de l'appli." })
  onMount(async () => { try { const r = await api.get('/api/habillages?donnees=1'); tous = r.habillages; lieux = r.lieux } catch (x) { erreur = x.message } })
  async function prendre(h) {
    erreur = ''; occupe = h.id || 'coeurs'
    try { await api.put(`/api/soirees/${soiree.id}/habillage`, { habillage: h.id }); await onchange(); ouvert = false } catch (x) { erreur = x.message } finally { occupe = '' }
  }
</script>

<section class="mt-4 rounded-2xl border bg-card p-5" aria-label="Habillage de la télé" data-choix-habillage>
  <h2 class="text-intertitre font-semibold">Habillage de la télé</h2>
  <p class="text-secondaire text-muted-foreground">L'ambiance de tous les écrans de la télé, pour cette soirée. Elle se change jusqu'au dévoilement.</p>
  <div class="mt-3 flex flex-wrap items-center gap-4">
    <div class="w-48 max-w-full">{#key choisi}<ApercuHabillage habillage={actuel} />{/key}</div>
    <p class="min-w-0 flex-1 basis-40"><span class="block font-medium" data-habillage-actuel>{actuel.nom}</span><span class="block text-petit text-muted-foreground">{actuel.description}</span></p>
    <Button variant="outline" onclick={() => (ouvert = !ouvert)} aria-expanded={ouvert} disabled={!tous.length} data-changer-habillage>{ouvert ? 'Fermer' : 'Changer'}</Button>
  </div>
  {#if ouvert}
    {#each [['Thèmes personnels', tous.filter((h) => h.groupe === 'coeurs' || h.groupe === 'themes')], ['Les tiens', tous.filter((h) => h.groupe === 'perso')]] as [titre, ceux] (titre)}
      {#if ceux.length}
        <h3 class="mt-4 font-medium">{titre}</h3>
        <ul class="mt-2 grid grid-cols-2 gap-3 lg:grid-cols-4" aria-label={titre}>
          {#each ceux as h (h.id)}
            <li><Button variant="outline" class="h-auto w-full flex-col items-stretch gap-2 rounded-xl p-2 text-left font-normal whitespace-normal aria-pressed:border-primary aria-pressed:bg-primary/10" aria-pressed={h.id === choisi} disabled={!!occupe} onclick={() => prendre(h)} data-habillage={h.id || 'coeurs'}>
              <ApercuHabillage habillage={h} />
              <span class="text-secondaire">{h.nom}{#if h.essai}<span class="text-petit text-muted-foreground">, à l'essai</span>{/if}</span>
            </Button></li>
          {/each}
        </ul>
      {/if}
    {/each}
    <ModesHabillage {lieux} {tous} {choisi} occupe={!!occupe} onprendre={prendre} />
    <p class="mt-3 text-petit text-muted-foreground">Une vidéo de l'ouverture déjà tournée est à refaire si tu changes. Pour en ajouter un avec une IA : Réglages › Habillages de la télé.</p>
  {/if}
  {#if erreur}<p class="mt-2 text-secondaire" role="alert">{erreur}</p>{/if}
</section>
