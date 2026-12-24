import { InfoPage } from "@/components/info/InfoPage";
import { pageMetadata } from "@/lib/page-metadata";

export const metadata = pageMetadata("/how-it-works");

const STEPS = [
  {
    title: "Create an account",
    text: "Pick a username, a name and a password. We don't ask for your email or phone number, and the name doesn't have to be real. Save the recovery code you get. It's the only way back in if you forget your password.",
  },
  {
    title: "Swap codes before you leave",
    text: "Everyone gets a short code, like K7M-4QX. While you're still in the anonymous chat, send yours or ask for theirs. You can't search for people here by name, so without a code you can't find each other later.",
  },
  {
    title: "Add each other",
    text: "Only one of you has to type the other's code. The other one taps Accept, and you're friends.",
  },
  {
    title: "See when they're around",
    text: "Each friend is a window. When its light is on, they have the site open.",
  },
  {
    title: "Ask to chat",
    text: "If they turned on notifications, their phone tells them and they have 10 minutes to answer, even when they're offline. Otherwise they need to have the site open, and get 30 seconds.",
  },
  {
    title: "Talk, then let it go",
    text: "When either of you ends the chat, every message is deleted for both. You stay friends, so you can talk again any time.",
  },
];

export default function HowItWorksPage() {
  return (
    <InfoPage path="/how-it-works">
      <ol className="mt-10 space-y-8">
        {STEPS.map(({ title, text }, index) => (
          <li key={title} className="flex gap-4">
            <span
              aria-hidden
              className="flex size-8 shrink-0 items-center justify-center rounded-full bg-raised text-[15px] font-medium text-soft"
            >
              {index + 1}
            </span>
            <div>
              <h2 className="text-[20px] font-semibold leading-8 text-ink">{title}</h2>
              <p className="mt-1 text-[17px] leading-[26px] text-soft">{text}</p>
            </div>
          </li>
        ))}
      </ol>
    </InfoPage>
  );
}
