// 1.60 : ce que les deux scènes partagent. `L` : largeur d'une photo de décor quand sa hauteur vaut 1 (1920 × 1086).
export const L = 1920 / 1086
export const TETE = `#version 300 es
precision highp float;
in vec2 v; out vec4 o;
uniform float t, R, jury, m, graine, chaleur, fin;
uniform vec2 taille;
uniform sampler2D photoA, photoB;
const float L = ${L.toFixed(6)}, PI = 3.14159265;
float hz(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float br(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(hz(i), hz(i+vec2(1,0)), f.x), mix(hz(i+vec2(0,1)), hz(i+vec2(1,1)), f.x), f.y); }
float fb(vec2 p){ float s = 0., a = .5; for (int i = 0; i < 4; i++) { s += a * br(p); p = p * 2.03 + 7.1; a *= .5; } return s; }
mat2 tourne(float a){ float c = cos(a), s = sin(a); return mat2(c, s, -s, c); }
float lum(vec3 c){ return dot(c, vec3(.3, .59, .11)); }
float d(float a, float b, float x){ return smoothstep(a, b, x); }
vec3 decor(sampler2D s, vec2 p){ return texture(s, clamp(vec2(p.x / L, p.y), vec2(.002), vec2(.998))).rgb; }
/* le même métal, en argent : la lumière chaude devient froide */
vec3 argent(vec3 c, float k){ return mix(c, vec3(.80, .92, 1.12) * pow(lum(c), .92) * 1.12, k); }
/* le bord de l'image s'éteint, et le coin du QR code reste calme */
vec3 cadre(vec3 c, vec2 q){ vec2 e = (q - vec2(.42, .46)) * vec2(1.05, 1.25); c *= 1. - .62 * d(.32, 1.05, dot(e, e) * 1.7); return c * (1. - .7 * d(.0, 1., 1. - length((q - 1.) / vec2(.33, .46)))); }
`
