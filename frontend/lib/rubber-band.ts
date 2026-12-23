import { animate, type AnimationPlaybackControls, type MotionValue } from "motion/react";

import { Device } from "./device";
import { SPRING } from "./motion";

/** Gives a scroll area the iOS rubber band, and can glide it along as content is added. */
export class RubberBand {
  /** Resistance of the pull, as measured on UIScrollView. */
  private static readonly STIFFNESS = 0.55;
  private static readonly NEAR_END_PX = 120;
  private static readonly MIN_BOUNCE_SPEED = 0.25;
  private static readonly MAX_BOUNCE_VELOCITY = 1800;

  private readonly listening = new AbortController();
  private readonly resizeObserver: ResizeObserver;
  private settling?: AnimationPlaybackControls;

  private touching = false;
  private touchX = 0;
  private touchY = 0;
  private axis: "x" | "y" | null = null;
  private pull = 0;
  private lastTop = 0;
  private lastTime = 0;
  private nearEnd = true;
  private lastHeight: number;

  constructor(
    private readonly node: HTMLElement,
    private readonly offset: MotionValue<number>,
    private readonly followEnd: boolean,
  ) {
    if (followEnd) node.scrollTop = node.scrollHeight;
    this.lastHeight = node.scrollHeight;
    this.lastTop = node.scrollTop;

    // The keyboard shrinks the area; the newest message has to stay visible above it.
    this.resizeObserver = new ResizeObserver(() => {
      if (this.followEnd && this.nearEnd) node.scrollTop = node.scrollHeight;
    });
    this.resizeObserver.observe(node);

    this.listen("scroll", this.onScroll);
    if (Device.hasNativeRubberBand || Device.prefersReducedMotion) return;
    this.listen("touchstart", this.onTouchStart);
    this.listen("touchmove", this.onTouchMove, false);
    this.listen("touchend", this.onTouchEnd);
    this.listen("touchcancel", this.onTouchEnd);
  }

  destroy(): void {
    this.listening.abort();
    this.resizeObserver.disconnect();
    this.settling?.stop();
  }

  /** Call after every render: springs the list up from where it was before it grew. */
  contentChanged(): void {
    const grown = this.node.scrollHeight - this.lastHeight;
    this.lastHeight = this.node.scrollHeight;
    if (grown && this.followEnd && this.nearEnd) this.glideToEnd(grown);
  }

  scrollToEnd(): void {
    this.glideToEnd(this.distanceToEnd);
  }

  private glideToEnd(distance: number): void {
    const { node, offset } = this;
    node.scrollTop = node.scrollHeight;
    this.lastTop = node.scrollTop;
    this.nearEnd = true;
    if (distance <= 0 || Device.prefersReducedMotion) return;
    offset.set(offset.get() + Math.min(distance, node.clientHeight));
    this.settle(0, SPRING.screen);
  }

  private get distanceToEnd(): number {
    return this.node.scrollHeight - this.node.clientHeight - this.node.scrollTop;
  }

  private listen<Name extends keyof HTMLElementEventMap>(
    name: Name,
    listener: (event: HTMLElementEventMap[Name]) => void,
    passive = true,
  ): void {
    this.node.addEventListener(name, listener, { passive, signal: this.listening.signal });
  }

  private readonly onTouchStart = (event: TouchEvent): void => {
    this.touching = true;
    this.axis = null;
    this.touchX = event.touches[0].clientX;
    this.touchY = event.touches[0].clientY;
    this.settling?.stop();
    this.pull = this.unstretch(this.offset.get());
  };

  private readonly onTouchMove = (event: TouchEvent): void => {
    if (event.touches.length > 1) return;
    const { clientX: x, clientY: y } = event.touches[0];
    const delta = y - this.touchY;
    // A sideways swipe belongs to the message under the finger.
    this.axis ??= Math.abs(x - this.touchX) > Math.abs(delta) ? "x" : "y";
    if (this.axis === "x") return;
    this.touchY = y;

    const pullingDown = this.pull > 0 || (this.node.scrollTop <= 0 && delta > 0);
    const pullingUp = this.pull < 0 || (this.distanceToEnd <= 1 && delta < 0);
    if (!pullingDown && !pullingUp) return;

    if (event.cancelable) event.preventDefault();
    const before = this.pull;
    this.pull += delta;
    // Crossing back over the edge turns the rest of the movement into plain scrolling.
    if (before !== 0 && Math.sign(before) !== Math.sign(this.pull)) {
      this.node.scrollTop -= this.pull;
      this.pull = 0;
    }
    this.offset.set(this.stretch(this.pull));
  };

  private readonly onTouchEnd = (): void => {
    this.touching = false;
    this.pull = 0;
    if (this.offset.get() !== 0) this.settle(0);
  };

  /** A flick that runs into the edge keeps its speed and bounces off it. */
  private readonly onScroll = (event: Event): void => {
    const elapsed = event.timeStamp - this.lastTime;
    const speed = elapsed > 0 && elapsed < 100 ? (this.node.scrollTop - this.lastTop) / elapsed : 0;
    this.lastTime = event.timeStamp;
    this.lastTop = this.node.scrollTop;
    this.nearEnd = this.distanceToEnd < RubberBand.NEAR_END_PX;

    const hitTop = this.node.scrollTop <= 0 && speed < -RubberBand.MIN_BOUNCE_SPEED;
    const hitEnd = this.distanceToEnd <= 1 && speed > RubberBand.MIN_BOUNCE_SPEED;
    const free = !this.touching && this.offset.get() === 0;
    if (free && (hitTop || hitEnd) && !Device.hasNativeRubberBand && !Device.prefersReducedMotion) {
      const limit = RubberBand.MAX_BOUNCE_VELOCITY;
      this.settle(Math.max(-limit, Math.min(limit, -speed * 600)));
    }
  };

  private settle(velocity: number, spring: typeof SPRING.settle = SPRING.settle): void {
    this.settling?.stop();
    this.settling = animate(this.offset, 0, { ...spring, velocity });
  }

  private stretch(distance: number): number {
    const height = this.node.clientHeight;
    const pulled = Math.abs(distance);
    const shown = (1 - 1 / ((pulled * RubberBand.STIFFNESS) / height + 1)) * height;
    return Math.sign(distance) * shown;
  }

  /** Inverse of stretch, so grabbing the list mid-bounce does not make it jump. */
  private unstretch(shown: number): number {
    const height = this.node.clientHeight;
    const share = Math.min(0.95, Math.abs(shown) / height);
    return (Math.sign(shown) * (height * (1 / (1 - share) - 1))) / RubberBand.STIFFNESS;
  }
}
