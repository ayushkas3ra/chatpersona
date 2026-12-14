import { WelcomeIllustration } from '../components/BrandLogo'
import './Landing.css'

export default function Landing({ onContinue }) {
  return (
    <main className="landing-page">
      <section className="landing-content" aria-labelledby="welcome-heading">
        <WelcomeIllustration />
        <h1 id="welcome-heading">Welcome to ChatPersona</h1>
        <p className="landing-description">
          Explore AI-generated simulations of a person&apos;s communication
          style. ChatPersona creates simulated conversations, not replies from
          real participants.
        </p>
        <p className="landing-notice">
          Use synthetic conversation data or data you are authorized to use.
        </p>
        <button className="landing-continue" type="button" onClick={onContinue}>
          Continue
        </button>
      </section>
    </main>
  )
}
