// 1.60 : « La Coulée ». Une rivière de métal, un moule de pierre fermé, une fissure de lumière, et la photo dans une plaque d'or ou d'argent.
// Le visage n'est jamais en métal : la chaleur le cache, puis s'éteint.
import { TETE } from './commun.js'
export const decors = ['riviere', 'moule', 'forge']
export const DISQUE = { x: 0.29 * 16 / 9, y: 0.36, r: 0.25 }
export const VERROUS = [6.0]
// la plaque sur la photo du décor (1568 × 887) : le panneau du portrait et le bandeau du rôle
const P = [[471, 111], [741, 106], [738, 477], [462, 479]], B = [[453, 504], [740, 500], [738, 583], [449, 585]]
/** La matrice qui ramène ces quatre coins (haut gauche, haut droit, bas droit, bas gauche) au carré 0–1, en colonnes pour WebGL. */
export function versCarre(coins) {
  const q = coins.map(([x, y]) => [x / 887, y / 887]), A = [], b = [], but = [[0, 0], [1, 0], [1, 1], [0, 1]]
  q.forEach(([x, y], i) => { const [u, w] = but[i]; A.push([x, y, 1, 0, 0, 0, -u * x, -u * y]); b.push(u); A.push([0, 0, 0, x, y, 1, -w * x, -w * y]); b.push(w) })
  for (let i = 0; i < 8; i++) {
    let k = i; for (let j = i + 1; j < 8; j++) if (Math.abs(A[j][i]) > Math.abs(A[k][i])) k = j
    ;[A[i], A[k]] = [A[k], A[i]]; [b[i], b[k]] = [b[k], b[i]]
    for (let j = 0; j < 8; j++) if (j !== i) { const f = A[j][i] / A[i][i]; for (let n = i; n < 8; n++) A[j][n] -= f * A[i][n]; b[j] -= f * b[i] }
  }
  const h = b.map((x, i) => x / A[i][i]); return [h[0], h[3], h[6], h[1], h[4], h[7], h[2], h[5], 1]
}
export const matrices = { panneau: versCarre(P), bandeau: versCarre(B) }
export const fragment = TETE + `
uniform sampler2D riviere, moule, forge, role; uniform mat3 panneau, bandeau;
vec3 chaud(float x){ return (x < .4 ? mix(vec3(.05, .012, .004), vec3(.72, .13, .015), x / .4) : x < .75 ? mix(vec3(.72, .13, .015), vec3(.98, .50, .08), (x - .4) / .35) : mix(vec3(.98, .50, .08), vec3(1., .80, .42), (x - .75) / .25)); }
vec3 coule(sampler2D s, vec2 p, vec2 vers, float vite){                       // deux temps de la même image, fondus : le métal avance sans couture
  float a = fract(t * .55), b = fract(t * .55 + .5); vec2 g = (vec2(br(p * 9. + t * .3), br(p * 9. + 40. - t * .3)) - .5) * .012;
  return mix(decor(s, p - vers * vite * (a - .5) + g), decor(s, p - vers * vite * (b - .5) + g), abs(a * 2. - 1.));
}
vec3 fond(vec2 e, vec2 mil){                                                 // la forge, moule ouvert
  float av = d(5.8, 8.2, t), z = mix(1.62, 1.2, av) * (1. + .010 * max(t - R, 0.));
  vec2 vise = mix(vec2(.680, .41), vec2(.681 - (.29 * 1.77778 - .88889) / 1.2, .4167), av), p = vise + (e - mil) / z;
  p.y = max(p.y, .003); p.x = clamp(p.x, .003, L - .003);
  vec3 c = decor(forge, p); float sol = d(.70, .78, p.y), braise = d(.45, .8, c.r) * d(.12, .35, c.r - c.b);
  if (sol > 0.) { vec3 k = coule(forge, p, vec2((p.x - .62) * .6, .5), .05); c = mix(c, k, sol * d(.3, .7, max(c.r, k.r))); }
  c *= 1. + braise * .22 * (br(vec2(t * 1.6, p.x * 4.)) - .5);
  vec2 bl = abs(p - vec2(.681, .392)) - vec2(.212, .322); float hors = max(bl.x, bl.y);     // la plaque, son cadre compris
  c = argent(c, (1. - jury) * .95 * d(.004, -.004, hors) * (1. - .75 * chaleur));
  vec3 u = panneau * vec3(p, 1.); vec2 w = u.xy / u.z;
  float dans = d(-.004, .004, min(min(w.x, 1. - w.x), min(w.y, 1. - w.y)));
  if (dans > 0.) {
    vec2 ph = vec2((w.x - .5) * .735 + .5, w.y); vec3 A = texture(photoA, ph).rgb, B_ = texture(photoB, ph).rgb, f = m < .5 ? A : B_;
    float n = fb(w * vec2(4., 5.) + graine * 30. + vec2(0., t * .12)), bordp = min(min(w.x, 1. - w.x), min(w.y, 1. - w.y));
    float x = clamp(chaleur * 1.75 - n * .75 - .12 * d(0., .3, .3 - bordp) * (1. - chaleur), 0., 1.);
    vec3 mt = chaud(x * (.60 + .36 * fb(w * 7. - vec2(0., t * .5)))) * .92 + lum(f) * .10 * x;
    vec3 k = mix(f, mt, d(.0, .22, x)); c = mix(c, k, dans);
    c += chaud(.6) * .18 * exp(-bordp / .02) * dans * chaleur;
  }
  u = bandeau * vec3(p, 1.); w = u.xy / u.z;
  if (w.x > 0. && w.x < 1. && w.y > 0. && w.y < 1.) { float l = texture(role, w).a; vec3 mtl = mix(vec3(.80, .90, 1.), vec3(1., .76, .34), jury) * (.62 + .5 * w.y); c = mix(c, mix(mtl, chaud(.8), chaleur), l * d(R - 1., R, t)); }
  return c;
}
void main(){
  vec2 e = vec2(v.x * taille.x / taille.y, 1. - v.y), mil = vec2(.5 * taille.x / taille.y, .5); vec3 c = vec3(0.);
  float A = 1. - d(2.5, 3.1, t), ouvre = d(6., 7.7, t); ouvre = ouvre * ouvre * .95 + .035 * d(6., 6.12, t);
  if (A > 0.) {                                                             // 1. la rivière vient vers nous
    float z = mix(1.2, 1.72, pow(clamp(t / 3.1, 0., 1.), 1.7)); vec2 fuite = vec2(.885, .42 + (graine - .5) * .04), p = fuite + (e - mil) / z; p.y = clamp(p.y, .003, .997);
    c = decor(riviere, p); vec2 vers = p - fuite; vec3 k = coule(riviere, p, vers, .17); float metal = d(.40, .62, max(c.r, k.r)) * d(.40, .46, p.y);
    c = mix(c, k, metal); c *= 1. + metal * .2 * (br(p * vec2(5., 12.) - vec2(0., t * 2.)) - .5);
    c *= .86;
  }
  if (A < 1.) {
    // 2. le moule fermé ; la fente chauffe, s'éteint presque, puis cède
    float zoom = 1.02 + .10 * d(2.8, 6., t) + .02 * d(6., 6.1, t), tr = exp(-7. * max(t - 6., 0.)) * step(6., t) * .008;
    vec2 q = mil + (e - mil + vec2(sin(t * 71.), cos(t * 63.)) * tr) / zoom; float x = q.x / (2. * mil.x), cote = x < .5 ? -1. : 1., f = abs(x - .5) * 2., b = ouvre;
    float dedans = d(b - .002, b + .002, f), pli = clamp((f - b) / max(1. - b * .72, .05), 0., 1.);
    float loin = mix(1. + ouvre * .42, 1., clamp((f - b) / .8, 0., 1.)); vec2 s = vec2(.4975 + cote * pli * .5, .5 + (q.y - .5) / loin);
    vec3 pierre = texture(moule, clamp(s, vec2(.002), vec2(.998))).rgb;
    float seuil = d(2.9, 5.2, t) * (1. - .82 * d(5.25, 5.75, t)), feu = mix(seuil, 1.25, d(6., 6.15, t)) * (1. - .75 * d(7.2, 8.6, t));
    float trait = exp(-pli / .012); pierre = mix(pierre, pierre * .22, trait * .9);
    float palpite = .85 + .3 * br(vec2(q.y * 5., t * 2.2));
    pierre *= .30 + .55 * seuil + 1.5 * feu * exp(-pli / .17); pierre += chaud(.72) * feu * palpite * (exp(-pli / .006) * .95 + exp(-pli / .06) * .26);
    pierre *= mix(1., .55, ouvre) ;
    vec3 der = t > 5.98 ? fond(e, mil) : vec3(0.);
    vec3 k = mix(der, pierre, dedans);
    k += chaud(.66) * .20 * (1. - dedans) * exp(-3. * max(t - 6.2, 0.)) * step(6., t);
    c = mix(k, c, A);
  }
  // les fumées et quelques grosses braises
  float fum = fb(e * vec2(2., 2.6) + vec2(t * .06, t * .16)); c += mix(vec3(.10, .10, .12), vec3(.34, .15, .05), .75) * d(.45, .85, fum) * (.20 + .25 * sin(PI * clamp((t - 2.3) / 1.2, 0., 1.)));
  for (int i = 0; i < 12; i++) { float k = float(i), g = hz(vec2(k, graine * 77.)), h = fract(g + t * (.05 + .05 * hz(vec2(k, 3.)))); vec2 b = vec2((hz(vec2(k, 9.)) + .04 * sin(t * .9 + k)) * 1.5, 1.05 - h * 1.15); float n = length(e - b) / (.0035 + .004 * g); c += chaud(.78) * exp(-n * n) * .8 * sin(PI * h); }
  vec2 ecran = vec2(v.x, 1. - v.y); vec2 pl = abs(ecran - vec2(.29, .37)) - vec2(.095, .245); float net = d(.012, -.004, max(pl.x, pl.y)) * d(R - .4, R, t);
  c = mix(cadre(c, ecran), c, net);
  c *= d(0., .45, t);
  o = vec4(c, 1.);
}`
