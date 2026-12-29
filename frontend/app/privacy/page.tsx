import { InfoPage } from "@/components/info/InfoPage";
import { pageMetadata } from "@/lib/page-metadata";

export const metadata = pageMetadata("/privacy");

const SECTIONS = [
  {
    title: "Your messages",
    questions: [
      {
        question: "Are my messages saved?",
        answer:
          "Only while the chat is open, in our server's memory. We never save them to a database, and they're deleted for both of you when the chat ends.",
      },
      {
        question: "Can anyone else read them?",
        answer:
          "Other users can't. But messages pass through our server and are not end-to-end encrypted, so don't send passwords or bank details. Your friend can also take a screenshot.",
      },
      {
        question: "Can I get an old chat back?",
        answer:
          "No, it's gone. If you refresh the page during a chat, the last 50 messages come back.",
      },
      {
        question: "What if I lose my connection during a chat?",
        answer:
          "Come back and the chat is still there. It waits 10 minutes if you lock your phone or switch to another app, 2 minutes if your internet drops, and 30 seconds after you close the page.",
      },
    ],
  },
  {
    title: "What we know about you",
    questions: [
      {
        question: "What do you store?",
        answer:
          "Your username and name, who your friends are and who you blocked, any nicknames you gave them, who asked you to chat in the last 7 days without an answer, when you joined and when you were last online. Names, usernames and nicknames are encrypted in the database. Your password can't be read back, not even by us. We also need your browser's notification address if you turn notifications on.",
      },
      {
        question: "Do you use ads or tracking?",
        answer:
          "No. Cookies are only used to keep you logged in and to protect your account. Like most websites, our server can log the internet address of visitors.",
      },
      {
        question: "What can my friends see?",
        answer:
          "Your name, your code, and whether you're online or when you last were. They never see your username. People you haven't accepted can't see when you're online.",
      },
    ],
  },
  {
    title: "Your account",
    questions: [
      {
        question: "Do I need an account?",
        answer:
          "Not to answer someone. Their code and a name are enough, but your friends are then only in that one browser. If you clear it, or close a private window, you can't get back to them. We delete that account when you stay away for 90 days. Choose a username and password to keep your friends.",
      },
      {
        question: "How do I remove or block someone?",
        answer:
          "Tap their name on the Friends page. You disappear from each other's lists, and they aren't told why.",
      },
      {
        question: "I forgot my password. What now?",
        answer:
          "Tap \"I already have an account\", then \"I forgot my password\", and enter your recovery code. You get a new code afterwards, so save that one too. Without a code we can't get your account back.",
      },
      {
        question: "Can I delete my account?",
        answer: "There is no button for that yet.",
      },
    ],
  },
];

export default function PrivacyPage() {
  return (
    <InfoPage path="/privacy">
      {SECTIONS.map(({ title, questions }) => (
        <section key={title} className="mt-10">
          <h2 className="text-[22px] font-semibold leading-7 text-ink">{title}</h2>
          <dl className="mt-4 space-y-6">
            {questions.map(({ question, answer }) => (
              <div key={question}>
                <dt className="text-[17px] font-medium leading-6 text-ink">{question}</dt>
                <dd className="mt-1 text-[17px] leading-[26px] text-soft">{answer}</dd>
              </div>
            ))}
          </dl>
        </section>
      ))}
    </InfoPage>
  );
}
