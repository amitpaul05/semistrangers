import { api } from "./api";

export type Frame = { type: string } & Record<string, unknown>;

export const CLOSE_CODE = { unauthenticated: 4401, roomGone: 4404, replaced: 4409 } as const;

interface LiveSocketOptions {
  path: string;
  onFrame: (frame: Frame) => void;
  onConnectedChange: (connected: boolean) => void;
  /** The server hung up for good, so there is no point in reconnecting. */
  onRefused: (code: number) => void;
  /** The page is going away; the last moment to send something. */
  onLeaving: () => void;
}

/** A WebSocket that notices dead connections quickly and reconnects on its own. */
export class LiveSocket {
  private static readonly PING_EVERY_MS = 25_000;
  private static readonly PONG_WAIT_MS = 8_000;
  private static readonly QUICK_PONG_WAIT_MS = 4_000;
  private static readonly FIRST_RETRY_MS = 300;
  private static readonly LAST_RETRY_MS = 8_000;
  private static readonly WAKE_EVENTS = ["online", "focus", "pageshow"] as const;

  private socket: WebSocket | null = null;
  private stopped = true;
  private retries = 0;
  private pingTimer?: ReturnType<typeof setInterval>;
  private pongTimer?: ReturnType<typeof setTimeout>;
  private retryTimer?: ReturnType<typeof setTimeout>;

  constructor(private readonly options: LiveSocketOptions) {}

  start(): void {
    this.stopped = false;
    LiveSocket.WAKE_EVENTS.forEach((name) => window.addEventListener(name, this.wake));
    window.addEventListener("pagehide", this.leave);
    this.connect();
  }

  stop(): void {
    this.stopped = true;
    LiveSocket.WAKE_EVENTS.forEach((name) => window.removeEventListener(name, this.wake));
    window.removeEventListener("pagehide", this.leave);
    this.drop();
  }

  send(frame: Frame): boolean {
    if (this.socket?.readyState !== WebSocket.OPEN) return false;
    this.socket.send(JSON.stringify(frame));
    return true;
  }

  private connect(): void {
    this.drop();
    const query = document.hidden ? "?background=1" : "";
    const socket = new WebSocket(api.socketUrl(this.options.path + query));
    this.socket = socket;

    socket.onmessage = ({ data }) => {
      clearTimeout(this.pongTimer);
      const frame = JSON.parse(data) as Frame;
      if (frame.type === "hello") this.onHello();
      if (frame.type !== "pong") this.options.onFrame(frame);
    };
    socket.onclose = ({ code }) => {
      if (Object.values<number>(CLOSE_CODE).includes(code)) {
        this.stop();
        this.options.onRefused(code);
      } else {
        this.reconnect();
      }
    };
  }

  private onHello(): void {
    this.retries = 0;
    this.pingTimer = setInterval(() => this.ping(LiveSocket.PONG_WAIT_MS), LiveSocket.PING_EVERY_MS);
    this.options.onConnectedChange(true);
  }

  private ping(waitMs: number): void {
    if (!this.send({ type: "ping" })) return;
    clearTimeout(this.pongTimer);
    this.pongTimer = setTimeout(() => this.reconnect(), waitMs);
  }

  /** Phones freeze background tabs, so a socket can be dead without ever saying so. */
  private readonly wake = (): void => {
    if (this.socket?.readyState === WebSocket.OPEN) {
      this.ping(LiveSocket.QUICK_PONG_WAIT_MS);
    } else if (this.socket?.readyState !== WebSocket.CONNECTING) {
      this.retries = 0;
      this.connect();
    }
  };

  /** Browsers may keep a page they left, and its open socket would look like someone online. */
  private readonly leave = (): void => {
    this.options.onLeaving();
    this.drop();
    this.options.onConnectedChange(false);
  };

  private reconnect(): void {
    this.drop();
    if (this.stopped) return;
    this.options.onConnectedChange(false);
    const ceiling = Math.min(
      LiveSocket.LAST_RETRY_MS,
      LiveSocket.FIRST_RETRY_MS * 2 ** this.retries++,
    );
    this.retryTimer = setTimeout(() => this.connect(), ceiling * (0.5 + Math.random() / 2));
  }

  private drop(): void {
    clearInterval(this.pingTimer);
    clearTimeout(this.pongTimer);
    clearTimeout(this.retryTimer);
    if (!this.socket) return;
    this.socket.onmessage = null;
    this.socket.onclose = null;
    this.socket.close();
    this.socket = null;
  }
}
