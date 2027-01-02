import Link from "next/link";

import { BackButton } from "@/components/ui/BackButton";
import { Icon } from "@/components/ui/Icon";
import { Screen } from "@/components/ui/Screen";

type Props = { title: string };

interface PolicySection {
  heading: string;
  paragraphs: string[];
  bullets?: string[];
  /** Shown as a link that starts an email. */
  email?: string;
}

/** Google Play requires a contact address in the privacy policy. */
const PRIVACY_CONTACT_EMAIL = "tinotendamupezeni@thuthuka.tech";

const TERMS_SECTIONS: readonly PolicySection[] = [
  {
    heading: "1. About Maritcho",
    paragraphs: [
      "Maritcho connects households, small businesses, and organizations (Employers / Buyers) with skilled tradespeople (Workers) across Zimbabwe. Joining, posting jobs and sending offers are free. Workers pay a commission on finished jobs, and employers can pay for Premium; section 4 explains both.",
      "By creating an account, posting a job, or submitting an offer on Maritcho, you agree to these Terms and Conditions.",
    ],
  },
  {
    heading: "2. Job Pricing & Negotiation (Fixed, Negotiable & Price After Visit)",
    paragraphs: ["When posting a job, an employer may choose one of three pricing modes:"],
    bullets: [
      "Fixed price: The employer sets a clear price upfront. Workers can accept that price in one tap.",
      "Negotiable price (inDrive-style): The employer suggests a budget, and workers can either accept the suggested price or offer the price they are willing to do the work for. The employer reviews all offers, track records, and proximity before approving the worker they want.",
      "Price after visit: For jobs that need an on-site inspection before quoting, workers may visit first or suggest an initial estimate, and confirm the final labour + materials price once on site.",
    ],
  },
  {
    heading: "3. On-Site Quotes & Paying Each Other",
    paragraphs: [
      "Employers and workers pay each other directly, in the way they agree: cash in USD, EcoCash or another way. Maritcho does not take, hold or pass on the money for a job, and cannot refund it.",
      "Upon arriving at the job, the worker confirms the full quote split into labour and materials. Once the work is finished and the employer signs off, an immutable work record is added to the worker's Maritcho profile.",
    ],
  },
  {
    heading: "4. What Maritcho Charges: Commission & Premium",
    paragraphs: [
      "These charges start once the app shows a number to pay them to. Until then nothing is charged and Premium features are open to everyone. Payments go to the EcoCash number shown on your Account page, and our team records them after checking.",
    ],
    bullets: [
      "Commission: When an employer signs a job off, the worker owes Maritcho a percentage of the full agreed price, labour and materials together. For a crew, the crew leader owes it. The app shows the percentage before you send an offer, and it is fixed for a job when you are hired. Jobs agreed in ZWG are not charged.",
      "Owing commission: Your Account page shows what you owe and the limit. At the limit you cannot take new jobs until you pay. Jobs you already have carry on.",
      "If the client did not pay you: Report them. If we find the client did not pay, we take the commission for that job off.",
      "Premium: Employers can pay monthly to book whole crews, have their jobs shown first and marked as Premium, limit a job to checked workers, and download a monthly spending report. It does not renew by itself, and we never take money from you automatically.",
      "Changes: We can change the percentage, the limit and the Premium price. A new percentage applies only to jobs where the worker is hired after the change.",
    ],
  },
  {
    heading: "5. Redo Guarantee & Dispute Resolution",
    paragraphs: [
      "Crews: the crew leader agrees the price with the client and pays the workers in the crew. Crew jobs don't have the concern and redo steps below, so check the work before you sign it off.",
      "If an employer raises a concern before signing off, the worker is asked to put it right and the worker's standing is paused (never automatically penalised without a chance to respond).",
      "The worker is given the opportunity to respond with photos or notes and arrange a return visit to put the work right.",
    ],
  },
  {
    heading: "6. Worker Vetting & Police Clearance Verification",
    paragraphs: [
      "Workers can join Maritcho and browse jobs immediately as Registered tradespeople. To unlock higher trust tiers and verification badges:",
    ],
    bullets: [
      "National ID check: A worker submits a clear photo of their National ID. Once the Maritcho team has checked it, the worker reaches the ID Checked tier.",
      "Police Clearance Certificate (optional): After the worker's ID is checked, the Maritcho team checks the certificate against it. The Police Cleared badge is shown to employers for 12 months from the certificate's issue date. It means Maritcho checked the certificate; the Zimbabwe Republic Police do not offer an online check.",
      "Client References & Peer Vouches: Contactable client references and vouches from Journeyman or Expert tradespeople unlock Apprentice, Journeyman, and Expert tiers.",
    ],
  },
  {
    heading: "7. Editing Job Postings & Accurate Information",
    paragraphs: [
      "Employers can edit an open job posting (skill, description, location, timing, or pricing mode) at any time before a worker is booked if they need to correct a mistake.",
      "Exact street addresses, landmark directions, and GPS coordinates are kept private on open listings and revealed only to the worker the employer approves.",
    ],
  },
  {
    heading: "8. Reporting Someone & Losing Your Account",
    paragraphs: [
      "From the moment someone is hired, the employer and the worker (or crew leader) can each report the other to Maritcho. Examples are not paying, paying less than agreed, not coming, taking money without doing the work, asking for more than agreed, or unsafe behaviour.",
      "Anyone can also report a job post, a message, a profile or a photo that is offensive, unsafe or looks like a scam, and can block the person. Content like that is not allowed on Maritcho.",
    ],
    bullets: [
      "When you block someone, you can no longer message or hire each other, and you don't see each other's jobs or profile in lists. We don't tell them. A job already booked carries on. You can unblock people on your Account page.",
      "We phone both people before we decide anything. Nobody is penalised only because they were reported.",
      "We can freeze the account of someone who breaks these terms. They are logged out and can no longer hire or find work on Maritcho.",
      "Reporting does not get money back. For money you are owed you may still need the police or the courts.",
    ],
  },
  {
    heading: "9. Ratings & Reviews",
    paragraphs: [
      "After a job is signed off, the employer and the worker (or crew leader) can each review the other within 14 days.",
    ],
    bullets: [
      "Each review stays hidden until the other side has reviewed too, or the 14 days pass, so nobody reviews in reply to what the other said.",
      "Reviews show the reviewer's first name and suburb only. A star rating appears once someone has 3 reviews; before that they are shown as New.",
      "The person reviewed can post one public reply and can report a review. A reported review stays up until the Maritcho team decides; we remove reviews with threats, insults, personal details, or nothing to do with the job.",
      "Reviews never change a worker's trust tier, which is earned through ID checks, references and vouches.",
    ],
  },
];

const PRIVACY_SECTIONS: readonly PolicySection[] = [
  {
    heading: "1. Information We Collect",
    paragraphs: [
      "We collect only the information needed to match employers and skilled workers safely and reliably:",
    ],
    bullets: [
      "Account details: Your name, Zimbabwean mobile number (+263), password (stored as a secure cryptographic hash), and optional next-of-kin emergency contact number.",
      "Location details: Your suburb, street address, landmark directions, and optional device GPS coordinates when you tap 'Use my location'.",
      "Work & vetting records: Trade skills, photos of past work (up to 10, shown to signed-in Maritcho users on your profile), job offers, signed-off job history, National ID photo, Police Clearance certificate image, and client reference contacts.",
      "Reports: If you report someone, or someone reports you, we keep what was said, which job it was about and what we decided. Only the Maritcho team sees this.",
      "Payments to Maritcho: The commission you were charged, and what you paid us with the EcoCash reference. Only you and the Maritcho team see this.",
      "Use of the app: The days you open Maritcho while signed in and how many times you log in, so we can see how many people use it.",
    ],
  },
  {
    heading: "2. How Your Location & Address Are Protected",
    paragraphs: [
      "Open job listings show only the suburb and approximate distance (e.g. 'Same suburb · 0.8 km') so nearby workers can judge travel.",
      "Your street address, landmark directions, and GPS pin are never shown on public job boards — they are shared only with the specific worker or crew leader you approve and hire.",
      "When a crew is booked, the client and the crew leader see each other's name and phone number so they can plan the work. Nobody else in the crew sees the client's number.",
    ],
  },
  {
    heading: "3. Photos, Media & Data Bundles",
    paragraphs: [
      "To protect your privacy and save mobile data bundles, photos taken or selected in Maritcho are made smaller on your device (≤1280 px JPEG), and hidden camera details such as the GPS position are removed before we store them.",
      "Job and chat photos use tap-to-load previews so your phone never downloads large images without your permission.",
    ],
  },
  {
    heading: "4. Vetting Documents & Police Clearance",
    paragraphs: [
      "National ID photos and Police Clearance certificate images are used only to verify your identity. They are kept privately: only you and the Maritcho team can see them, and they are never shown to employers or other workers. Employers see only your verification status ('ID checked' and 'Police Cleared').",
      "From your ID we keep the name as printed and a coded (hashed) form of the ID number, so one ID can't be used for two accounts. The ID number itself is not stored.",
      "We do not sell or rent your personal information or vetting documents to third parties.",
    ],
  },
  {
    heading: "5. Offline Storage & Your Choices",
    paragraphs: [
      "Maritcho is built offline-first: recent jobs, messages, and your theme preference (Dark mode or White & Blue Light mode) are cached on your device so you can keep working when signal drops.",
      "You can update your name, suburb, travel reach, emergency contact, or verification documents at any time from your Account screen, or sign out to clear your active session.",
    ],
  },
  {
    heading: "6. Deleting Your Account",
    paragraphs: [
      "You can delete your account in the app, under Account, or on the website at /delete-account. It happens at once and can't be undone. If you have a job that isn't finished, finish it first.",
    ],
    bullets: [
      "What we erase: Your name, phone number, password, emergency contact, ID and police clearance, photos, messages, skills, references, and the addresses and descriptions of jobs you posted.",
      "What stays: Finished jobs, reviews and commission records, under 'Former member', because they also belong to the other person or to our accounts.",
      "If someone has reported you: We keep your name and phone number until the Maritcho team has decided that report, then erase them.",
      "Backups: Copies of our database made before you deleted your account still contain your details until newer copies replace them.",
    ],
  },
  {
    heading: "7. Contact Us",
    paragraphs: [
      "For questions about your privacy or the information we keep about you, or if you need help deleting your account, email us:",
    ],
    email: PRIVACY_CONTACT_EMAIL,
  },
];

/** Terms and Conditions & Privacy Policy screen. */
export function PolicyScreen({ title }: Props) {
  const isPrivacy = title.toLowerCase().includes("privacy");
  const sections = isPrivacy ? PRIVACY_SECTIONS : TERMS_SECTIONS;

  return (
    <Screen>
      <div className="topbar">
        <BackButton fallbackHref="/signup" />
        <div className="topbar__text">
          <h1 className="title">{isPrivacy ? "Privacy Policy" : "Terms and Conditions"}</h1>
          <div className="meta">Effective for Maritcho Zimbabwe · Updated 2027</div>
        </div>
      </div>

      <div className="banner banner--emerald" style={{ borderRadius: 16 }}>
        <Icon name="shieldCheck" size={20} />
        <span>
          {isPrivacy
            ? "Your exact address and vetting documents stay private. The GPS position hidden in photos is removed before we store them."
            : "Clear pricing (Fixed, Negotiable, or Price after visit), payment directly between you, and fair work records for both employers and workers."}
        </span>
      </div>

      <div className="stack" style={{ gap: 12 }}>
        {sections.map((section) => (
          <section key={section.heading} className="card stack" style={{ gap: 8 }}>
            <h2 style={{ fontSize: 15, fontWeight: 700 }}>{section.heading}</h2>
            {section.paragraphs.map((paragraph) => (
              <p
                key={paragraph}
                className="meta meta--secondary"
                style={{ fontSize: 14, lineHeight: 1.55 }}
              >
                {paragraph}
              </p>
            ))}
            {section.bullets && (
              <ul
                className="meta meta--secondary"
                style={{
                  margin: "4px 0 0",
                  paddingLeft: 18,
                  fontSize: 13.5,
                  lineHeight: 1.55,
                  display: "flex",
                  flexDirection: "column",
                  gap: 6,
                }}
              >
                {section.bullets.map((bullet) => (
                  <li key={bullet}>{bullet}</li>
                ))}
              </ul>
            )}
            {section.email && (
              <a
                href={`mailto:${section.email}`}
                className="text-link"
                style={{ overflowWrap: "anywhere" }}
              >
                {section.email}
              </a>
            )}
          </section>
        ))}
      </div>

      <div className="card card--compact row row--between">
        <span className="meta">
          {isPrivacy ? "Looking for our service rules?" : "Want to see how we protect your data?"}
        </span>
        <Link href={isPrivacy ? "/terms" : "/privacy"} className="text-link">
          {isPrivacy ? "Terms and Conditions" : "Privacy Policy"}
        </Link>
      </div>
    </Screen>
  );
}
