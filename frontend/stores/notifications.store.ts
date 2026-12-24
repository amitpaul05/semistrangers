import { Device } from "@/lib/device";
import { notifications } from "@/services/notification.service";

import { Store } from "./store";

export type NotificationStatus =
  | "unknown"
  | "off"
  | "on"
  | "blocked"
  /** iPhones only allow notifications for sites on the Home Screen. */
  | "install"
  | "unsupported";

interface NotificationsState {
  status: NotificationStatus;
  busy: boolean;
}

/** "On" means the browser allows it, is registered, and our server knows about it. */
export class NotificationsStore extends Store<NotificationsState> {
  private static readonly BLANK: NotificationsState = { status: "unknown", busy: false };
  private static readonly WAS_ON = "semistranger_notifications";
  private following = false;
  private watching = false;

  constructor(private readonly onNotice: (message: string) => void) {
    super(NotificationsStore.BLANK);
  }

  open(): void {
    this.following = true;
    if (!this.watching) {
      this.watching = true;
      document.addEventListener("visibilitychange", this.recheck);
      if (notifications.supported) notifications.onPermissionChange(this.recheck);
    }
    void this.check();
  }

  close(): void {
    this.following = false;
    this.set(NotificationsStore.BLANK);
  }

  async turnOn(): Promise<void> {
    await this.change(async () => {
      if ((await notifications.ask()) === "granted") await notifications.register();
    }, "Couldn't turn on notifications. Try again.");
  }

  async turnOff(): Promise<void> {
    await this.change(() => notifications.unregister(), "Couldn't turn off notifications. Try again.");
  }

  dismiss(friend: number): void {
    void notifications.dismiss(friend).catch(() => {});
  }

  private async change(action: () => Promise<void>, failure: string): Promise<void> {
    if (this.state.busy) return;
    this.set({ busy: true });
    try {
      await action();
    } catch {
      this.onNotice(failure);
    }
    this.set({ busy: false });
    await this.check();
  }

  /** People can take the permission back in the browser's settings at any time. */
  private readonly recheck = (): void => {
    if (!document.hidden && this.following && !this.state.busy) void this.check();
  };

  private async check(): Promise<void> {
    const status = await this.currentStatus().catch((): NotificationStatus => "off");
    if (this.following) this.set({ status });
  }

  private async currentStatus(): Promise<NotificationStatus> {
    if (!notifications.supported) {
      return Device.isIOS && !Device.isInstalled ? "install" : "unsupported";
    }
    if (notifications.permission === "granted" && (await notifications.isRegistered())) {
      // Our server nearly always agrees, and waiting for it would look like "off".
      if (this.following) this.set({ status: "on" });
      await notifications.register();
      localStorage.setItem(NotificationsStore.WAS_ON, "1");
      return "on";
    }
    if (localStorage.getItem(NotificationsStore.WAS_ON)) {
      await notifications.forget();
      localStorage.removeItem(NotificationsStore.WAS_ON);
    }
    return notifications.permission === "denied" ? "blocked" : "off";
  }
}
