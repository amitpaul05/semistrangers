export abstract class Store<State extends object> {
  private readonly listeners = new Set<() => void>();

  protected constructor(private current: State) {}

  get state(): Readonly<State> {
    return this.current;
  }

  readonly subscribe = (listener: () => void): (() => void) => {
    this.listeners.add(listener);
    return () => {
      this.listeners.delete(listener);
    };
  };

  protected set(patch: Partial<State>): void {
    this.current = { ...this.current, ...patch };
    this.listeners.forEach((listener) => listener());
  }
}
