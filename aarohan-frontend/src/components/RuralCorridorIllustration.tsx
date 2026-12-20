export function RuralCorridorIllustration() {
  return (
    <svg
      viewBox="0 0 640 340"
      role="img"
      aria-label="Editorial illustration of an Indian rural highway passing a village school, bus stop, pedestrians, scooter, and school bus"
      xmlns="http://www.w3.org/2000/svg"
    >
      {/* Sky & warm sun */}
      <rect width="640" height="340" fill="#E4F1F8" />
      <circle cx="515" cy="72" r="36" fill="#F7D154" opacity="0.9" />
      <circle cx="515" cy="72" r="50" fill="#F7D154" opacity="0.25" />

      {/* Distant hills / treeline */}
      <path
        d="M0 198 Q95 162 210 185 T430 178 T640 190 L640 240 L0 240 Z"
        fill="#CFE3D7"
      />
      <path
        d="M0 212 Q140 188 280 205 T540 196 L640 204 L640 245 L0 245 Z"
        fill="#A6C8B5"
      />

      {/* Village School & Shop Buildings */}
      {/* School building */}
      <rect x="46" y="148" width="112" height="68" rx="2" fill="#FAF6EE" stroke="#222625" strokeWidth="2" />
      <polygon points="38,150 102,118 166,150" fill="#D96B52" stroke="#222625" strokeWidth="2" strokeLinejoin="round" />
      <rect x="92" y="178" width="20" height="38" fill="#1E4D3B" stroke="#222625" strokeWidth="1.5" />
      <rect x="58" y="166" width="22" height="18" fill="#8EC3DE" stroke="#222625" strokeWidth="1.5" />
      <rect x="124" y="166" width="22" height="18" fill="#8EC3DE" stroke="#222625" strokeWidth="1.5" />
      {/* School flag */}
      <line x1="102" y1="118" x2="102" y2="94" stroke="#222625" strokeWidth="2" />
      <polygon points="102,94 122,100 102,106" fill="#F2B705" stroke="#222625" strokeWidth="1.2" />

      {/* Village shop with awning */}
      <rect x="184" y="166" width="76" height="50" fill="#F2EADB" stroke="#222625" strokeWidth="2" />
      <path d="M180 166 L264 166 L258 180 L186 180 Z" fill="#1E4D3B" stroke="#222625" strokeWidth="1.5" />
      <rect x="196" y="188" width="24" height="28" fill="#D96B52" stroke="#222625" strokeWidth="1.5" />
      <rect x="228" y="188" width="22" height="16" fill="#8EC3DE" stroke="#222625" strokeWidth="1.5" />

      {/* Banyan & Neem Trees */}
      <g>
        <rect x="285" y="174" width="10" height="44" fill="#5C4433" stroke="#222625" strokeWidth="1.5" />
        <circle cx="290" cy="156" r="28" fill="#1E4D3B" stroke="#222625" strokeWidth="2" />
        <circle cx="270" cy="166" r="19" fill="#2B664F" stroke="#222625" strokeWidth="1.8" />
        <circle cx="310" cy="166" r="20" fill="#2B664F" stroke="#222625" strokeWidth="1.8" />
      </g>

      <g>
        <rect x="564" y="168" width="9" height="48" fill="#5C4433" stroke="#222625" strokeWidth="1.5" />
        <circle cx="568" cy="150" r="26" fill="#2B664F" stroke="#222625" strokeWidth="2" />
        <circle cx="549" cy="162" r="17" fill="#1E4D3B" stroke="#222625" strokeWidth="1.8" />
      </g>

      {/* Rural Road Shoulder & Asphalt Stretch */}
      <rect x="0" y="216" width="640" height="24" fill="#E3D4B9" />
      <rect x="0" y="236" width="640" height="72" fill="#2F3534" />
      <rect x="0" y="308" width="640" height="32" fill="#C7B698" />

      {/* Road edge & dashed centreline */}
      <line x1="0" y1="240" x2="640" y2="240" stroke="#FAF6EE" strokeWidth="2" />
      <line x1="0" y1="304" x2="640" y2="304" stroke="#FAF6EE" strokeWidth="2" />
      <line
        x1="12"
        y1="272"
        x2="628"
        y2="272"
        stroke="#F7D154"
        strokeWidth="3"
        strokeDasharray="22 18"
      />

      {/* Zebra crossing near school */}
      <g fill="#FAF6EE" opacity="0.92">
        <rect x="120" y="246" width="22" height="5" rx="1" />
        <rect x="120" y="256" width="22" height="5" rx="1" />
        <rect x="120" y="266" width="22" height="5" rx="1" />
        <rect x="120" y="276" width="22" height="5" rx="1" />
        <rect x="120" y="286" width="22" height="5" rx="1" />
        <rect x="120" y="296" width="22" height="5" rx="1" />
      </g>

      {/* Warning Road Sign (Indian IRC triangular cautionary sign) */}
      <g>
        <line x1="88" y1="236" x2="88" y2="190" stroke="#222625" strokeWidth="3" />
        <polygon
          points="88,160 107,193 69,193"
          fill="#FAF6EE"
          stroke="#D96B52"
          strokeWidth="3.5"
          strokeLinejoin="round"
        />
        {/* Pedestrian icon inside sign */}
        <circle cx="88" cy="176" r="2.2" fill="#222625" />
        <line x1="88" y1="178.5" x2="88" y2="185" stroke="#222625" strokeWidth="1.8" />
        <line x1="88" y1="185" x2="85" y2="190" stroke="#222625" strokeWidth="1.6" />
        <line x1="88" y1="185" x2="91" y2="190" stroke="#222625" strokeWidth="1.6" />
      </g>

      {/* Pedestrians waiting at crossing */}
      <g stroke="#222625" strokeWidth="1.8" strokeLinecap="round">
        {/* Adult */}
        <circle cx="154" cy="212" r="5" fill="#F2EADB" />
        <path d="M148 218 L160 218 L158 234 L150 234 Z" fill="#D96B52" />
        <line x1="151" y1="234" x2="150" y2="243" />
        <line x1="157" y1="234" x2="158" y2="243" />
        {/* Student with backpack */}
        <circle cx="169" cy="219" r="4" fill="#F2EADB" />
        <path d="M164 224 L174 224 L173 236 L165 236 Z" fill="#1E4D3B" />
        <line x1="167" y1="236" x2="166" y2="243" />
        <line x1="171" y1="236" x2="172" y2="243" />
      </g>

      {/* Yellow School Bus */}
      <g transform="translate(332, 206)">
        <rect x="0" y="10" width="136" height="54" rx="8" fill="#F2B705" stroke="#222625" strokeWidth="2.2" />
        <path d="M108 10 L128 10 Q136 10 136 22 L136 36 L108 36 Z" fill="#8EC3DE" stroke="#222625" strokeWidth="1.8" />
        <rect x="12" y="18" width="20" height="16" rx="2" fill="#8EC3DE" stroke="#222625" strokeWidth="1.6" />
        <rect x="38" y="18" width="20" height="16" rx="2" fill="#8EC3DE" stroke="#222625" strokeWidth="1.6" />
        <rect x="64" y="18" width="20" height="16" rx="2" fill="#8EC3DE" stroke="#222625" strokeWidth="1.6" />
        <rect x="90" y="18" width="12" height="16" rx="2" fill="#8EC3DE" stroke="#222625" strokeWidth="1.6" />
        <rect x="0" y="42" width="136" height="6" fill="#222625" />
        <circle cx="30" cy="64" r="11" fill="#222625" />
        <circle cx="30" cy="64" r="4.5" fill="#FAF6EE" />
        <circle cx="106" cy="64" r="11" fill="#222625" />
        <circle cx="106" cy="64" r="4.5" fill="#FAF6EE" />
      </g>

      {/* Scooterist */}
      <g transform="translate(218, 250)">
        <circle cx="10" cy="24" r="7" fill="#222625" />
        <circle cx="10" cy="24" r="2.5" fill="#FAF6EE" />
        <circle cx="44" cy="24" r="7" fill="#222625" />
        <circle cx="44" cy="24" r="2.5" fill="#FAF6EE" />
        <path
          d="M8 22 L16 12 L28 12 L34 22 Z"
          fill="#8EC3DE"
          stroke="#222625"
          strokeWidth="1.8"
          strokeLinejoin="round"
        />
        <line x1="36" y1="6" x2="43" y2="22" stroke="#222625" strokeWidth="2.2" />
        {/* Rider */}
        <circle cx="26" cy="2" r="5" fill="#F2B705" stroke="#222625" strokeWidth="1.6" />
        <path d="M22 7 L31 9 L30 19 L21 19 Z" fill="#1E4D3B" stroke="#222625" strokeWidth="1.5" />
      </g>

      {/* Lead-in Alert Pulse Pin on Road */}
      <g transform="translate(502, 214)">
        <circle cx="18" cy="18" r="18" fill="#D96B52" opacity="0.22" />
        <path
          d="M18 4 C11 4 6 9.2 6 15.8 C6 24.5 18 35 18 35 C18 35 30 24.5 30 15.8 C30 9.2 25 4 18 4 Z"
          fill="#D96B52"
          stroke="#222625"
          strokeWidth="1.8"
        />
        <circle cx="18" cy="15.5" r="4.5" fill="#FAF6EE" />
      </g>
    </svg>
  );
}
