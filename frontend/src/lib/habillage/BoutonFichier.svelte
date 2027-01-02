<script>
  // 1.82 : un bouton qui choisit un fichier. `part` : null, ou la part envoyée (0 à 100).
  // 1.84 : `remplace` : ce que le fichier écraserait ; il est alors demandé avant l'envoi. `plusieurs` : onfichier reçoit la liste.
  import { Button } from '../components/ui/button/index.js'
  let { nom, aide, accept, part = null, occupe = false, plein = false, remplace = '', plusieurs = false, onfichier, ...reste } = $props()
  let attend = $state.raw(null)
  function choisi(e) {
    const f = plusieurs ? [...(e.currentTarget.files ?? [])] : e.currentTarget.files?.[0]
    e.currentTarget.value = ''
    if (!f || f.length === 0) return
    if (remplace) attend = f; else onfichier(f)
  }
  function confirmer() { const f = attend; attend = null; onfichier(f) }
</script>

{#if attend}
  <div class="flex basis-full flex-wrap items-center gap-2 rounded-lg border p-2" role="group" aria-label="Confirmer le remplacement" data-confirmer>
    <p class="min-w-0 flex-1 basis-48 text-secondaire break-words">« {attend.name} » prend la place de « {remplace} », qui est effacé du NAS.</p>
    <Button onclick={confirmer}>Remplacer</Button><Button variant="outline" onclick={() => (attend = null)}>Garder</Button>
  </div>
{:else}
  <label class="deposer" class:occupe class:plein>
    <input type="file" class="sr-only" {accept} multiple={plusieurs} disabled={occupe} aria-label={aide} onchange={choisi} {...reste} />
    <span>{part === null ? nom : part >= 100 ? 'Vérification…' : `Envoi… ${part} %`}</span>
  </label>
{/if}

<style>
  .deposer { display: inline-flex; min-height: var(--hauteur-bouton); align-items: center; justify-content: center; border: 1px solid var(--primary); border-radius: 0.5rem; padding: 0 0.9rem; font-size: var(--text-secondaire); white-space: nowrap; cursor: pointer; }
  .deposer:focus-within { outline: 3px solid color-mix(in oklab, var(--primary) 55%, transparent); outline-offset: 2px; }
  .plein { border-color: var(--relancer); background: var(--relancer); color: var(--relancer-foreground); font-weight: 600; }
  .occupe { opacity: 0.6; }
</style>
