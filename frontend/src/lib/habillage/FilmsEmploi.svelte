<script>
  // 1.84 (demande du propriétaire du 02/01/2027) : les films du mode d'emploi se déposent tous ensemble. Chacun dit dans son étiquette son
  // émission et son décor ; l'appli y pose d'avance l'écran de note des téléphones et le « 12 » de la soirée (app/assemblage.py).
  import { Button } from '../components/ui/button/index.js'
  import BoutonFichier from './BoutonFichier.svelte'
  import { annoncer, ranger } from './deposer.js'
  let { telephones, onchange = () => {} } = $props()
  const EMISSIONS = [['demi1', 'Demi 1'], ['demi2', 'Demi 2'], ['finale', 'Finale'], ['repli', 'Repli']]
  let liste = $state([]), occupe = $state(false)
  const deja = $derived(liste.filter((x) => x.etat === 'demande'))

  async function choisir(fichiers) {
    if (occupe) return
    occupe = true
    liste = fichiers.map((fichier) => ({ fichier, nom: fichier.name, dit: '', etat: 'attend', part: 0 }))
    const places = new Set()
    for (const x of liste) {
      try {
        const r = await annoncer(x.fichier)
        if (places.has(r.nom)) throw new Error('Deux fichiers pour la même place : celui-ci est laissé.')
        places.add(r.nom)
        x.dit = r.dit; x.etat = r.deja ? 'demande' : 'pret'
      } catch (e) { x.dit = e.message; x.etat = 'refus' }
    }
    await envoyer()
  }
  async function envoyer() {
    occupe = true
    for (const x of liste.filter((y) => y.etat === 'pret')) {
      x.etat = 'envoi'
      try { await ranger(x.fichier, (p) => (x.part = p)); x.etat = 'fait' } catch (e) { x.dit = e.message; x.etat = 'refus' }
    }
    occupe = false
    onchange()
  }
  function repondre(oui) { for (const x of deja) x.etat = oui ? 'pret' : 'garde'; if (oui) envoyer() }
  const mot = (x) => ({ attend: 'Lecture…', demande: 'Déjà déposé', pret: 'En attente', envoi: x.part >= 100 ? 'Vérification…' : `Envoi… ${x.part} %`, fait: 'Déposé', garde: "L'ancien reste", refus: 'Refusé' })[x.etat]
</script>

<section class="mt-6 grid gap-3 rounded-2xl border bg-card p-4" aria-labelledby="films-emploi" data-films-emploi>
  <div class="flex flex-wrap items-center gap-3">
    <div class="min-w-0 flex-1 basis-64">
      <h2 id="films-emploi" class="font-semibold">Les films du mode d'emploi</h2>
      <p class="text-secondaire text-muted-foreground">Dépose-les tous d'un coup : chacun trouve sa place. L'écran du téléphone et le 12 de la ville s'ajoutent tout seuls, avant la soirée.</p>
    </div>
    <BoutonFichier plusieurs nom="Déposer des films" aide="Déposer des films du mode d'emploi" accept=".mp4,video/mp4" {occupe} onfichier={choisir} data-deposer-films />
  </div>
  {#if telephones.en_cours}<p class="text-secondaire text-muted-foreground" role="status">Un film se prépare…</p>{/if}
  {#if deja.length && !occupe}
    <div class="flex flex-wrap items-center gap-2 rounded-lg border p-3" role="group" aria-label="Confirmer le remplacement" data-films-deja>
      <p class="min-w-0 flex-1 basis-48 text-secondaire">{deja.length > 1 ? `${deja.length} fichiers sont déjà là. Les nouveaux prennent leur place ?` : 'Un fichier est déjà là. Le nouveau prend sa place ?'}</p>
      <Button onclick={() => repondre(true)}>Remplacer</Button><Button variant="outline" onclick={() => repondre(false)}>Garder {deja.length > 1 ? 'les anciens' : "l'ancien"}</Button>
    </div>
  {/if}
  {#if liste.length}
    <ul class="grid gap-1" aria-label="Les fichiers choisis">
      {#each liste as x (x.nom)}
        <li class="flex flex-wrap gap-x-3 text-secondaire" data-film-envoye={x.etat}><span class="min-w-0 flex-1 basis-48 break-words">{x.dit || x.nom}{#if x.etat === 'refus'}<span class="block text-petit text-muted-foreground">{x.nom}</span>{/if}</span>
          <span class={x.etat === 'refus' ? 'text-destructive' : 'text-muted-foreground'}>{mot(x)}</span></li>
      {/each}
    </ul>
  {/if}
  <div class="grid gap-1 border-t pt-3">
    <h3 class="text-secondaire font-medium">L'écran de note dans les films</h3>
    <ul class="grid gap-1">
      {#each telephones.ecrans as t (t.cle)}
        {@const choisi = t.cle === telephones.affichage}
        <li class="flex flex-wrap items-baseline gap-x-3 text-secondaire" data-ecran-note={t.cle}>
          <span class="min-w-0 flex-1 basis-40 {choisi ? 'font-semibold' : ''}">{t.nom}{choisi ? ', celui des téléphones' : ''}</span>
          <span class={choisi && t.la.length < telephones.voulues.length ? 'text-relancer' : 'text-muted-foreground'}>{t.la.length === telephones.voulues.length ? (telephones.voulues.length > 3 ? 'Les trois émissions et le repli' : 'Les trois émissions') : t.la.length ? `Manque : ${EMISSIONS.filter(([c]) => telephones.voulues.includes(c) && !t.la.includes(c)).map(([, n]) => n).join(', ')}` : 'Pas encore déposé'}</span>
        </li>
      {/each}
    </ul>
  </div>
</section>
