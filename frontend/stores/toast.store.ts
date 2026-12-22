import { ApiError } from "@/services/api";

import { Store } from "./store";

export class ToastStore extends Store<{ message: string | null }> {
  private static readonly VISIBLE_MS = 3500;
  private timer?: ReturnType<typeof setTimeout>;

  constructor() {
    super({ message: null });
  }

  show(message: string): void {
    clearTimeout(this.timer);
    this.set({ message });
    this.timer = setTimeout(() => this.set({ message: null }), ToastStore.VISIBLE_MS);
  }

  /** Runs an action and shows its error, if any. Resolves to whether it worked. */
  async guard(action: () => Promise<unknown>): Promise<boolean> {
    try {
      await action();
      return true;
    } catch (cause) {
      this.show(cause instanceof ApiError ? cause.message : "Something went wrong.");
      return false;
    }
  }
}
