export const SITE = {
  name: "Semi Strangers",
  otherNames: ["semistrangers", "Semi Stranger"],
  url: "https://www.semistrangers.asf.run",
  title: "Semi Strangers: private chat for people who met once",
  description:
    "Met someone on Two Strangers or another anonymous chat? Find each other again on Semi Strangers. Swap codes, see when they are online, and talk.",
} as const;

/** Pages to read, for visitors and search engines. */
export const INFO_PAGES = {
  "/how-it-works": {
    title: "How it works",
    description:
      "How to stay in touch with someone you met on Two Strangers or in another anonymous chat, without giving out your phone number.",
  },
  "/privacy": {
    title: "Questions and privacy",
    description:
      "What happens to your messages, what we store about you, and what your friends can see.",
  },
} as const;

export type InfoPath = keyof typeof INFO_PAGES;

export const INFO_PATHS = Object.keys(INFO_PAGES) as InfoPath[];
