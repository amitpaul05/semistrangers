import { ReturningVisitor } from "@/lib/returning-visitor";
import { accounts, type EntryValues, type User } from "@/services/account.service";

import { Store } from "./store";

interface SessionState {
  status: "loading" | "unreachable" | "out" | "in";
  user: User | null;
  /** Held only until the user confirms they saved it. */
  recoveryCode: string | null;
  /** A guest is choosing a username and password. */
  saving: boolean;
}

export class SessionStore extends Store<SessionState> {
  constructor() {
    super({ status: "loading", user: null, recoveryCode: null, saving: false });
  }

  readonly refresh = async (): Promise<void> => {
    try {
      this.become(await accounts.current());
    } catch {
      if (!this.state.user) this.set({ status: "unreachable" });
    }
  };

  async enter<Way extends keyof EntryValues>(way: Way, values: EntryValues[Way]): Promise<void> {
    const { user, recovery_code } = await accounts.enter(way, values);
    this.become(user, recovery_code);
  }

  async logOut(): Promise<void> {
    await accounts.logOut();
    this.become(null);
  }

  dismissRecoveryCode(): void {
    this.set({ recoveryCode: null });
  }

  startSaving(): void {
    this.set({ saving: true });
  }

  stopSaving(): void {
    this.set({ saving: false });
  }

  private become(user: User | null, recoveryCode = this.state.recoveryCode): void {
    ReturningVisitor.remember(!!user);
    this.set({ user, status: user ? "in" : "out", recoveryCode: user && recoveryCode });
    if (!user?.is_guest) this.stopSaving();
  }
}
