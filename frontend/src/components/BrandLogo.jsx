export function RobotIllustration({ className = '' }) {
  return (
    <svg
      className={className}
      viewBox="0 0 180 170"
      role="img"
      aria-label="ChatPersona robot"
    >
      <path
        fill="var(--illustration-accent)"
        d="M88 13c40 0 72 30 72 68s-32 69-72 69S16 119 16 81 48 13 88 13Z"
      />
      <path
        fill="var(--logo-green)"
        d="M49 42c0-15 12-27 27-27h50c15 0 27 12 27 27v63c0 15-12 27-27 27h-4l-16 12c-3 2-7 0-7-4v-8H76c-15 0-27-12-27-27V42Z"
      />
      <path
        fill="#fff"
        d="M94 42a6 6 0 0 1 6 6v11h-7V48a6 6 0 0 1 1-6Z"
      />
      <circle cx="96" cy="40" r="7" fill="#fff" />
      <rect
        x="69"
        y="62"
        width="70"
        height="48"
        rx="21"
        fill="none"
        stroke="#fff"
        strokeWidth="7"
      />
      <circle cx="89" cy="82" r="4" fill="#fff" />
      <circle cx="119" cy="82" r="4" fill="#fff" />
      <path
        d="M94 94c6 7 15 7 21 0"
        fill="none"
        stroke="#fff"
        strokeLinecap="round"
        strokeWidth="5"
      />
      <path
        d="m151 26 3-13m10 22 9-10m-3 22 12-5"
        fill="none"
        stroke="var(--brand-green)"
        strokeLinecap="round"
        strokeWidth="6"
      />
    </svg>
  )
}

export function WelcomeIllustration() {
  return (
    <svg
      className="welcome-illustration"
      viewBox="0 0 260 230"
      role="img"
      aria-label="Chat bubbles with a friendly robot"
    >
      <circle cx="130" cy="111" r="101" fill="var(--illustration-accent)" />
      <path
        d="M27 86c0-18 14-32 32-32h52c18 0 32 14 32 32v49c0 18-14 32-32 32H83l-26 20v-20c-17-1-30-15-30-32V86Z"
        fill="#fff"
        stroke="var(--brand-green)"
        strokeWidth="6"
        strokeLinejoin="round"
      />
      <circle cx="75" cy="104" r="7" fill="var(--logo-green)" />
      <circle cx="101" cy="104" r="7" fill="var(--logo-green)" />
      <path
        d="M108 43c0-19 15-34 34-34h58c19 0 34 15 34 34v75c0 19-15 34-34 34h-6l-19 15c-4 3-9 0-9-5v-10h-24c-19 0-34-15-34-34V43Z"
        fill="var(--logo-green)"
      />
      <path
        d="M164 34v15"
        stroke="#fff"
        strokeWidth="7"
        strokeLinecap="round"
      />
      <circle cx="164" cy="30" r="8" fill="#fff" />
      <rect
        x="139"
        y="55"
        width="69"
        height="51"
        rx="21"
        fill="none"
        stroke="#fff"
        strokeWidth="7"
      />
      <circle cx="159" cy="76" r="4" fill="#fff" />
      <circle cx="188" cy="76" r="4" fill="#fff" />
      <path
        d="M163 88c6 7 14 7 20 0"
        fill="none"
        stroke="#fff"
        strokeLinecap="round"
        strokeWidth="5"
      />
      <path
        d="m221 19 2-12m12 24 9-9m-3 21 11-4"
        fill="none"
        stroke="var(--brand-green)"
        strokeLinecap="round"
        strokeWidth="6"
      />
    </svg>
  )
}

export default function BrandLogo() {
  return (
    <div className="brand-logo">
      <RobotIllustration className="brand-logo__mark" />
      <span className="brand-logo__wordmark">ChatPersona</span>
    </div>
  )
}
