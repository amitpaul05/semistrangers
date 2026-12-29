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
  /** When we asked to chat, while that still waits for an answer. */
  asked_at: string | null;
  /** When they asked us. */
  asked_me_at: string | null;
  asked_me_is_new: boolean;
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

  dismissChatRequest(id: number): Promise<void> {
    return api.post(`${this.root}${id}/dismiss-chat-request/`);
  }

  markChatRequestsSeen(): Promise<void> {
    return api.post(`${this.root}chat-requests-seen/`);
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
