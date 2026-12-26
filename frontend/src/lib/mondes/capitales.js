// 1.51 : la carte de 2021 Rotterdam : la capitale de chaque pays (latitude, longitude) et deux couleurs de son drapeau.
const T = {
  AL: [41.33, 19.82, 'e41e20', '1a1a1a'], AD: [42.51, 1.52, '1a4fb0', 'ffd400'], AM: [40.18, 44.51, 'e0242c', 'f2a800'], AT: [48.21, 16.37, 'e8112d', 'ffffff'], AU: [-35.28, 149.13, '123a9c', 'ffffff'], AZ: [40.41, 49.87, '22aee0', '3f9c35'],
  BA: [43.86, 18.41, '173f9c', 'ffcb00'], BE: [50.85, 4.35, 'ffd90c', 'ef3340'], BG: [42.7, 23.32, '009b74', 'd62612'], BY: [53.9, 27.56, 'd22730', '2f9e41'], CH: [46.95, 7.45, 'e8112d', 'ffffff'], CY: [35.17, 33.36, 'ffffff', 'e08a1e'], CZ: [50.08, 14.44, '1f5aa8', 'd7141a'],
  DE: [52.52, 13.4, 'e0101c', 'ffce00'], DK: [55.68, 12.57, 'd0142c', 'ffffff'], EE: [59.44, 24.75, '3a86d8', '1a1a1a'], ES: [40.42, -3.7, 'c8202f', 'ffc400'], FI: [60.17, 24.94, 'ffffff', '1446a0'], FR: [48.86, 2.35, '1a3fa8', 'ef4135'], GB: [51.51, -0.13, '1c3f94', 'd8152e'], GE: [41.72, 44.79, 'ffffff', 'e8141c'], GR: [37.98, 23.73, '1f6fc0', 'ffffff'],
  HR: [45.81, 15.98, 'e8141c', '21479c'], HU: [47.5, 19.04, 'ce2939', '477050'], IE: [53.35, -6.26, '1b9e5a', 'ff8a3e'], IL: [31.77, 35.21, 'ffffff', '1f5fc8'], IS: [64.15, -21.94, '1a4fb0', 'dc1e35'], IT: [41.9, 12.5, '0a9a4a', 'd2323a'], KZ: [51.17, 71.43, '18b4cc', 'fec50c'], LT: [54.69, 25.28, 'fdb913', '0a7a4a'], LU: [49.61, 6.13, '22a8e0', 'ed2939'], LV: [56.95, 24.11, '9e3039', 'ffffff'],
  MA: [34.02, -6.84, 'c1272d', '0a7a3c'], MC: [43.74, 7.42, 'ce1126', 'ffffff'], MD: [47.01, 28.86, '1a4fb0', 'ffd200'], ME: [42.43, 19.26, 'c8102e', 'd4af3a'], MK: [41.99, 21.43, 'd8202a', 'ffe600'], MT: [35.9, 14.51, 'ffffff', 'cf142b'], NL: [52.37, 4.9, 'e02030', '21468b'], NO: [59.91, 10.75, 'd01c30', '1a3a80'], PL: [52.23, 21.01, 'ffffff', 'dc143c'], PT: [38.72, -9.14, '0a7a3c', 'f01c1c'],
  RO: [44.43, 26.1, '1a45a0', 'fcd116'], RS: [44.79, 20.45, 'c8363c', '1a4078'], RU: [55.76, 37.62, 'ffffff', 'd52b1e'], SE: [59.33, 18.07, '1a6ab0', 'fecc00'], SI: [46.06, 14.51, '1a5cc0', 'ee1c25'], SK: [48.15, 17.11, '1a4ea2', 'ee1c25'], SM: [43.94, 12.45, 'ffffff', '5eb6e4'], TR: [39.93, 32.86, 'e30a17', 'ffffff'], UA: [50.45, 30.52, '1a6ad0', 'ffd700'],
  CA: [45.42, -75.7, 'e8112d', 'ffffff'], US: [38.9, -77.04, '2a3a80', 'c8202f'], BR: [-15.79, -47.88, '0a9a4a', 'ffdf00'], ZA: [-25.75, 28.19, '0a7a4a', 'ffb612'], IN: [28.61, 77.21, 'ff9933', '138808'], CN: [39.9, 116.4, 'de2910', 'ffde00'], JP: [35.68, 139.69, 'ffffff', 'd0002c'], KR: [37.57, 126.98, 'ffffff', '1a47a0'], KH: [11.56, 104.93, '1a2ea0', 'e00025'], LA: [17.98, 102.63, 'ce1126', '1a2868'], TH: [13.76, 100.5, 'a51931', '2d2a4a'], VN: [21.03, 105.85, 'da251d', 'ffff00'],
  MY: [3.14, 101.69, 'cc0001', '1a1a80'], SG: [1.35, 103.82, 'ed2939', 'ffffff'], ID: [-6.21, 106.85, 'e8112d', 'ffffff'], PH: [14.6, 120.98, '1a38a8', 'fcd116'], BD: [23.81, 90.41, '0a6a4e', 'f42a41'], NP: [27.72, 85.32, 'dc143c', '1a3893'], BT: [27.47, 89.64, 'ffcc33', 'ff4e12'], MN: [47.89, 106.91, 'c4272f', '1a5a9a'], TW: [25.03, 121.57, 'fe0000', '1a1a95'],
}
const R = Math.PI / 180, MAISON = [51.92 * R, 4.48 * R], hexa = (c) => [0, 2, 4].map((i) => parseInt(c.slice(i, i + 2), 16))
/** Les pays d'une soirée vus de Rotterdam : le cap (0 au nord, dans le sens des aiguilles), la distance (km), deux couleurs. Des pays trop
 * voisins s'écartent un peu, sans changer d'ordre. Une liste trop courte ou inconnue : les participants de 2021. */
const DEDANS = 'AL AM AT AU AZ BE BG BY CH CY CZ DE DK EE ES FI FR GB GE GR HR IE IL IS IT LT LV MD MK MT NO PL PT RO RS RU SE SI SM UA'.split(' ')
export function vusDeRotterdam(codes = []) {
  const connus = [...new Set(codes)].filter((c) => T[c] && c !== 'NL'), l = (connus.length < 5 ? DEDANS : connus).map((code) => {
    const [la, lo, a, b] = T[code], f = la * R, d = lo * R - MAISON[1], x = Math.sin(d) * Math.cos(f), y = Math.cos(MAISON[0]) * Math.sin(f) - Math.sin(MAISON[0]) * Math.cos(f) * Math.cos(d)
    const km = 6371 * Math.acos(Math.min(1, Math.sin(MAISON[0]) * Math.sin(f) + Math.cos(MAISON[0]) * Math.cos(f) * Math.cos(d)))
    return { code, cap: (Math.atan2(x, y) / R + 360) % 360, km, c: [hexa(a), hexa(b)] }
  }).sort((p, q) => p.cap - q.cap || (p.code < q.code ? -1 : 1))
  const mini = Math.min(7.5, 300 / l.length)
  for (let t = 0; t < 60; t++) l.forEach((p, i) => { const q = l[(i + 1) % l.length], e = q.cap + (i === l.length - 1 ? 360 : 0) - p.cap; if (l.length > 1 && e < mini) { p.cap -= (mini - e) / 2; q.cap += (mini - e) / 2 } })
  return l
}
