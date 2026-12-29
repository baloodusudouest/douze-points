// 1.61 : le son des arrivées en grand spectacle, fabriqué par le navigateur (aucun fichier, aucun droit), dans la tonalité de l'appli
// (ré). Il passe par le volume et le « muet » des Réglages. Tout est programmé d'avance sur l'horloge audio, d'après temps.js.
import * as sons from '../sons.js'
import { finDe, PAR_INVITE, REVELE } from './temps.js'
import { VERROUS } from './coffre.js'

const RE = 293.66, f = (d) => RE * 2 ** (d / 12)

/** Lance le son d'une arrivée ; rend de quoi l'arrêter. */
export function jouer(genre, n = 1, { force = false } = {}) {
  const e = sons.etat(), c = sons.contexte(), rien = () => {}
  if (!c || c.state !== 'running' || (!force && (!e.actifs || e.muet))) return rien
  try {
    const t0 = c.currentTime + 0.05, R = REVELE[genre], bus = c.createGain(), lim = c.createDynamicsCompressor()
    bus.gain.value = 0.9 * (force ? e.volume : 1); lim.threshold.value = -9; lim.ratio.value = 12
    bus.connect(lim).connect(force ? c.destination : sons.sortieGenerale())
    const bruit = c.createBuffer(1, c.sampleRate * 2, c.sampleRate), d = bruit.getChannelData(0)
    for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1
    const env = (a, m, z, v) => { const g = c.createGain(); g.gain.setValueAtTime(0.0001, t0 + a); g.gain.exponentialRampToValueAtTime(v, t0 + m); g.gain.exponentialRampToValueAtTime(0.0001, t0 + z); g.connect(bus); return g }
    const note = (a, fr, duree, v, { type = 'sine', attaque = 0.01, vers = null } = {}) => {
      const o = c.createOscillator(); o.type = type; o.frequency.setValueAtTime(fr, t0 + a)
      if (vers) o.frequency.exponentialRampToValueAtTime(vers, t0 + a + duree)
      o.connect(env(a, a + attaque, a + duree, v)); o.start(t0 + a); o.stop(t0 + a + duree + 0.05)
    }
    const souffle = (a, duree, de, vers, v, { q = 0.8, type = 'bandpass', pointe = 0.6 } = {}) => {
      const s = c.createBufferSource(), k = c.createBiquadFilter(); s.buffer = bruit; s.loop = true; k.type = type; k.Q.value = q
      k.frequency.setValueAtTime(de, t0 + a); k.frequency.exponentialRampToValueAtTime(vers, t0 + a + duree)
      s.connect(k).connect(env(a, a + duree * pointe, a + duree, v)); s.start(t0 + a); s.stop(t0 + a + duree + 0.05)
    }
    const choc = (a, v) => { note(a, 130, 0.5, v, { vers: 44, attaque: 0.004 }); for (const [x, y] of [[523, 0.10], [811, 0.07], [1307, 0.05], [2093, 0.03]]) note(a, x, 0.5 + 0.5 * v, y * v * 1.6, { type: 'triangle', attaque: 0.002 }); souffle(a, 0.09, 3200, 900, 0.35 * v, { pointe: 0.05 }) }
    const accord = (a, v = 1, duree = 3.4) => { for (const x of [-24, -12, 0, 4, 7, 12, 16]) note(a, f(x), duree, (x < -6 ? 0.20 : 0.075) * v, { type: x < 0 ? 'sine' : 'triangle', attaque: 0.03 }) }
    if (genre === 'coffre') {
      note(0.1, f(-31), 7.1, 0.16, { type: 'triangle', attaque: 2, vers: f(-24) }); souffle(0.1, 6.6, 180, 620, 0.10, { pointe: 0.8 })
      for (let i = 0, a = 0.3; a < 6.3; i++, a += 0.10 + 0.012 * i) souffle(a, 0.03, 4200, 2600, 0.10, { q: 5, pointe: 0.1 })       // les crans, de plus en plus lents
      VERROUS.slice(0, 5).forEach((v, i) => choc(v, 0.45 + i * 0.06))
      souffle(7.2, 0.38, 500, 5200, 0.16, { pointe: 0.95 }); choc(R, 1.15)
    } else {
      souffle(0.05, 3.2, 120, 420, 0.34, { type: 'lowpass', pointe: 0.5 }); note(0.1, f(-29), 5.4, 0.18, { attaque: 1.6 })
      for (let i = 0; i < 22; i++) souffle(0.4 + Math.random() * 4.6, 0.04, 2500 + Math.random() * 3000, 1200, 0.07 + Math.random() * 0.06, { q: 3, pointe: 0.1 })
      souffle(3.2, 2.3, 200, 2400, 0.12, { pointe: 0.85 })
      choc(6, 0.8); souffle(6, 1.7, 1400, 90, 0.42, { type: 'lowpass', pointe: 0.08 }); note(6.02, 60, 1.9, 0.34, { vers: 34, attaque: 0.02 })      // la pierre cède, après le silence
      for (const [x, v] of [[1, 0.30], [2.0, 0.12], [2.76, 0.09], [5.4, 0.04]]) note(R - 0.15, f(-12) * x, 4.2, v, { attaque: 0.004 })              // une cloche
    }
    accord(R)
    for (let i = 1; i < n; i++) { const a = R + i * PAR_INVITE; souffle(a - 0.85, 0.85, 300, 3600, 0.14, { pointe: 0.9 }); choc(a, 0.7); accord(a, 0.8, 2.6) }
    souffle(finDe(genre, n), 1.2, 600, 4200, 0.13)
    return () => { bus.gain.setTargetAtTime(0.0001, c.currentTime, 0.12); setTimeout(() => bus.disconnect(), 900) }
  } catch { return rien }                     // un navigateur sans l'un de ces outils : l'arrivée se joue sans son
}
