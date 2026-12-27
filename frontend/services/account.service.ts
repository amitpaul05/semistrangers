import { api } from "./api";

export interface User {
  username: string;
  display_name: string;
  friend_code: string;
  /** Has no username or password yet, so only this browser can open the account. */
  is_guest: boolean;
}

export interface Entry {
  user: User;
  recovery_code: string | null;
}

export interface EntryValues {
  login: { username: string; password: string };
  signup: { username: string; display_name: string; password: string };
  guest: { friend_code: string; display_name: string };
  save: { username: string; display_name: string; password: string };
  recover: { username: string; recovery_code: string; new_password: string };
}

class AccountService {
  private readonly root = "/backend/api/accounts/";

  async current(): Promise<User | null> {
    return (await api.get<{ user: User | null }>(`${this.root}session/`)).user;
  }

  enter<Way extends keyof EntryValues>(way: Way, values: EntryValues[Way]): Promise<Entry> {
    return api.post<Entry>(`${this.root}${way}/`, values);
  }

  logOut(): Promise<void> {
    return api.post<void>(`${this.root}logout/`);
  }
}

export const accounts = new AccountService();
