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
    onRoom: (room) => this.chat.open(room),
    currentRoomId: () => this.chat.state.room?.id,
    onFriendsChanged: () => this.loadFriends(),
    onFriendSeen: (friend, lastOnline) => this.friends.seen(friend, lastOnline),
    onNotice: (message) => this.toast.show(message),
  });

  private activeUsername: string | null = null;

  start(): () => void {
    const unsubscribe = this.session.subscribe(() => this.followSession());
    void this.session.refresh();
    return unsubscribe;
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

  private loadFriends(): void {
    void this.toast.guard(() => this.friends.load());
  }
}

export const stores = new AppStores();
