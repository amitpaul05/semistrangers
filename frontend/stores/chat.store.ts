import { CLOSE_CODE } from "@/services/live-socket";

import { LiveStore } from "./live.store";
import type { OpenRoom } from "./lobby.store";

export const REACTIONS = {
  heart: "❤️",
  laugh: "😂",
  wow: "😮",
  sad: "😢",
  thumbs_up: "👍",
  fire: "🔥",
} as const;

export type Reaction = keyof typeof REACTIONS;

interface ServerMessage {
  id: string;
  mine: boolean;
  text: string;
  reply_to: string | null;
  sent_at: number;
  my_reaction: Reaction | "";
  their_reaction: Reaction | "";
}

export interface Message extends ServerMessage {
  status: "pending" | "sent" | "failed";
}

export type ChatEnding = "me" | "them" | "disconnected" | "replaced";

interface ChatState {
  room: OpenRoom | null;
  /** True once the server has said what the chat already contains. */
  ready: boolean;
  connected: boolean;
  partnerAway: boolean;
  partnerTyping: boolean;
  messages: Message[];
  seenId: string | null;
  replyTo: Message | null;
  ending: ChatEnding | null;
}

type IdFrame = { id: string };

export class ChatStore extends LiveStore<ChatState> {
  static readonly MAX_LENGTH = 500;
  private static readonly CONFIRM_WITHIN_MS = 15_000;
  private static readonly TYPING_EVERY_MS = 4_000;
  private static readonly TYPING_SHOWN_MS = 5_000;

  private readonly confirmTimers = new Map<string, ReturnType<typeof setTimeout>>();
  private typingTimer?: ReturnType<typeof setTimeout>;
  private typingSentAt = 0;
  private lastSeenSent: string | null = null;

  constructor(onLoggedOut: () => void) {
    super(
      {
        room: null,
        ready: false,
        connected: false,
        partnerAway: false,
        partnerTyping: false,
        messages: [],
        seenId: null,
        replyTo: null,
        ending: null,
      },
      onLoggedOut,
    );
  }

  protected readonly handlers = {
    hello: (frame: { messages: ServerMessage[]; seen: string | null; away: boolean }) => {
      this.set({
        ready: true,
        messages: this.mergeHistory(frame.messages),
        seenId: frame.seen,
        partnerAway: frame.away,
      });
      this.lastSeenSent = null;
      this.state.messages.filter(({ status }) => status === "pending").forEach(this.transmit);
      this.reportVisibility();
    },
    message: (frame: Pick<ServerMessage, "id" | "text" | "reply_to" | "sent_at">) => {
      if (this.state.messages.some(({ id }) => id === frame.id)) return;
      this.stopTyping();
      this.append({ ...frame, mine: false, my_reaction: "", their_reaction: "", status: "sent" });
      this.reportSeen();
    },
    ack: ({ id, sent_at }: IdFrame & { sent_at: number }) => {
      this.settle(id);
      this.change(id, { status: "sent", sent_at });
    },
    error: ({ id }: { id: string | null }) => {
      if (id) this.fail(id);
    },
    typing: () => {
      this.set({ partnerTyping: true });
      clearTimeout(this.typingTimer);
      this.typingTimer = setTimeout(this.stopTyping, ChatStore.TYPING_SHOWN_MS);
    },
    seen: ({ id }: IdFrame) => this.set({ seenId: id }),
    reaction: ({ id, reaction }: IdFrame & { reaction: Reaction | "" }) =>
      this.change(id, { their_reaction: reaction }),
    away: () => {
      this.stopTyping();
      this.set({ partnerAway: true });
    },
    back: () => {
      const { room } = this.state;
      this.set({ partnerAway: false, room: room && { ...room, notified: false } });
    },
    ended: ({ reason, mine }: { reason: string; mine: boolean }) =>
      this.finish(reason === "disconnected" ? "disconnected" : mine ? "me" : "them"),
  };

  open(room: OpenRoom): void {
    if (this.state.room?.id === room.id && this.socket) return;
    this.resetTimers();
    this.openSocket(`/backend/ws/chat/${room.id}/`, { room });
    document.addEventListener("visibilitychange", this.reportVisibility);
    window.addEventListener("pagehide", this.reportLeaving);
    window.addEventListener("pageshow", this.reportVisibility);
  }

  /** Leaves the screen and forgets everything that was said. */
  close(): void {
    this.detach();
    this.closeSocket();
  }

  end(): void {
    if (!this.send({ type: "end" })) this.finish("me");
  }

  sendMessage(text: string): void {
    const trimmed = text.trim().slice(0, ChatStore.MAX_LENGTH);
    if (!trimmed || this.state.ending) return;
    const message: Message = {
      id: ChatStore.newId(),
      mine: true,
      text: trimmed,
      reply_to: this.state.replyTo?.id ?? null,
      sent_at: Date.now(),
      my_reaction: "",
      their_reaction: "",
      status: "pending",
    };
    this.set({ replyTo: null });
    this.append(message);
    this.transmit(message);
    this.typingSentAt = 0;
  }

  /** Same id as before, so a message that did arrive is never shown twice. */
  retry(message: Message): void {
    this.change(message.id, { status: "pending" });
    this.transmit(message);
  }

  react(message: Message, reaction: Reaction): void {
    const next = message.my_reaction === reaction ? "" : reaction;
    if (this.send({ type: "reaction", id: message.id, reaction: next })) {
      this.change(message.id, { my_reaction: next });
    }
  }

  replyTo(message: Message | null): void {
    this.set({ replyTo: message });
  }

  typing(): void {
    if (Date.now() - this.typingSentAt < ChatStore.TYPING_EVERY_MS) return;
    if (this.send({ type: "typing" })) this.typingSentAt = Date.now();
  }

  protected onRefused(code: number): void {
    this.finish(code === CLOSE_CODE.replaced ? "replaced" : "disconnected");
  }

  private readonly transmit = (message: Message): void => {
    this.send({ type: "message", id: message.id, text: message.text, reply_to: message.reply_to });
    clearTimeout(this.confirmTimers.get(message.id));
    this.confirmTimers.set(
      message.id,
      setTimeout(() => this.fail(message.id), ChatStore.CONFIRM_WITHIN_MS),
    );
  };

  private readonly stopTyping = (): void => {
    clearTimeout(this.typingTimer);
    if (this.state.partnerTyping) this.set({ partnerTyping: false });
  };

  private readonly reportVisibility = (): void => {
    this.send({ type: "background", on: document.hidden });
    this.reportSeen();
  };

  private readonly reportLeaving = (): void => {
    this.send({ type: "leaving" });
  };

  private reportSeen(): void {
    const newest = this.state.messages.findLast(({ mine }) => !mine);
    if (document.hidden || !newest || newest.id === this.lastSeenSent) return;
    if (this.send({ type: "seen", id: newest.id })) this.lastSeenSent = newest.id;
  }

  /** The server keeps the newest fifty; this tab may still hold older or unsent ones. */
  private mergeHistory(history: ServerMessage[]): Message[] {
    const known = new Set(history.map(({ id }) => id));
    known.forEach((id) => this.settle(id));
    const local = this.state.messages.filter(({ id }) => !known.has(id));
    return [
      ...local.filter(({ status }) => status === "sent"),
      ...history.map((message): Message => ({ ...message, status: "sent" })),
      ...local.filter(({ status }) => status !== "sent"),
    ];
  }

  private append(message: Message): void {
    this.set({ messages: [...this.state.messages, message] });
  }

  private change(id: string, patch: Partial<Message>): void {
    this.set({
      messages: this.state.messages.map((message) =>
        message.id === id ? { ...message, ...patch } : message,
      ),
    });
  }

  private fail(id: string): void {
    this.settle(id);
    const message = this.state.messages.find((candidate) => candidate.id === id);
    if (message?.status === "pending") this.change(id, { status: "failed" });
  }

  private settle(id: string): void {
    clearTimeout(this.confirmTimers.get(id));
    this.confirmTimers.delete(id);
  }

  private finish(ending: ChatEnding): void {
    if (!this.state.room || this.state.ending) return;
    if (ending === "me") {
      this.close();
      return;
    }
    this.detach();
    this.socket?.stop();
    this.socket = null;
    this.set({ ending, partnerTyping: false, partnerAway: false, replyTo: null });
  }

  private detach(): void {
    this.resetTimers();
    document.removeEventListener("visibilitychange", this.reportVisibility);
    window.removeEventListener("pagehide", this.reportLeaving);
    window.removeEventListener("pageshow", this.reportVisibility);
  }

  private resetTimers(): void {
    this.confirmTimers.forEach((timer) => clearTimeout(timer));
    this.confirmTimers.clear();
    clearTimeout(this.typingTimer);
    this.typingSentAt = 0;
    this.lastSeenSent = null;
  }

  /** crypto.randomUUID only exists on HTTPS, which rules out testing from a phone at home. */
  private static newId(): string {
    const bytes = crypto.getRandomValues(new Uint8Array(16));
    bytes[6] = (bytes[6] & 0x0f) | 0x40;
    bytes[8] = (bytes[8] & 0x3f) | 0x80;
    const hex = Array.from(bytes, (byte) => byte.toString(16).padStart(2, "0")).join("");
    return hex.replace(/^(.{8})(.{4})(.{4})(.{4})(.{12})$/, "$1-$2-$3-$4-$5");
  }
}
