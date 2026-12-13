export function EonWordmark() {
  return (
    <div className="flex items-center gap-2.5 select-none">
      <svg width="56" height="22" viewBox="0 0 112 44" fill="none" xmlns="http://www.w3.org/2000/svg" aria-label="EON Wordmark">
        <rect x="1" y="1" width="110" height="42" rx="4" stroke="#E2E4E0" strokeWidth="1.5" fill="#FFFFFF" />
        {/* E */}
        <path d="M16 12H34V16H21V20H32V24H21V28H34V32H16V12Z" fill="#1E2421" />
        {/* O with emerald node */}
        <path
          d="M55 11C61.6 11 66.5 15.6 66.5 22C66.5 28.4 61.6 33 55 33C48.4 33 43.5 28.4 43.5 22C43.5 15.6 48.4 11 55 11ZM55 15.5C51.2 15.5 48.5 18.2 48.5 22C48.5 25.8 51.2 28.5 55 28.5C58.8 28.5 61.5 25.8 61.5 22C61.5 18.2 58.8 15.5 55 15.5Z"
          fill="#059669"
        />
        <circle cx="55" cy="22" r="2.8" fill="#0D9488" />
        {/* N */}
        <path d="M76 32V12H81.2L90.5 24.8V12H95.5V32H90.3L81 19.2V32H76Z" fill="#1E2421" />
      </svg>
    </div>
  );
}
