// The V of Veznedar with a small gold dot: one teller, several agents behind it.
export function LogoTile({ size = 40 }: { size?: number }) {
  return (
    <span className="logo-tile" style={{ width: size, height: size, borderRadius: size * 0.3 }}>
      <svg viewBox="0 0 256 256" width={Math.round(size * 0.7)} height={Math.round(size * 0.7)} aria-hidden="true">
        <path fill="currentColor" d="M58 60h40l30 92 30-92h40l-50 136h-40z" />
        <circle cx="196" cy="196" r="18" fill="var(--gold)" />
      </svg>
    </span>
  );
}
