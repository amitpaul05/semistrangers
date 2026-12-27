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
    onReady: () => this.answerNotification(),
  });

  /** The friend whose notification opened this page. */
  private notifiedBy: number | null = null;
  private activeUsername: string | null = null;

  start(): () => void {
    const unsubscribe = this.session.subscribe(() => this.followSession());
    this.readNotification();
    void this.session.refresh();
    return unsubscribe;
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
    const username = this.session.state.user?.username ?? null;
    if (username === this.activeUsername) return;
    this.activeUsername = username;
    if (username) {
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
