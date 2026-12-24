export class Device {
  /** WebKit on iOS already has the real rubber band; adding ours would fight it. */
  static get hasNativeRubberBand(): boolean {
    return Device.isIOS;
  }

  static get isIOS(): boolean {
    return CSS.supports("-webkit-touch-callout", "none");
  }

  /** Opened from the Home Screen instead of a browser tab. */
  static get isInstalled(): boolean {
    return window.matchMedia("(display-mode: standalone)").matches;
  }

  static get prefersReducedMotion(): boolean {
    return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  }

  static get isTouch(): boolean {
    return window.matchMedia("(pointer: coarse)").matches;
  }

  static tick(): void {
    navigator.vibrate?.(8);
  }

  static get canShare(): boolean {
    return typeof navigator !== "undefined" && "share" in navigator;
  }
}
