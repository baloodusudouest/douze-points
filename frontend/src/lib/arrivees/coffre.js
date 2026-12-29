// 1.60 : « Le Coffre ». La photo est découpée dans les anneaux d'une porte de coffre ; ils se verrouillent un à un, du centre vers le
// bord ; le dernier dépasse, revient, et le visage est entier. La photo n'est que tournée, jamais déformée.
import { TETE } from './commun.js'
export const decors = ['coffre']
/** Où finit la caméra : le centre du disque et son rayon, en parts de la hauteur de l'écran (pour l'envol vers l'accueil). */
export const DISQUE = { x: 0.533, y: 0.47, r: 0.325 * 1.1 }
export const VERROUS = Array.from({ length: 6 }, (_, i) => (i < 5 ? 3.3 + i * 0.62 : 7.6))
export const fragment = TETE + `
uniform sampler2D coffre;
const vec2 C = vec2(.6395, .4769); const float RD = .325; const int N = 6;
float verrou(int i){ return i < 5 ? 3.3 + float(i) * .62 : 7.6; }
float bord(int i){ return i < 0 ? 0. : RD * pow(float(i + 1) / 6., .82); }
float angle(int i){
  float s = mod(float(i), 2.) < .5 ? 1. : -1., T = verrou(i), x = max(T - t, 0.), a;
  if (i == 5) a = t < 6.35 ? .42 + (6.35 - t) * (.75 + .22 * (6.35 - t)) : t < 7.2 ? mix(.42, -.15, d(6.35, 7.2, t)) : mix(-.15, 0., pow(clamp((t - 7.2) / .4, 0., 1.), 3.));
  else a = x * (.62 + .18 * float(i) + .3 * hz(vec2(graine * 91., float(i)))) + .16 * x * x;
  a += t > T ? .035 * exp(-9. * (t - T)) * sin(34. * (t - T)) : 0.;
  return s * a + (mod(float(i), 2.) < .5 ? 1. : -1.) * 2. * PI * d(0., 1., m);
}
vec3 portrait(vec2 q){ vec2 u = q / (2. * RD) + .5; return m < .5 ? texture(photoA, u).rgb : texture(photoB, u).rgb; }
void main(){
  vec2 e = vec2(v.x * taille.x / taille.y, 1. - v.y), mil = vec2(.5 * taille.x / taille.y, .5);
  float rec = d(1.2, 4.6, t), z = exp(mix(log(2.7), log(1.1), rec)) * (1. + .05 * d(6.3, 7.55, t) - .05 * d(7.58, 7.75, t)) * (1. + .012 * max(t - R, 0.));
  vec2 vise = mix(C + vec2(.24, -.13) * tourne(graine * 1.6 - .8), C - (vec2(.533, .47) - vec2(.88889, .5)) / 1.1, rec);
  vec2 p = vise + (tourne((1. - rec) * (graine - .5) * .5) * (e - mil)) / z, q = p - C;
  p.x = clamp(p.x, .004, L - .004);
  float r = length(q), th = atan(q.y, q.x), rev = t - R;
  vec3 feu = mix(vec3(.62, .82, 1.05), vec3(1., .66, .28), jury), c = decor(coffre, p);
  if (r > .327 && r < .366) {                                             // la couronne dentée tourne avec les anneaux
    float a = .5 * angle(5) + .22 * angle(3); vec2 q2 = tourne(a) * q;
    float ici = .8 + .35 * dot(q / r, vec2(.1, .95)), la = .8 + .35 * dot(q2 / r, vec2(.1, .95));
    c = decor(coffre, C + q2) * ici / la;
  }
  c = argent(c, (1. - jury) * .9) * mix(.62, 1., d(.5, 7.7, t));
  float eclat = 0., cl = exp(-1.7 * max(rev, 0.)) * step(0., rev);
  for (int i = 0; i < 5; i++) eclat += exp(-4.2 * max(t - verrou(i), 0.)) * step(verrou(i), t) * .30;
  eclat += cl * .85 + sin(PI * m) * .3;
  // ----- les anneaux : ceux qui tournent sont en avant, et rentrent dans le rang en se verrouillant
  vec2 pente = (e - mil) * .035 + vec2(.006, -.01);
  vec3 anneaux = vec3(0.); float vu = 0., haut = -1.;
  for (int i = 0; i < N; i++) {
    float lk = d(-.12, .06, t - verrou(i)), h = (1. - lk) * (.55 + .45 * mod(float(i), 2.)) + .5 * sin(PI * m) * mod(float(i), 2.);
    vec2 qi = q * (1. - .05 * h) - pente * h; float ri = length(qi), a0 = bord(i - 1), a1 = bord(i);
    if (ri < a0 || ri > a1 || h < haut) continue;
    haut = h; float a = angle(i), ti = atan(qi.y, qi.x); vec3 ph = portrait(tourne(a) * qi);
    float larg = min(ri - a0, a1 - ri); if (i == 0) larg = a1 - ri;
    float flou = clamp(abs(verrou(i) - t) * .3, 0., 1.) * (1. - lk);
    float brosse = .5 + .5 * br(vec2(ri * 900., ti * 3. + float(i) * 7.)), reflet = pow(abs(cos(ti - 1.1 + .35 * float(i) + a * .5)), 14.) + .6 * pow(abs(cos(ti + .9 + a * .3)), 30.);
    vec3 acier = mix(vec3(.30, .35, .42), vec3(.44, .34, .20), jury) * (.55 + .35 * brosse) + feu * reflet * .34;
    vec3 grave = acier * (.42 + .85 * lum(ph) * (1. - .5 * flou));
    grave = mix(acier * .8, grave, .25 + .75 * lk);                       // gravé seulement : le visage se devine, ses couleurs attendent
    vec3 k = mix(grave, ph * .5 + acier * .2, lk * .12);
    float onde = d(0., 1., rev * 3.4 - ri / RD * .7) * (1. - sin(PI * m) * .75);
    k = mix(k, ph, onde);
    float aigu = fwidth(ri) * 1.2, biseau = exp(-larg / .0032), dehors = ri > (a0 + a1) * .5 ? 1. : -1.;
    float lumiere = .5 + .5 * dot(normalize(qi) * dehors, normalize(vec2(-.45, -.9)));
    k = mix(k, acier * (.4 + 1.9 * lumiere * lumiere) + feu * eclat * .5, biseau * (1. - onde));
    k *= 1. - .55 * exp(-max(larg - .003, 0.) / .009) * (1. - onde);
    anneaux = k; vu = min(1., d(0., aigu, larg));
  }
  // la lumière du fond passe dans les fentes
  float fente = 0.; for (int i = 0; i < N; i++) fente += exp(-abs(r - bord(i)) / .0045) * (.35 + .65 * d(-.1, .1, t - verrou(i)));
  float pose = d(.35, .95, rev) * (1. - sin(PI * m));
  if (r < RD + .002) c = mix(feu * (.10 + .55 * eclat + .10 * br(vec2(th * 6., t))), anneaux, max(vu, pose * step(0., haut)));
  c += feu * fente * (.26 + .5 * eclat) * (1. - pose) * d(1., 3., t);
  // les rayons, au rythme des verrous, dans la brume
  float ray = pow(br(vec2(th * 5.5 + 20., t * .35 + graine * 40.)), 2.4) + .5 * pow(br(vec2(th * 13. + 50., t * .5)), 3.);
  float dehors = d(RD - .01, RD + .05, r);
  c += feu * ray * dehors * exp(-(r - RD) * 2.6) * (.10 + .95 * eclat) * (.65 + .6 * fb(e * 3. + vec2(t * .07, 0.)));
  float onde = (r - RD - .02 - rev * .85) / .05; c += feu * exp(-onde * onde) * cl * .12 * dehors;
  c += feu * .05 * fb(e * 2.2 - vec2(t * .05, t * .02)) * (1. - d(0., .02, RD - r));
  vec2 ecran = vec2(v.x, 1. - v.y); float dedans = d(RD + .002, RD - .004, r) * pose;
  c = mix(cadre(c, ecran), c, dedans);
  c *= d(0., .5, t);
  o = vec4(c, 1.);
}`
