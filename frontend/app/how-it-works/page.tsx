import { InfoPage } from "@/components/info/InfoPage";
import { pageMetadata } from "@/lib/page-metadata";

export const metadata = pageMetadata("/how-it-works");

const STEPS = [
  {
    title: "One of you gets a code",
    text: "Create an account and you get a short code, like K7M-4QX. We don't ask for your email or phone number, and the name doesn't have to be real. Save the recovery code too. It's the only way back in if you forget your password.",
  },
  {
    title: "Share it before you leave",
    text: "Send your code while you're still in the anonymous chat. You can't search for people here by name, so without a code you can't find each other later. Check the other site's rules first, because some don't allow it.",
  },
  {
    title: "The other one types it",
    text: "They need no account, only the code and a name. You tap Accept, and the chat opens. You're friends from then on.",
  },
  {
    title: "Keep your friends",
    text: "Without an account, your friends are only in that one browser. Choose a username and password to keep them, and to get a code of your own.",
  },
  {
    title: "See when they're around",
    text: "Each friend is a window. When its light is on, they have the site open.",
  },
  {
    title: "Ask to chat",
    text: "You can ask any friend, even one who is offline. If they turned on notifications, their phone tells them and they have 10 minutes to answer. If they miss it, they see that you asked under the bell when they come back.",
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
