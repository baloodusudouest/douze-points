// Les couleurs d'un pays, en trois bandes (celles de son drapeau, éclaircies pour se lire sur la nuit), et celles des invités.
const B = '#FFFFFF', N = '#05060d'
export const BANDES = {
  al: ['#E0342F', N, '#E0342F'], ad: ['#2F4FB0', '#FFD91F', '#DC2B45'], am: ['#DC2B35', '#2F55B5', '#F6A92E'], au: ['#2B4AA8', B, '#DC2F3C'], at: ['#E0343E', B, '#E0343E'], az: ['#2FA5D8', '#E5303C', '#3FA65A'],
  by: ['#D2303A', '#2F9A52', '#D2303A'], be: [N, '#FFDA3C', '#EF3340'], ba: ['#2F4FB0', '#FFD02E', '#2F4FB0'], bg: [B, '#1F9A6A', '#D93A2E'], hr: ['#EC3B3B', B, '#2F4FB0'], cy: [B, '#E08A2E', '#5B7A3E'],
  cz: [B, '#2A5CA8', '#DB2C32'], dk: ['#D3233A', B, '#D3233A'], ee: ['#2F7FD0', N, B], fi: [B, '#2A5DB0', B], fr: ['#2A4BC8', B, '#EF4135'], ge: [B, '#E5302B', B], de: [N, '#E0342F', '#FFCE2E'], gr: ['#2C78C9', B, '#2C78C9'],
  hu: ['#D23A46', B, '#4A9A68'], is: ['#2456B0', B, '#DC2F3C'], ie: ['#1FA065', B, '#FF8B3E'], il: [B, '#2F62C8', B], it: ['#0B9A55', B, '#E0342F'], kz: ['#2FB3C8', '#FFD43A', '#2FB3C8'], lv: ['#A83244', B, '#A83244'],
  li: ['#2F4FB0', '#FFD43A', '#D9303C'], lt: ['#FDC22E', '#1B8450', '#CC3A40'], lu: ['#EA3A46', B, '#3AAEE0'], mt: [B, '#D42B40', B], md: ['#2F5CB8', '#FFD43A', '#D2303C'], mc: ['#DC2B40', B, '#DC2B40'], me: ['#D2303A', '#E0B43C', '#D2303A'],
  ma: ['#D2303A', '#1F8A50', '#D2303A'], nl: ['#C8323C', B, '#3563B8'], mk: ['#DC2B2F', '#FFE03A', '#DC2B2F'], no: ['#D92B3A', B, '#3556B0'], pl: [B, B, '#DC2F4A'], pt: ['#12864B', '#FFD02E', '#E5302B'], ro: ['#2F50B0', '#FFD43A', '#D2303A'],
  ru: [B, '#2F58B8', '#DC3530'], sm: [B, '#6FBCE8', B], rs: ['#CC3A44', '#2F4F98', B], sk: [B, '#2A5CB0', '#E5303A'], si: [B, '#2F5CC0', '#E5303A'], es: ['#E03A2E', '#FFC61E', '#E03A2E'], se: ['#1F6FC0', '#FFCF2E', '#1F6FC0'],
  ch: ['#E5302B', B, '#E5302B'], tr: ['#E03038', B, '#E03038'], ua: ['#2B77DB', '#FFD91F', '#2B77DB'], gb: ['#2F55B5', B, '#D9304A'], xk: ['#3058B8', '#E0B43C', '#3058B8'],
}
const hexa = (c) => { const m = /(\d+)\D+(\d+)\D+(\d+)/.exec(c); return m ? '#' + m.slice(1, 4).map((v) => (+v).toString(16).padStart(2, '0')).join('') : c }
/** Un drapeau que l'on ne connaît pas : ses deux couleurs franches, lues dans son image (`teintes`). */
export const bandes = (code, teintes) => { const connu = BANDES[String(code ?? '').toLowerCase()]; if (connu) return connu; const [a, b] = (teintes?.[code] ?? ['#E5559F', B]).map(hexa); return [a, b, a] }

/** Seize rivières, seize couleurs ; un dix-septième invité reprend la première. */
export const INVITES = ['#F4623A', '#FF9F45', '#D8455A', '#FFD15C', '#3FB6A8', '#3D86E8', '#9BE0CF', '#B98CF0', '#FF8CB8', '#7FD46B', '#6FC8F0', '#C9E265', '#E58CF0', '#4FA38A', '#FFB8A0', '#8A9BFF']
