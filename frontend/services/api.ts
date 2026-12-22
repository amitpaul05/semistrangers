const BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? "";
const CSRF_COOKIE = "semistranger_csrftoken";

export class ApiError extends Error {
  constructor(
    readonly status: number,
    message: string,
    readonly fields: Record<string, string> = {},
  ) {
    super(message);
    this.name = "ApiError";
  }
}

class ApiClient {
  private static readonly OFFLINE_MESSAGE = "Can't reach the server. Check your connection.";

  constructor(private readonly baseUrl: string) {}

  socketUrl(path: string): string {
    return (this.baseUrl || window.location.origin).replace(/^http/, "ws") + path;
  }

  get<T>(endpoint: string): Promise<T> {
    return this.request<T>("GET", endpoint);
  }

  post<T>(endpoint: string, body: object = {}): Promise<T> {
    return this.request<T>("POST", endpoint, body);
  }

  patch<T>(endpoint: string, body: object): Promise<T> {
    return this.request<T>("PATCH", endpoint, body);
  }

  delete(endpoint: string): Promise<void> {
    return this.request<void>("DELETE", endpoint);
  }

  private async request<T>(method: string, endpoint: string, body?: object): Promise<T> {
    let response: Response;
    try {
      response = await fetch(this.baseUrl + endpoint, {
        method,
        credentials: "include",
        headers: {
          "Content-Type": "application/json",
          "X-CSRFToken": ApiClient.cookie(CSRF_COOKIE),
        },
        body: body && JSON.stringify(body),
      });
    } catch {
      throw new ApiError(0, ApiClient.OFFLINE_MESSAGE);
    }

    const payload = await response.json().catch(() => null);
    if (!response.ok) throw ApiClient.errorFrom(payload, response.status);
    return payload as T;
  }

  /** DRF reports errors as {detail}, {error} or {field: [messages]}. */
  private static errorFrom(payload: unknown, status: number): ApiError {
    const fields: Record<string, string> = {};
    if (status === 429) return new ApiError(status, "Too many tries. Wait a while and try again.");
    if (payload && typeof payload === "object") {
      for (const [field, value] of Object.entries(payload)) {
        const message = Array.isArray(value) ? value[0] : value;
        if (typeof message === "string") fields[field] = message;
      }
    }
    const { detail, error, ...fieldErrors } = fields;
    const message = detail ?? error ?? Object.values(fieldErrors)[0];
    return new ApiError(status, message ?? `Request failed (${status})`, fieldErrors);
  }

  private static cookie(name: string): string {
    const entry = document.cookie.split("; ").find((part) => part.startsWith(`${name}=`));
    return entry ? entry.slice(name.length + 1) : "";
  }
}

export const api = new ApiClient(BASE_URL);
