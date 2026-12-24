import { LiveStore } from "./live.store";

export interface Invite {
  friend: number;
  direction: "incoming" | "outgoing";
  expiresAt: number;
  /** From the moment it was sent, not from when this page heard about it. */
  lastsMs: number;
}

export interface OpenRoom {
  id: string;
  friend: number;
  /** The other person was away, and got a notification that the chat is open. */
  notified?: boolean;
}

interface LobbyState {
  connected: boolean;
  online: ReadonlySet<number>;
  invites: Invite[];
  /** A chat that is still open in another tab or on another device. */
  roomElsewhere: OpenRoom | null;
}

interface LobbyEvents {
  onLoggedOut: () => void;
  onRoom: (room: OpenRoom) => void;
  /** The chat this window already shows. */
  currentRoomId: () => string | undefined;
  onFriendsChanged: () => void;
  onFriendSeen: (friend: number, lastOnline: string) => void;
  onInviteOver: (friend: number) => void;
  onNotice: (message: string) => void;
  /** The server has said what is going on. */
  onReady: () => void;
}

type FriendFrame = { friend: number };

export class LobbyStore extends LiveStore<LobbyState> {
  private expiryTimer?: ReturnType<typeof setTimeout>;

  constructor(private readonly events: LobbyEvents) {
    super(
      { connected: false, online: new Set(), invites: [], roomElsewhere: null },
      events.onLoggedOut,
    );
  }

  protected readonly handlers = {
    hello: (frame: {
      online: number[];
      invites: (FriendFrame &
        Pick<Invite, "direction"> & { expires_in: number; lasts: number })[];
      room: (OpenRoom & { elsewhere: boolean }) | null;
    }) => {
      this.set({
        online: new Set(frame.online),
        invites: [],
        roomElsewhere:
          frame.room?.elsewhere && frame.room.id !== this.events.currentRoomId()
            ? frame.room
            : null,
      });
      frame.invites.forEach(({ friend, direction, expires_in, lasts }) =>
        this.addInvite(friend, direction, expires_in, lasts),
      );
      if (frame.room && !frame.room.elsewhere) this.events.onRoom(frame.room);
      // Whoever came or went while we were disconnected was never announced to us.
      this.events.onFriendsChanged();
      this.events.onReady();
      this.reportVisibility();
    },
    presence: ({
      friend,
      online,
      last_online,
    }: FriendFrame & { online: boolean; last_online: string }) => {
      const next = new Set(this.state.online);
      if (online) next.add(friend);
      else next.delete(friend);
      this.set({ online: next });
      this.events.onFriendSeen(friend, last_online);
    },
    friends_changed: ({ online }: { online: number[] }) => {
      this.set({ online: new Set(online) });
      this.events.onFriendsChanged();
    },
    invite: ({ friend, expires_in }: FriendFrame & { expires_in: number }) =>
      this.addInvite(friend, "incoming", expires_in),
    invite_sent: ({ friend, expires_in }: FriendFrame & { expires_in: number }) =>
      this.addInvite(friend, "outgoing", expires_in),
    invite_closed: ({ friend, reason }: FriendFrame & { reason: string }) => {
      if (reason === "declined" && this.inviteFor(friend)?.direction === "outgoing") {
        this.events.onNotice("Not right now. Maybe later.");
      }
      this.dropInvite(friend);
    },
    room: (room: OpenRoom) => {
      this.set({ invites: [], roomElsewhere: null });
      this.events.onRoom(room);
    },
    room_closed: ({ id }: { id: string }) => {
      if (this.state.roomElsewhere?.id === id) this.set({ roomElsewhere: null });
    },
    error: ({ friend, message, request }: FriendFrame & { message: string; request: string }) => {
      if (request === "accept") this.dropInvite(friend);
      this.events.onNotice(message);
    },
  };

  open(): void {
    this.openSocket("/backend/ws/presence/");
    document.addEventListener("visibilitychange", this.reportVisibility);
  }

  close(): void {
    clearTimeout(this.expiryTimer);
    document.removeEventListener("visibilitychange", this.reportVisibility);
    this.closeSocket();
  }

  inviteFor(friend: number): Invite | undefined {
    return this.state.invites.find((invite) => invite.friend === friend);
  }

  get incoming(): Invite | undefined {
    return this.state.invites.find(({ direction }) => direction === "incoming");
  }

  invite(friend: number): void {
    this.ask("invite", friend);
  }

  accept(friend: number): void {
    this.ask("accept", friend);
  }

  decline(friend: number): void {
    this.ask("decline", friend);
    this.dropInvite(friend);
  }

  cancel(friend: number): void {
    this.ask("cancel", friend);
    this.dropInvite(friend);
  }

  continueHere(): void {
    const room = this.state.roomElsewhere;
    this.set({ roomElsewhere: null });
    if (room) this.events.onRoom(room);
  }

  protected onRefused(): void {}

  /** Friends see us online only while the site is on screen. */
  private readonly reportVisibility = (): void => {
    this.send({ type: "background", on: document.hidden });
  };

  private ask(type: string, friend: number): void {
    if (!this.send({ type, friend })) this.events.onNotice("Reconnecting. Try again in a second.");
  }

  private addInvite(
    friend: number,
    direction: Invite["direction"],
    secondsLeft: number,
    lasts = secondsLeft,
  ): void {
    const expiresAt = Date.now() + secondsLeft * 1000;
    const invite = { friend, direction, expiresAt, lastsMs: lasts * 1000 };
    this.set({ invites: [...this.state.invites.filter((other) => other.friend !== friend), invite] });
    this.scheduleExpiry();
  }

  private dropInvite(friend: number): void {
    this.set({ invites: this.state.invites.filter((invite) => invite.friend !== friend) });
    this.events.onInviteOver(friend);
  }

  private scheduleExpiry(): void {
    clearTimeout(this.expiryTimer);
    const { invites } = this.state;
    if (!invites.length) return;
    const next = Math.min(...invites.map(({ expiresAt }) => expiresAt));
    this.expiryTimer = setTimeout(() => {
      this.set({ invites: this.state.invites.filter(({ expiresAt }) => expiresAt > Date.now()) });
      this.scheduleExpiry();
    }, Math.max(0, next - Date.now()) + 20);
  }
}
