import { friendships, type BlockedPerson, type Friend } from "@/services/friend.service";

import { Store } from "./store";

interface FriendsState {
  loaded: boolean;
  list: Friend[];
  blocked: BlockedPerson[];
}

export class FriendsStore extends Store<FriendsState> {
  private static readonly BLANK: FriendsState = { loaded: false, list: [], blocked: [] };

  constructor() {
    super(FriendsStore.BLANK);
  }

  static nameOf(friend: Friend | undefined): string {
    return friend ? friend.nickname || friend.display_name : "Your friend";
  }

  find(id: number | null): Friend | undefined {
    return this.state.list.find((friend) => friend.id === id);
  }

  nameById(id: number | null): string {
    return FriendsStore.nameOf(this.find(id));
  }

  /** The friend someone would miss most: usually the only one they have. */
  get firstName(): string | null {
    const friend = this.state.list.find(({ status }) => status === "ACCEPTED");
    return friend ? FriendsStore.nameOf(friend) : null;
  }

  /** Everyone who asked to chat and still waits, newest first. */
  get asking(): Friend[] {
    return this.state.list
      .filter(({ asked_me_at }) => asked_me_at)
      .sort((a, b) => Date.parse(b.asked_me_at ?? "") - Date.parse(a.asked_me_at ?? ""));
  }

  get newlyAsking(): Friend[] {
    return this.asking.filter(({ asked_me_is_new }) => asked_me_is_new);
  }

  async load(): Promise<void> {
    const [list, blocked] = await Promise.all([friendships.list(), friendships.blocked()]);
    this.set({ loaded: true, list, blocked });
  }

  seen(id: number, lastOnline: string): void {
    this.set({
      list: this.state.list.map((friend) =>
        friend.id === id ? { ...friend, last_online: lastOnline } : friend,
      ),
    });
  }

  clear(): void {
    this.set(FriendsStore.BLANK);
  }

  async add(friendCode: string): Promise<Friend> {
    const friend = await friendships.add(friendCode);
    await this.load();
    return friend;
  }

  accept(id: number): Promise<void> {
    return this.change(friendships.accept(id));
  }

  rename(id: number, nickname: string): Promise<void> {
    return this.change(friendships.rename(id, nickname));
  }

  dismissChatRequest(id: number): Promise<void> {
    return this.change(friendships.dismissChatRequest(id));
  }

  markAsked(): Promise<void> {
    return this.change(friendships.markChatRequestsSeen());
  }

  remove(id: number): Promise<void> {
    return this.change(friendships.remove(id));
  }

  block(id: number): Promise<void> {
    return this.change(friendships.block(id));
  }

  unblock(id: number): Promise<void> {
    return this.change(friendships.unblock(id));
  }

  private async change(request: Promise<unknown>): Promise<void> {
    await request;
    await this.load();
  }
}
