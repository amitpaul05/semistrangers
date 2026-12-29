export class LastOnline {
  private static readonly MINUTE_MS = 60_000;
  private static readonly HOUR_MS = 60 * LastOnline.MINUTE_MS;
  private static readonly DAY_MS = 24 * LastOnline.HOUR_MS;

  /** Dates come out in the viewer's own time zone. */
  static describe(time: string | null, now: number): string {
    return time ? `Last online ${LastOnline.ago(time, now)}` : "Offline";
  }

  static ago(time: string, now: number): string {
    const date = new Date(time);
    const age = now - date.getTime();
    if (age < LastOnline.MINUTE_MS) return "just now";
    if (age < LastOnline.HOUR_MS) {
      return `${Math.floor(age / LastOnline.MINUTE_MS)} min ago`;
    }
    if (age < LastOnline.DAY_MS) {
      return `${Math.floor(age / LastOnline.HOUR_MS)} hr ago`;
    }
    return LastOnline.dateOf(date, now);
  }

  private static dateOf(date: Date, now: number): string {
    const thisYear = date.getFullYear() === new Date(now).getFullYear();
    return date.toLocaleString(undefined, {
      day: "numeric",
      month: "short",
      year: thisYear ? undefined : "numeric",
      hour: "numeric",
      minute: "2-digit",
    });
  }
}
