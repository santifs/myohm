/** Myohm wordmark, same geometry as the iOS MyohmLogoShape (1440 × 520 canvas, 38-unit monoline). */
const M = "M60 360V230C60 191.34 91.34 160 130 160C168.66 160 200 191.34 200 230V360M200 230C200 191.34 231.34 160 270 160C308.66 160 340 191.34 340 230V360";
const Y = "M415 160V285C415 326.42 448.58 360 490 360C531.42 360 565 326.42 565 285V160M565 285V470";

export default function Logo({ width = 104, color = "currentColor" }: { width?: number; color?: string }) {
  return (
    <svg width={width} viewBox="41 141 1338 329" role="img" aria-label="Myohm" className="logo">
      <g fill="none" stroke={color} strokeWidth="38" strokeLinejoin="round">
        <path d={M} />
        <path d={Y} />
        <circle cx="710" cy="260" r="100" />
        <path d={Y} transform="rotate(180 710 260)" />
        <path d={M} transform="translate(1020 0)" />
      </g>
    </svg>
  );
}
