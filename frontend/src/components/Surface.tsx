// Projeção oblíqua de uma malha paramétrica. A altura muda de curvatura
// entre as duas bordas, formando os lobos da superfície de sela.
function project(u: number, v: number) {
  const x = 12 + 366 * u + 111 * v
  const near = 177 + 32 * Math.cos(2.65 * Math.PI * (u - 0.14)) - 8 * u
  const far = 89 - 53 * Math.cos(2.32 * Math.PI * (u - 0.03)) - 16 * u
  const bend = 4 * v * (1 - v) * (53 * u - 31 + 12 * Math.sin(Math.PI * u))
  const y = near * (1 - v) + far * v + bend
  return x.toFixed(2) + ',' + y.toFixed(2)
}

function curve(fixed: number, longitudinal: boolean) {
  return Array.from({ length: 73 }, (_, i) =>
    (i ? 'L' : 'M') + (longitudinal ? project(i / 72, fixed) : project(fixed, i / 72))
  ).join(' ')
}

const mesh = [
  ...Array.from({ length: 18 }, (_, i) => curve(i / 17, true)),
  ...Array.from({ length: 32 }, (_, i) => curve(i / 31, false)),
]

export function Surface() {
  return <svg className="surface" viewBox="0 0 525 252" role="img" aria-label="Superfície matemática em forma de sela em uma malha verde com eixos x, y e z">
    <defs>
      <linearGradient id="wire" x1="0" x2="1" y1="0" y2="0" gradientUnits="objectBoundingBox">
        <stop stopColor="#47b597" stopOpacity=".63"/><stop offset=".26" stopColor="#8af9a4"/>
        <stop offset=".52" stopColor="#b2ffb5"/><stop offset=".78" stopColor="#77f3a3"/><stop offset="1" stopColor="#36ab8c" stopOpacity=".67"/>
      </linearGradient>
      <marker id="tip" viewBox="0 0 8 6" refX="7" refY="3" markerWidth="7" markerHeight="6" orient="auto"><path d="M0 0L8 3L0 6Z" fill="#e8f2ee"/></marker>
    </defs>
    <g stroke="#e8f2ee" strokeWidth="1.1" markerEnd="url(#tip)">
      <path d="M251 147V23"/><path d="M251 147H507"/><path d="M251 147L145 223"/>
    </g>
    <g fill="#eff7f3" fontFamily="Georgia, serif" fontStyle="italic" fontSize="17"><text x="258" y="25">z</text><text x="515" y="151">y</text><text x="132" y="233">x</text></g>
    <g fill="none" stroke="url(#wire)" strokeWidth=".8" strokeLinejoin="round">
      {mesh.map((d, i) => <path key={i} d={d}/>)}
    </g>
  </svg>
}
