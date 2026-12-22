// 1.27 (choix du propriétaire du 18/12/2026, maquette « La Terre la nuit — la minute ») : la Terre la nuit, dessinée au temps
// voulu (aucun réseau : la carte embarquée monde.json). Utilisée en direct par CarteGlobe (temps réel) et par le tournage
// du film (image par image).
//   - les pays de la soirée s'allument aux couleurs de leur drapeau, du plus lointain au plus proche de notre pays, la
//     caméra suivant chacun (drapeau, nom et artiste en haut à gauche) ; notre pays s'allume en dernier ;
//   - zoom sur la France, jusqu'à la vue exacte de la carte en ligne (`camFrance`) : la carte prend le relais ;
//   - `complet` (pas de carte en ligne : « Globe jusqu'au bout ») : la caméra cadre toutes les maisons des invités,
//     étoiles et visages chez eux ; les faisceaux filent vers la maison ; tout se mêle et forme le 12 doré.
import { ortho, cameraGlobe, globeDesMaisons, paysDuPlusLoin, rvb, invitesDu, doux } from './ouverture.js'
import { groupe, maison as dessinerMaison } from './dessinPhotos.js'
import { dessinerMelange, dessinerDouze } from './douze12.js'

const lin = (t, a, b) => Math.max(0, Math.min(1, (t - a) / (b - a)))

// un hasard qui se répète (les mêmes étoiles et lumières à chaque image)
function hasard(graine) {
  let s = graine
  return () => { s = (s * 16807) % 2147483647; return (s - 1) / 2147483646 }
}

export function creerSceneGlobe({ donnees, monde, d, camFrance, chez, complet = false, drapeaux = new Map(), portraits = new Map() }) {
  const notre = donnees.notre_pays
  const ordre = paysDuPlusLoin(donnees, monde)
  const centreNotre = monde.pays[notre]?.c ?? chez
  const couleurs = new Map((donnees.pays ?? []).map((p) => [p.code, (p.couleurs ?? []).map(rvb)]))
  if (!couleurs.has(notre)) couleurs.set(notre, ['rgb(0, 85, 164)', 'rgb(255, 255, 255)', 'rgb(239, 65, 53)'])
  const debutDe = new Map(ordre.map((p, i) => [p.code, d.pays.debut + i * d.parPays]))
  debutDe.set(notre, d.france.debut + 400)
  const groupes = donnees.groupes ?? []
  const maisons = groupes.map((gr) => [gr.lieu.lon, gr.lieu.lat])
  const camMaisons = complet ? globeDesMaisons([chez, ...maisons], 1080) : null

  // les lumières des villes : des points semés le long des frontières, un pays chacun
  const lumieres = []
  const h = hasard(3)
  for (const [code, p] of Object.entries(monde.pays)) for (const anneau of p.p ?? []) {
    for (let i = 0; i < anneau.length; i += 3) {
      const [lon, lat] = anneau[i]
      for (let k = 0; k < 2; k++) lumieres.push([lon + (h() - 0.5) * 2.4, lat + (h() - 0.5) * 1.8, code, h()])
    }
  }
  const he = hasard(7)
  const etoiles = Array.from({ length: 260 }, () => [he(), he(), he()])

  const allume = (code, t) => (debutDe.has(code) ? lin(t, debutDe.get(code), debutDe.get(code) + (code === notre ? 1200 : 500)) : 0)

  function fondGlobe(g, cam, L, H, t) {
    const { l0, p0, R } = cam, cx = L / 2, cy = H / 2
    g.fillStyle = '#01020a'
    g.fillRect(0, 0, L, H)
    g.save()
    for (const [x, y, k] of etoiles) {
      g.globalAlpha = 0.25 + 0.5 * k * (0.7 + 0.3 * Math.sin(t / 400 + k * 20))
      g.fillStyle = '#fff'
      g.fillRect(x * L, y * H, (1 + k) * Math.max(0.4, L / 1920), (1 + k) * Math.max(0.4, L / 1920))
    }
    g.restore()
    const at = g.createRadialGradient(cx, cy, R * 0.95, cx, cy, R * 1.12)
    at.addColorStop(0, 'rgba(58, 91, 255, 0.4)'); at.addColorStop(1, 'rgba(58, 91, 255, 0)')
    g.fillStyle = at; g.beginPath(); g.arc(cx, cy, R * 1.12, 0, Math.PI * 2); g.fill()
    const m = g.createRadialGradient(cx - R * 0.3, cy - R * 0.3, R * 0.1, cx, cy, R)
    m.addColorStop(0, '#030915'); m.addColorStop(1, '#050b14')
    g.fillStyle = m; g.beginPath(); g.arc(cx, cy, R, 0, Math.PI * 2); g.fill()
    g.save()
    g.beginPath(); g.arc(cx, cy, Math.min(R, 4 * L), 0, Math.PI * 2); g.clip()
    for (const [code, p] of Object.entries(monde.pays)) {
      g.beginPath()
      let vu = false
      for (const anneau of p.p ?? []) {
        let ouvert = false
        for (const [lon, lat] of anneau) {
          const [x, y, c] = ortho(lon, lat, l0, p0, R, cx, cy)
          if (c < 0) { ouvert = false; continue }
          vu = true
          if (ouvert) g.lineTo(x, y); else { g.moveTo(x, y); ouvert = true }
        }
      }
      if (!vu) continue
      const a = allume(code, t)
      g.fillStyle = a > 0 ? (couleurs.get(code)?.[0] ?? '#e5559f') : '#0a0f18'
      g.globalAlpha = a > 0 ? (code === notre ? 0.22 : 0.12) + 0.2 * a : 1
      g.fill()
      g.globalAlpha = 1
      g.strokeStyle = 'rgba(120, 150, 255, 0.08)'; g.lineWidth = 0.7; g.stroke()
    }
    // les lumières
    g.globalCompositeOperation = 'lighter'
    const taille0 = Math.min(3, R / (H * 4)), kl = Math.max(0.4, L / 1920)
    for (const [lon, lat, code, k] of lumieres) {
      const [x, y, c] = ortho(lon, lat, l0, p0, R, cx, cy)
      if (c < 0 || x < -5 || x > L + 5 || y < -5 || y > H + 5) continue
      const a = allume(code, t), cols = couleurs.get(code)
      g.fillStyle = a > 0 && cols?.length ? cols[Math.floor(k * cols.length)] : '#ffcf7a'
      g.globalAlpha = (a > 0 ? 0.95 : 0.3) * (0.5 + k / 2)
      const s = (1.6 + a * 1.4 + taille0) * kl
      g.fillRect(x, y, s, s)
    }
    g.globalCompositeOperation = 'source-over'
    g.globalAlpha = 1
    // l'ombre du terminateur
    const o = g.createLinearGradient(cx - R, cy - R, cx + R, cy + R)
    o.addColorStop(0, 'rgba(255, 255, 255, 0.05)'); o.addColorStop(1, 'rgba(0, 0, 0, 0.4)')
    g.fillStyle = o; g.fillRect(0, 0, L, H)
    g.restore()
  }

  function etoile(g, x, y, r, couleur) {
    g.save()
    const gr = g.createRadialGradient(x, y, 0, x, y, r * 2.4)
    gr.addColorStop(0, couleur); gr.addColorStop(0.25, couleur); gr.addColorStop(1, 'rgba(255, 255, 255, 0)')
    g.fillStyle = gr
    g.beginPath(); g.arc(x, y, r * 2.4, 0, Math.PI * 2); g.fill()
    g.restore()
  }

  // le pays en cours : drapeau, nom, artiste et rang, en haut à gauche
  function cartouche(g, t, cam, L, H, k) {
    if (t < d.pays.debut || t > d.zoomFrance.debut + 400) return
    let p, rang
    if (t < d.pays.fin && ordre.length) {
      const i = Math.min(ordre.length - 1, Math.floor((t - d.pays.debut) / d.parPays))
      p = ordre[i]; rang = i + 1
    } else {
      p = { code: notre, nom: (donnees.pays ?? []).find((x) => x.code === notre)?.nom ?? 'Chez nous', artiste: 'chez nous', c: centreNotre }
      rang = ordre.length + 1
    }
    const fin = t > d.zoomFrance.debut ? 1 - lin(t, d.zoomFrance.debut, d.zoomFrance.debut + 400) : 1
    const q = ortho(p.c[0], p.c[1], cam.l0, cam.p0, cam.R, L / 2, H / 2)
    if (q[2] > 0) etoile(g, q[0], q[1], 9 * k, '#ffffff')
    g.save()
    g.globalAlpha = fin
    const img = drapeaux.get(p.code)
    if (img) {
      g.shadowColor = 'rgba(0, 0, 0, 0.5)'; g.shadowBlur = 10 * k
      g.drawImage(img, 60 * k, 58 * k, 66 * k, 49.5 * k)
      g.shadowBlur = 0
    }
    g.fillStyle = '#ffffff'
    g.textBaseline = 'alphabetic'; g.textAlign = 'left'
    g.font = `800 ${Math.round(44 * k)}px Inter, system-ui, sans-serif`
    g.fillText(p.nom || p.code, 144 * k, 98 * k)
    if (p.artiste) {
      g.font = `400 ${Math.round(24 * k)}px Inter, system-ui, sans-serif`
      g.fillStyle = '#cfc7bd'
      g.fillText(p.artiste, 144 * k, 130 * k)
    }
    g.font = `600 ${Math.round(18 * k)}px Inter, system-ui, sans-serif`
    g.fillStyle = '#8f87a0'
    g.fillText(`${rang} / ${ordre.length + 1}`, 60 * k, 160 * k)
    g.restore()
  }

  // « Globe jusqu'au bout » : les maisons, les visages, les faisceaux, puis le 12
  function finale(g, t, cam, L, H, k) {
    const cx = L / 2, cy = H / 2
    const p = (lnglat) => ortho(lnglat[0], lnglat[1], cam.l0, cam.p0, cam.R, cx, cy)
    const m = p(chez)
    const fondu12 = lin(t, d.melange.debut, d.melange.debut + 600)
    const apparition = d.maisons.debut + 1500
    // chez nous
    dessinerMaison(g, m[0], m[1], 64 * k, { age: t - d.maisons.debut, lueur: lin(t, d.faisceaux.fin - 800, d.faisceaux.fin), alpha: 1 - fondu12 })
    const vol = (i) => lin(t, d.faisceaux.debut + 1200 + i * 120, d.faisceaux.fin - 600 + i * 60)
    groupes.forEach((gr, i) => {
      const a = lin(t, apparition + i * 250, apparition + i * 250 + 400)
      if (!a) return
      const q = p(maisons[i])
      const f = doux(vol(i))
      // le faisceau vers la maison
      const trace = lin(t, d.faisceaux.debut + i * 120, d.faisceaux.debut + 1200 + i * 120)
      if (trace > 0 && fondu12 < 1) {
        const x = q[0] + (m[0] - q[0]) * trace, y = q[1] + (m[1] - q[1]) * trace
        g.save()
        g.globalCompositeOperation = 'lighter'
        g.globalAlpha = 1 - fondu12
        const dg = g.createLinearGradient(q[0], q[1], x, y)
        dg.addColorStop(0, 'rgba(255, 255, 255, 0)'); dg.addColorStop(1, '#e5559f')
        g.strokeStyle = dg; g.lineWidth = 6 * k; g.lineCap = 'round'
        g.beginPath(); g.moveTo(q[0], q[1]); g.lineTo(x, y); g.stroke()
        g.strokeStyle = 'rgba(255, 255, 255, 0.8)'; g.lineWidth = 2 * k; g.stroke()
        g.restore()
      }
      if (f < 1) etoile(g, q[0], q[1], (6 + 4 * a) * k, '#fff6d6')
      const x = q[0] + (m[0] - q[0]) * f, y = q[1] - 50 * k + (m[1] - q[1]) * f
      groupe(g, invitesDu(gr, donnees), portraits, x, y, (90 - 30 * f) * k,
             { age: t - apparition - i * 250, noms: f < 0.2, alpha: a * (1 - fondu12) })
    })
    // tout se mêle et forme le 12
    if (t >= d.melange.debut) {
      g.save(); g.fillStyle = `rgba(2, 3, 10, ${0.7 * fondu12})`; g.fillRect(0, 0, L, H); g.restore()
      const departs = []
      const codes = [...couleurs.keys()]
      codes.forEach((code, i) => {
        const a = (i / codes.length) * Math.PI * 2
        const cols = couleurs.get(code)
        for (let j = 0; j < 12; j++) departs.push({ x: m[0] + Math.cos(a) * 260 * k + (j % 4) * 6 * k, y: m[1] + Math.sin(a) * 160 * k - Math.floor(j / 4) * 6 * k, couleur: cols[j % cols.length] })
      })
      if (!departs.length) departs.push({ x: m[0], y: m[1], couleur: '#e5559f' })
      dessinerMelange(g, departs, lin(t, d.melange.debut, d.melange.debut + 2400), cx, H * 0.47, 230 * k)
      dessinerDouze(g, cx, H * 0.47, 230 * k, lin(t, d.melange.debut + 2000, d.melange.debut + 2800))
    }
  }

  return {
    duree: complet ? d.duree : d.zoomFrance.fin,
    nombre: ordre.length,
    /** Une image au temps t (ms) dans un canvas de L × H (unités CSS, `rapport` : pixels par unité). */
    dessiner(g, t, L, H, rapport = 1) {
      g.setTransform(rapport, 0, 0, rapport, 0, 0)
      const k = L / 1920
      const cam = cameraGlobe(d, complet ? t : Math.min(t, d.zoomFrance.fin), { ordre: ordre.map((p) => p.c), notre: centreNotre, camFrance,
        camMaisons: camMaisons && { ...camMaisons, R: camMaisons.R * (H / 1080) }, H })
      fondGlobe(g, cam, L, H, t)
      // l'ouverture : la Terre apparaît
      if (t < d.intro.fin) { g.save(); g.fillStyle = `rgba(1, 2, 10, ${1 - lin(t, 0, 1200)})`; g.fillRect(0, 0, L, H); g.restore() }
      cartouche(g, t, cam, L, H, k)
      if (complet && t >= d.maisons.debut) finale(g, t, cam, L, H, k)
    },
  }
}
