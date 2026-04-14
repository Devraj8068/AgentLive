interface AgentLiveLogoProps {
  className?: string;
}

export default function AgentLiveLogo({ className }: AgentLiveLogoProps) {
  return (
    <svg
      viewBox="0 0 96 96"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      aria-hidden="true"
    >
      <defs>
        <linearGradient id="agentlive-bg" x1="8" y1="10" x2="84" y2="88" gradientUnits="userSpaceOnUse">
          <stop stopColor="#0F172A" />
          <stop offset="1" stopColor="#111827" />
        </linearGradient>
        <linearGradient id="agentlive-a1" x1="18" y1="76" x2="48" y2="16" gradientUnits="userSpaceOnUse">
          <stop stopColor="#1D4ED8" />
          <stop offset="0.5" stopColor="#2563EB" />
          <stop offset="1" stopColor="#22D3EE" />
        </linearGradient>
        <linearGradient id="agentlive-a2" x1="48" y1="16" x2="78" y2="76" gradientUnits="userSpaceOnUse">
          <stop stopColor="#67E8F9" />
          <stop offset="0.55" stopColor="#22D3EE" />
          <stop offset="1" stopColor="#38BDF8" />
        </linearGradient>
        <linearGradient id="agentlive-a3" x1="30" y1="58" x2="64" y2="44" gradientUnits="userSpaceOnUse">
          <stop stopColor="#3B82F6" />
          <stop offset="1" stopColor="#A78BFA" />
        </linearGradient>
        <filter id="agentlive-glow" x="0" y="0" width="96" height="96" filterUnits="userSpaceOnUse" colorInterpolationFilters="sRGB">
          <feGaussianBlur stdDeviation="6" result="blur" />
          <feMerge>
            <feMergeNode in="blur" />
            <feMergeNode in="SourceGraphic" />
          </feMerge>
        </filter>
      </defs>
      <rect x="4" y="4" width="88" height="88" rx="24" fill="url(#agentlive-bg)" />
      <g filter="url(#agentlive-glow)">
        <path d="M18 76L46 16L58 16L34 76H18Z" fill="url(#agentlive-a1)" />
        <path d="M58 16L78 76H62L46 40L50 30L58 16Z" fill="url(#agentlive-a2)" />
        <path d="M34 76L40 62H61L66 76H34Z" fill="url(#agentlive-a3)" />
        <path d="M46 40L53.5 55H39L46 40Z" fill="#0F172A" fillOpacity="0.88" />
        <path d="M18 76L46 16L58 16L78 76H66L61 62H40L34 76H18Z" stroke="rgba(255,255,255,0.28)" strokeWidth="1.5" />
      </g>
      <g>
        <rect x="24" y="72" width="48" height="12" rx="6" fill="white" fillOpacity="0.98" />
        <circle cx="32" cy="78" r="2.6" fill="#FF5F57" />
        <circle cx="42" cy="78" r="2.6" fill="#FEBC2E" />
        <circle cx="52" cy="78" r="2.6" fill="#28C840" />
        <circle cx="62" cy="78" r="2.6" fill="#0EA5E9" />
      </g>
    </svg>
  );
}