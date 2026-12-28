// Outils communs : aléa stable, courbes, couleurs. Rien ici ne décide d'une mise en scène.
import * as THREE from 'three';
export const TAU = Math.PI * 2, PI = Math.PI, { sin, cos, abs, min, max, floor, sqrt, pow, hypot, atan2 } = Math;
export const cl = (x, a = 0, b = 1) => x < a ? a : x > b ? b : x;
export const mix = (a, b, p) => a + (b - a) * p;
export const pas = (x, a, b) => { const p = cl((x - a) / (b - a)); return p * p * (3 - 2 * p); };
export const sortie = p => 1 - pow(1 - cl(p), 3);
export const rebond = p => { p = cl(p); return 1 + 2.7 * pow(p - 1, 3) + 1.7 * pow(p - 1, 2); };
export const NMAX = 5200;
const table = g => { let s = g; const t = new Float32Array(NMAX); for (let i = 0; i < NMAX; i++) { s = (s * 1664525 + 1013904223) >>> 0; t[i] = s / 4294967296; } return t; };
export const R1 = table(11), R2 = table(222), R3 = table(3333), R4 = table(44444);
const _c = new THREE.Color();
export const rvb = c => { _c.set(c); return [_c.r, _c.g, _c.b]; };
export const bruit = (x, y = 0, z = 0) => sin(x * 1.7 + y * 2.3 + z) * .5 + sin(x * 3.1 - y * 1.9 + z * 1.7) * .3 + sin(x * 5.3 + y * 4.1 - z * 2.3) * .2;
export { THREE };
