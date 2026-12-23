const SPOKES = Array.from({ length: 8 }, (_, index) => index);

/** The iOS activity indicator. */
export function Spinner() {
  return (
    <svg role="img" aria-label="Working" width="20" height="20" viewBox="0 0 20 20" className="spinner">
      {SPOKES.map((spoke) => (
        <rect
          key={spoke}
          x="9"
          y="1"
          width="2"
          height="5.5"
          rx="1"
          fill="currentColor"
          opacity={0.2 + spoke * 0.1}
          transform={`rotate(${spoke * 45} 10 10)`}
        />
      ))}
    </svg>
  );
}
