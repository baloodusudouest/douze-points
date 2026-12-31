<script>
  // 1.74 : la chanson, l'artiste et le pays. Rien du résultat de l'année : le serveur ne l'envoie pas. donnees : …/api/paroles/<id>
  import { SERVICES } from '$lib/plus.js'
  let { donnees, pays } = $props()
  const i = $derived(donnees.infos), p = $derived(donnees.pays)
  const maj = (t) => t.charAt(0).toUpperCase() + t.slice(1)
  const nommes = (l, n) => (l.length <= n ? l.join(', ') : `${l.slice(0, n).join(', ')} et ${l.length - n} autre${l.length - n > 1 ? 's' : ''}`)
  const blocs = $derived([
    ['La chanson', [[donnees.langues.length > 1 ? 'Langues' : 'Langue', maj(donnees.langues.join(', '))], ['Écrite par', nommes(i.auteurs ?? [], 6)],
      ['Tempo', [i.tempo ? `${i.tempo} battements par minute` : '', i.tonalite ?? ''].filter(Boolean).join(', ')]]],
    ['Sur scène', [[(i.artistes?.length ?? 0) > 1 ? 'Membres' : 'Vrai nom', nommes(i.artistes ?? [], 8)], ['Chœurs', nommes(i.choeurs ?? [], 6)], ['Danse', nommes(i.danse ?? [], 6)],
      ['Mise en scène', i.scene ?? '']]],
    [`${pays} au concours`, !p?.participations ? [] : [['Avant cette année', `${p.participations} participation${p.participations > 1 ? 's' : ''}`],
      [p.victoires.length > 1 ? 'Victoires' : 'Victoire', p.victoires.join(', ')], ['Meilleur rang', p.meilleur && p.meilleur > 1 ? `${p.meilleur}e en ${p.meilleur_annee}` : '']]],
  ].map(([titre, l]) => [titre, l.filter(([, v]) => v)]).filter(([, l]) => l.length))
</script>

<div class="grid gap-6" data-infos>
  {#each blocs as [titre, lignes] (titre)}
    <section>
      <h3 class="text-intertitre font-semibold">{titre}</h3>
      <dl class="mt-2 grid grid-cols-[7.5rem_minmax(0,1fr)] gap-x-3 gap-y-1.5">
        {#each lignes as [nom, valeur] (nom)}<dt class="text-secondaire text-muted-foreground">{nom}</dt><dd class="wrap-anywhere">{valeur}</dd>{/each}
      </dl>
    </section>
  {/each}
  {#if Object.keys(donnees.ecoute).length}
    <div class="grid gap-2">{#each Object.entries(donnees.ecoute) as [s, lien] (s)}<a class="lien" href={lien} target="_blank" rel="noopener noreferrer">Réécouter sur {SERVICES[s]}</a>{/each}</div>
  {/if}
</div>

<style>
  .lien { display: flex; min-height: 2.9rem; align-items: center; justify-content: center; border-radius: 0.8rem; border: 1px solid var(--primary); font-weight: 600; }
  .lien:focus-visible { outline: 2px solid var(--primary); outline-offset: 2px; }
</style>
