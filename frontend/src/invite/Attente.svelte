<script>
  // 1.59.1 (demande du propriétaire du 28/12/2026) : le lien ouvert avant le début de la soirée montre l'écran d'attente de la télé, et rien
  // d'autre : le « 12 » parmi les cœurs, et un mot pour patienter. La page s'ouvre toute seule quand la soirée commence (Invite.svelte relit).
  import Logo from '$lib/Logo.svelte'
  import Trame from '$lib/Trame.svelte'
</script>

<div class="fixed inset-0 z-40 overflow-hidden bg-[var(--e-nuit,#0b0a09)]" data-pas-commencee>
  <!-- le décor est dessiné en 16/9 : sur un téléphone debout, il dépasse des deux côtés au lieu d'être écrasé -->
  <div class="scene">
    <Trame nom="attente" cle="veille" />
    <div class="relative max-w-[86vw] text-center" role="status">
      <p data-trou class="flex justify-center" style="font-size: clamp(7rem, 26vh, 14rem); line-height: 1"><Logo sobre net /></p>
      <p data-trou class="mt-8 text-titre font-light">La soirée n'est pas encore commencée</p>
      <p data-trou class="mt-2 text-intertitre">Un peu de patience…</p>
    </div>
  </div>
</div>

<style>
  .scene { position: absolute; top: 0; left: 50%; display: grid; width: max(100vw, 177.78dvh); height: 100%; place-items: center; transform: translateX(-50%); }
</style>
