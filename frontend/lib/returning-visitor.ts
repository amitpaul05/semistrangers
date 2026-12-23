/**
 * The welcome page is part of the HTML, for search engines and a fast first view. This hides it
 * from people who are logged in until the server confirms it, so it doesn't flash past them.
 */
export class ReturningVisitor {
  private static readonly KEY = "returning";

  /** Has to run before the page is painted, so it is inlined into the HTML. */
  static readonly SCRIPT = `try{if(localStorage.getItem("${ReturningVisitor.KEY}"))document.documentElement.dataset.returning=""}catch{}`;

  static remember(loggedIn: boolean): void {
    try {
      if (loggedIn) localStorage.setItem(ReturningVisitor.KEY, "1");
      else localStorage.removeItem(ReturningVisitor.KEY);
    } catch {
      // Storage can be blocked. The welcome page then shows for a moment, which is harmless.
    }
  }
}
