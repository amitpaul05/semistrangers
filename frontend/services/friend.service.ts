import { api } from "./api";

export interface Friend {
  id: number;
  status: "PENDING" | "ACCEPTED";
  direction: "incoming" | "outgoing";
  display_name: string;
  friend_code: string;
  nickname: string;
  /** Null until we know, and always null before the request is accepted. */
  last_online: string | null;
  /** They allow notifications, so they can be asked to chat while offline. */
  reachable: boolean;
}

export interface BlockedPerson {
  id: number;
  display_name: string;
  friend_code: string;
}

class FriendService {
  private readonly root = "/backend/api/friends/";

  list(): Promise<Friend[]> {
    return api.get<Friend[]>(this.root);
  }

  blocked(): Promise<BlockedPerson[]> {
    return api.get<BlockedPerson[]>(`${this.root}blocks/`);
  }

  add(friendCode: string): Promise<Friend> {
    return api.post<Friend>(this.root, { friend_code: friendCode });
  }

  accept(id: number): Promise<Friend> {
    return api.post<Friend>(`${this.root}${id}/accept/`);
  }

  rename(id: number, nickname: string): Promise<Friend> {
    return api.patch<Friend>(`${this.root}${id}/`, { nickname });
  }

  remove(id: number): Promise<void> {
    return api.delete(`${this.root}${id}/`);
  }

  block(id: number): Promise<BlockedPerson> {
    return api.post<BlockedPerson>(`${this.root}${id}/block/`);
  }

  unblock(id: number): Promise<void> {
    return api.delete(`${this.root}blocks/${id}/`);
  }
}

export const friendships = new FriendService();
