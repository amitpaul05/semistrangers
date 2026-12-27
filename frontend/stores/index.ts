import { SavePrompt } from "@/lib/save-prompt";
import type { EntryValues } from "@/services/account.service";

import { ChatStore } from "./chat.store";
import { FriendsStore } from "./friends.store";
import { LobbyStore } from "./lobby.store";
import { NotificationsStore } from "./notifications.store";
import { SessionStore } from "./session.store";
import { ToastStore } from "./toast.store";

/** Builds the stores and connects them, so none has to import another. */
class AppStores {
  readonly toast = new ToastStore();
  readonly session = new SessionStore();
  readonly friends = new FriendsStore();
  readonly notifications = new NotificationsStore((message) => this.toast.show(message));
  readonly chat = new ChatStore(this.session.refresh);
  readonly lobby = new LobbyStore({
    onLoggedOut: this.session.refresh,
    onRoom: (room) => {
      this.notifications.dismiss(room.friend);
      this.chat.open(room);
    },
    onInviteOver: (friend) => this.notifications.dismiss(friend),
    currentRoomId: () => this.chat.state.room?.id,
    onFriendsChanged: () => this.loadFriends(),
    onFriendSeen: (friend, lastOnline) => this.friends.seen(friend, lastOnline),
    onNotice: (message) => this.toast.show(message),
    onReady: () => {
      this.answerNotification();
      void this.askFirstFriend();
    },
  });

  /** The friend whose notification opened this page. */
  private notifiedBy: number | null = null;
  /** Unlike the username, this never changes. */
  private activeCode: string | null = null;
  private lastChat = this.chat.state;
  /** A guest arrives with a request that still has to be asked. */
  private hasFirstRequest = false;

  start(): () => void {
    const followed = [
      this.session.subscribe(() => this.followSession()),
      this.chat.subscribe(() => this.followChat()),
    ];
    this.readNotification();
    void this.session.refresh();
    return () => followed.forEach((unsubscribe) => unsubscribe());
  }

  async enter<Way extends keyof EntryValues>(way: Way, values: EntryValues[Way]): Promise<void> {
    await this.session.enter(way, values);
    this.hasFirstRequest = way === "guest";
  }

  /** Whoever types a code wants to talk, so this asks right away. */
  async addFriend(friendCode: string): Promise<void> {
    const friend = await this.friends.add(friendCode);
    const isRequest = friend.status === "PENDING";
    const { online } = this.lobby.state;
    const canAsk =
      isRequest || friend.reachable || online.has(friend.id) || !!this.lobby.inviteFor(friend.id);
    const name = FriendsStore.nameOf(friend);
    this.toast.show(isRequest ? `Asked ${name}` : `You and ${name} are friends now`);
    if (canAsk && !this.chat.state.room) this.lobby.invite(friend.id);
  }

  private followSession(): void {
    const code = this.session.state.user?.friend_code ?? null;
    if (code === this.activeCode) return;
    this.activeCode = code;
    if (code) {
      this.loadFriends();
      this.lobby.open();
      this.notifications.open();
    } else {
      this.chat.close();
      this.lobby.close();
      this.friends.clear();
      this.notifications.close();
    }
  }

  /** Right after their first chat a guest has someone to lose. */
  private followChat(): void {
    const { room, ending } = this.lastChat;
    this.lastChat = this.chat.state;
    if (!room || this.chat.state.room || ending === "replaced") return;
    const { user } = this.session.state;
    if (user?.is_guest && SavePrompt.claim(user.friend_code)) this.session.startSaving();
  }

  private async askFirstFriend(): Promise<void> {
    if (!this.hasFirstRequest) return;
    this.hasFirstRequest = false;
    await this.toast.guard(() => this.friends.load());
    this.friends.state.list.forEach(({ id }) => this.lobby.invite(id));
  }

  private readNotification(): void {
    const friend = new URLSearchParams(window.location.search).get("friend");
    if (!friend) return;
    this.notifiedBy = Number(friend);
    window.history.replaceState(window.history.state, "", "/");
  }

  /** An open request or an answer shows itself; a request that ran out needs a word. */
  private answerNotification(): void {
    const friend = this.notifiedBy;
    this.notifiedBy = null;
    if (friend === null || this.lobby.inviteFor(friend) || this.lobby.answerFrom(friend)) return;
    if (this.chat.state.room || this.lobby.state.roomElsewhere) return;
    this.toast.show("That request has ended.");
  }

  private loadFriends(): void {
    void this.toast.guard(() => this.friends.load());
  }
}

export const stores = new AppStores();
