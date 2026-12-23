// 1.39 : relire un film de l'ouverture (WebM fabriqué ici par webm-muxer) pour n'en refaire qu'un passage : les images et
// les sons encodés sont repris tels quels, sans les décoder. Lit seulement ce que l'appli écrit (SimpleBlock ou Block,
// sans lacet) ; tout autre fichier lève une erreur, et le film est tourné en entier.

const CONTENEURS = new Set([0x18538067, 0x1654ae6b, 0xae, 0xe0, 0xe1, 0x1f43b675, 0xa0])   // Segment, Tracks, TrackEntry, Video, Audio, Cluster, BlockGroup

/** { video: { codec, largeur, hauteur, images: [{ donnees, cle }] }, son: { prive, blocs: [donnees] } | null } */
export function lireWebm(tampon) {
  const o = new Uint8Array(tampon)
  if (o.length < 4 || o[0] !== 0x1a || o[1] !== 0x45 || o[2] !== 0xdf || o[3] !== 0xa3) throw new Error('Pas un fichier WebM.')
  const entier = (a, n) => { let v = 0; for (let i = 0; i < n; i++) v = v * 256 + o[a + i]; return v }
  function longueur(a) {                                     // entier EBML à longueur variable : [valeur, octets]
    const n = Math.clz32(o[a]) - 23
    if (!(n >= 1 && n <= 8)) throw new Error('WebM illisible.')
    let v = o[a] & ((1 << (8 - n)) - 1), inconnue = v === (1 << (8 - n)) - 1
    for (let i = 1; i < n; i++) { v = v * 256 + o[a + i]; if (o[a + i] !== 0xff) inconnue = false }
    return [inconnue ? Infinity : v, n]
  }
  const pistes = new Map()
  let piste = null
  function bloc(a, fin, simple) {
    const [numero, n] = longueur(a)
    const drapeaux = o[a + n + 2]
    if (drapeaux & 0x06) throw new Error('WebM à lacets : non lu.')
    pistes.get(numero)?.blocs.push({ donnees: o.slice(a + n + 3, fin), cle: simple ? !!(drapeaux & 0x80) : null })
  }
  function lire(a, fin) {
    while (a < fin) {
      const ni = Math.clz32(o[a]) - 23
      if (!(ni >= 1 && ni <= 4)) throw new Error('WebM illisible.')
      const id = entier(a, ni)
      const [taille, nt] = longueur(a + ni)
      const debut = a + ni + nt, bout = Math.min(fin, debut + taille)
      if (Number.isFinite(taille) && debut + taille > fin) throw new Error('WebM coupé.')
      if (id === 0xae) piste = { blocs: [] }
      if (CONTENEURS.has(id)) lire(debut, bout)
      else if (id === 0xa3) bloc(debut, bout, true)
      else if (id === 0xa1) bloc(debut, bout, false)
      else if (piste) {
        if (id === 0xd7) piste.numero = entier(debut, taille)
        else if (id === 0x83) piste.type = entier(debut, taille)
        else if (id === 0x86) piste.codec = new TextDecoder().decode(o.subarray(debut, bout)).replace(/\0+$/, '')
        else if (id === 0x63a2) piste.prive = o.slice(debut, bout)
        else if (id === 0xb0) piste.largeur = entier(debut, taille)
        else if (id === 0xba) piste.hauteur = entier(debut, taille)
      }
      if (id === 0xae) { pistes.set(piste.numero, piste); piste = null }
      a = bout
    }
  }
  lire(0, o.length)
  const v = [...pistes.values()].find((p) => p.type === 1), s = [...pistes.values()].find((p) => p.type === 2)
  if (!v?.blocs.length || v.blocs.some((b) => b.cle === null)) throw new Error('Film sans images lisibles.')
  return { video: { codec: v.codec, largeur: v.largeur, hauteur: v.hauteur, images: v.blocs },
           son: s?.blocs.length ? { codec: s.codec, prive: s.prive, blocs: s.blocs.map((b) => b.donnees) } : null }
}

/** Le passage à refaire, élargi aux images clés du film : [première, après la dernière[, ou null s'il n'y en a pas. */
export function passage(images, debut, fin) {
  let a = Math.min(debut, images.length - 1)
  while (a > 0 && !images[a].cle) a--
  let b = Math.max(fin, a + 1)
  while (b < images.length && !images[b].cle) b++
  return images[a]?.cle && a < fin ? [a, Math.min(b, images.length)] : null
}
