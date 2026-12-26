<script>
  // 1.52 (demande du propriétaire du 26/12/2026) : l'habillage de la télé se choisit dans la soirée, au-dessus des images de l'évènement,
  // avec des vignettes. Vraie soirée ou soirée test, jusqu'au dévoilement ; la télé le prend dans la seconde.
  import { onMount } from 'svelte'
  import { api } from './api.js'
  import ApercuHabillage from './ApercuHabillage.svelte'
  import { Button } from './components/ui/button/index.js'
  let { soiree, onchange = async () => {} } = $props()
  let tous = $state.raw([]), ouvert = $state(false), occupe = $state(''), erreur = $state('')
  const choisi = $derived(soiree.habillage?.id ?? '')
  const actuel = $derived(soiree.habillage ? { id: choisi, nom: soiree.habillage.donnees.nom, description: soiree.habillage.donnees.description, donnees: soiree.habillage.donnees } : { id: '', nom: 'Cœurs', description: "La trame de cœurs de l'appli." })
  // ceux de l'hôte d'abord ; l'édition de l'année de la soirée passe devant les autres
  const ranges = $derived([...tous.filter((h) => h.groupe === 'perso'), ...tous.filter((h) => h.groupe === 'coeurs'),
    ...tous.filter((h) => h.id.startsWith(`${soiree.annee}-`)), ...tous.filter((h) => h.groupe !== 'perso' && h.groupe !== 'coeurs' && !h.id.startsWith(`${soiree.annee}-`))])
  onMount(async () => { try { tous = (await api.get('/api/habillages?donnees=1')).habillages } catch (x) { erreur = x.message } })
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
    <ul class="mt-4 grid grid-cols-2 gap-3 lg:grid-cols-4" aria-label="Habillages">
      {#each ranges as h (h.id)}
        <li><Button variant="outline" class="h-auto w-full flex-col items-stretch gap-2 rounded-xl p-2 text-left font-normal whitespace-normal aria-pressed:border-primary aria-pressed:bg-primary/10" aria-pressed={h.id === choisi} disabled={!!occupe} onclick={() => prendre(h)} data-habillage={h.id || 'coeurs'}>
          <ApercuHabillage habillage={h} />
          <span class="text-secondaire">{h.nom}{#if h.essai}<span class="text-petit text-muted-foreground">, à l'essai</span>{/if}</span>
        </Button></li>
      {/each}
    </ul>
    <p class="mt-3 text-petit text-muted-foreground">Une vidéo de l'ouverture déjà tournée est à refaire si tu changes. Pour en ajouter un avec une IA : Réglages › Habillages de la télé.</p>
  {/if}
  {#if erreur}<p class="mt-2 text-secondaire" role="alert">{erreur}</p>{/if}
</section>
