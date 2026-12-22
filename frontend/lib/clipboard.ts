import { Device } from "./device";

export class Clipboard {
  static async copy(text: string): Promise<boolean> {
    try {
      await navigator.clipboard.writeText(text);
      return true;
    } catch {
      return false;
    }
  }

  /** Opens the phone's share menu, or copies where there is none. Resolves to a notice. */
  static async share(text: string): Promise<string | null> {
    if (Device.canShare) {
      await navigator.share({ text }).catch(() => undefined);
      return null;
    }
    return (await Clipboard.copy(text)) ? "Copied" : "Couldn't copy. Select it by hand.";
  }
}
