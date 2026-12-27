/** Guests are asked to save their account once. After "Later" it is up to them. */
export class SavePrompt {
  private static readonly KEY = "asked-to-save";

  /** True only the first time for each guest in this browser. */
  static claim(friendCode: string): boolean {
    try {
      if (localStorage.getItem(SavePrompt.KEY) === friendCode) return false;
      localStorage.setItem(SavePrompt.KEY, friendCode);
      return true;
    } catch {
      // Storage can be blocked. Better to stay quiet than to ask after every chat.
      return false;
    }
  }
}
