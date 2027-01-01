<script>
  // 1.82 : un bouton qui choisit un fichier. `part` : null, ou la part envoyée (0 à 100).
  let { nom, aide, accept, part = null, occupe = false, plein = false, onfichier, ...reste } = $props()
  function choisi(e) { const f = e.currentTarget.files?.[0]; e.currentTarget.value = ''; if (f) onfichier(f) }
</script>

<label class="deposer" class:occupe class:plein>
  <input type="file" class="sr-only" {accept} disabled={occupe} aria-label={aide} onchange={choisi} {...reste} />
  <span>{part === null ? nom : part >= 100 ? 'Vérification…' : `Envoi… ${part} %`}</span>
</label>

<style>
  .deposer { display: inline-flex; min-height: var(--hauteur-bouton); align-items: center; justify-content: center; border: 1px solid var(--primary); border-radius: 0.5rem; padding: 0 0.9rem; font-size: var(--text-secondaire); white-space: nowrap; cursor: pointer; }
  .deposer:focus-within { outline: 3px solid color-mix(in oklab, var(--primary) 55%, transparent); outline-offset: 2px; }
  .plein { border-color: var(--relancer); background: var(--relancer); color: var(--relancer-foreground); font-weight: 600; }
  .occupe { opacity: 0.6; }
</style>
