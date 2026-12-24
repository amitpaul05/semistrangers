import { CLOSE_CODE, LiveSocket, type Frame } from "@/services/live-socket";

import { Store } from "./store";

/** State kept up to date by one socket. Subclasses map each frame type to a handler. */
export abstract class LiveStore<State extends { connected: boolean }> extends Store<State> {
  protected socket: LiveSocket | null = null;
  protected abstract readonly handlers: Record<string, (frame: never) => void>;

  constructor(
    private readonly blank: State,
    private readonly onLoggedOut: () => void,
  ) {
    super(blank);
  }

  protected openSocket(path: string, initial: Partial<State> = {}): void {
    this.closeSocket();
    this.set({ ...this.blank, ...initial });
    this.socket = new LiveSocket({
      path,
      onFrame: (frame) => this.handlers[frame.type]?.(frame as never),
      onConnectedChange: (connected) => this.set({ connected } as Partial<State>),
      onRefused: (code) => {
        if (code === CLOSE_CODE.unauthenticated) this.onLoggedOut();
        else this.onRefused(code);
      },
      onLeaving: () => this.onLeaving(),
    });
    this.socket.start();
  }

  protected closeSocket(): void {
    this.socket?.stop();
    this.socket = null;
    this.set(this.blank);
  }

  protected send(frame: Frame): boolean {
    return this.socket?.send(frame) ?? false;
  }

  protected abstract onRefused(code: number): void;

  protected onLeaving(): void {}
}
