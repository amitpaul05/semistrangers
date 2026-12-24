import { api } from "./api";

class NotificationService {
  private static readonly DEVICE = "/backend/api/notifications/device/";
  private static readonly WORKER = "/sw.js";

  get supported(): boolean {
    return "serviceWorker" in navigator && "PushManager" in window && "Notification" in window;
  }

  get permission(): NotificationPermission {
    return Notification.permission;
  }

  /** Browsers only show their question right after a tap, so this has to come first. */
  ask(): Promise<NotificationPermission> {
    return Notification.requestPermission();
  }

  onPermissionChange(listener: () => void): void {
    navigator.permissions
      ?.query({ name: "notifications" })
      .then((status) => status.addEventListener("change", listener))
      .catch(() => {});
  }

  /** Registers this browser with its push service and with us. */
  async register(): Promise<void> {
    const { public_key } = await api.get<{ public_key: string }>(NotificationService.DEVICE);
    const { pushManager } = await this.worker();
    let subscription = await pushManager.getSubscription();
    // Our key changed since this browser registered, so nothing would arrive any more.
    if (subscription && NotificationService.keyOf(subscription) !== public_key) {
      await subscription.unsubscribe();
      subscription = null;
    }
    subscription ??= await pushManager.subscribe({
      userVisibleOnly: true,
      applicationServerKey: public_key,
    });
    const { endpoint, keys } = subscription.toJSON();
    await api.post(NotificationService.DEVICE, { endpoint, ...keys });
  }

  async isRegistered(): Promise<boolean> {
    const registration = await navigator.serviceWorker.getRegistration(NotificationService.WORKER);
    return !!(await registration?.pushManager.getSubscription());
  }

  async unregister(): Promise<void> {
    await this.forget();
    const { pushManager } = await this.worker();
    await (await pushManager.getSubscription())?.unsubscribe();
  }

  /** Tells our server alone; the browser has already let go. */
  forget(): Promise<void> {
    return api.delete(NotificationService.DEVICE);
  }

  /** Takes away what is still on screen about this friend. */
  async dismiss(friend: number): Promise<void> {
    if (!this.supported) return;
    const registration = await navigator.serviceWorker.getRegistration(NotificationService.WORKER);
    const shown = await registration?.getNotifications({ tag: `friend-${friend}` });
    shown?.forEach((notification) => notification.close());
  }

  private async worker(): Promise<ServiceWorkerRegistration> {
    await navigator.serviceWorker.register(NotificationService.WORKER, { updateViaCache: "none" });
    return navigator.serviceWorker.ready;
  }

  private static keyOf(subscription: PushSubscription): string {
    const bytes = new Uint8Array(subscription.options.applicationServerKey ?? new ArrayBuffer(0));
    return btoa(String.fromCharCode(...bytes))
      .replace(/\+/g, "-")
      .replace(/\//g, "_")
      .replace(/=+$/, "");
  }
}

export const notifications = new NotificationService();
