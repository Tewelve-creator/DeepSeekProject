import type {
  ChatMessage,
  ChatSessionInfo,
  ModelName,
  StreamEvent,
  TokenResp,
  UserInfo,
} from "./types";

const TOKEN_KEY = "deepseek_jwt";
const USER_KEY = "deepseek_user";

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function saveAuth(token: string, user: UserInfo): void {
  localStorage.setItem(TOKEN_KEY, token);
  localStorage.setItem(USER_KEY, JSON.stringify(user));
}

export function clearAuth(): void {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
}

export function getStoredUser(): UserInfo | null {
  const raw = localStorage.getItem(USER_KEY);
  return raw ? (JSON.parse(raw) as UserInfo) : null;
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(init.headers as Record<string, string>),
  };
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;

  const resp = await fetch(`/api${path}`, { ...init, headers });
  if (!resp.ok) {
    let detail = `请求失败(${resp.status})`;
    try {
      const body = await resp.json();
      if (typeof body.detail === "string") detail = body.detail;
    } catch {
      /* 非 JSON 错误体,使用默认信息 */
    }
    throw new Error(detail);
  }
  return (await resp.json()) as T;
}

// ---------- 认证 ----------
export const authApi = {
  register: (username: string, password: string) =>
    request<TokenResp>("/auth/register", {
      method: "POST",
      body: JSON.stringify({ username, password }),
    }),
  login: (username: string, password: string) =>
    request<TokenResp>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ username, password }),
    }),
  me: () => request<UserInfo>("/auth/me"),
};

// ---------- 会话管理 ----------
export const sessionApi = {
  list: () => request<ChatSessionInfo[]>("/sessions"),
  create: (title?: string) =>
    request<ChatSessionInfo>("/sessions", {
      method: "POST",
      body: JSON.stringify({ title }),
    }),
  rename: (id: number, title: string) =>
    request<ChatSessionInfo>(`/sessions/${id}`, {
      method: "PATCH",
      body: JSON.stringify({ title }),
    }),
  remove: (id: number) =>
    request<{ ok: boolean }>(`/sessions/${id}`, { method: "DELETE" }),
  messages: (id: number) => request<ChatMessage[]>(`/sessions/${id}/messages`),
};

// ---------- 流式对话(SSE over POST,fetch 逐块读取) ----------
export interface ChatParams {
  sessionId: number;
  content: string;
  model: ModelName;
  enableThinking: boolean;
  enableWebSearch: boolean;
  onEvent: (event: StreamEvent) => void;
  signal: AbortSignal;
}

export async function streamChat(params: ChatParams): Promise<void> {
  const token = getToken();
  const resp = await fetch("/api/chat/stream", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({
      session_id: params.sessionId,
      content: params.content,
      model: params.model,
      enable_thinking: params.enableThinking,
      enable_web_search: params.enableWebSearch,
    }),
    signal: params.signal,
  });

  if (!resp.ok || !resp.body) {
    let detail = `服务异常(${resp.status})`;
    try {
      const body = await resp.json();
      if (typeof body.detail === "string") detail = body.detail;
    } catch {
      /* ignore */
    }
    params.onEvent({ type: "error", message: detail });
    return;
  }

  const reader = resp.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    // SSE 帧以空行分隔;每帧取 data: 行解析为 JSON
    let sep: number;
    while ((sep = buffer.indexOf("\n\n")) !== -1) {
      const frame = buffer.slice(0, sep);
      buffer = buffer.slice(sep + 2);
      for (const line of frame.split("\n")) {
        if (!line.startsWith("data:")) continue;
        const raw = line.slice(5).trim();
        if (!raw) continue;
        try {
          params.onEvent(JSON.parse(raw) as StreamEvent);
        } catch {
          /* 忽略无法解析的心跳/半帧 */
        }
      }
    }
  }
}
