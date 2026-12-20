interface SectionVignetteProps {
  sectionClass: string;
}

export function SectionVignette({ sectionClass }: SectionVignetteProps) {
  const isPedestrian = sectionClass === 'pedestrian-exposed';

  if (isPedestrian) {
    return (
      <svg
        width="44"
        height="44"
        viewBox="0 0 44 44"
        aria-hidden="true"
        xmlns="http://www.w3.org/2000/svg"
      >
        <rect x="1" y="1" width="42" height="42" rx="9" fill="#FBEAE6" stroke="#ECC0B5" />
        <path d="M10 22 L22 13 L34 22" fill="none" stroke="#D96B52" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" />
        <rect x="14" y="21" width="16" height="11" fill="#FAF6EE" stroke="#222625" strokeWidth="1.5" />
        <rect x="20" y="25" width="4" height="7" fill="#1E4D3B" />
        <circle cx="10" cy="31" r="2" fill="#222625" />
        <line x1="10" y1="33" x2="10" y2="38" stroke="#222625" strokeWidth="1.6" />
      </svg>
    );
  }

  return (
    <svg
      width="44"
      height="44"
      viewBox="0 0 44 44"
      aria-hidden="true"
      xmlns="http://www.w3.org/2000/svg"
    >
      <rect x="1" y="1" width="42" height="42" rx="9" fill="#FDF3CF" stroke="#EAD282" />
      <path d="M22 9 L22 35 M10 22 L34 22" stroke="#222625" strokeWidth="4.5" strokeLinecap="round" />
      <path d="M22 9 L22 35 M10 22 L34 22" stroke="#FAF6EE" strokeWidth="1.2" strokeDasharray="3 3" />
    </svg>
  );
}
