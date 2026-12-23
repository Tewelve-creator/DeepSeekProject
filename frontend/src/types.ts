export interface UserInfo {
  id: number;
  username: string;
}

export interface TokenResp {
  token: string;
  user: UserInfo;
}

export interface ChatSessionInfo {
  id: number;
  title: string;
  updated_at: string;
}

export interface ChatMessage {
  id?: number;
  role: "user" | "assistant";
  content: string;
  reasoning?: string;
  /** 前端本地状态:该条助手消息是否正在流式生成 */
  streaming?: boolean;
}

export type StreamEvent =
  | { type: "reasoning"; delta: string }
  | { type: "content"; delta: string }
  | { type: "done" }
  | { type: "error"; message: string };

export type ModelName = "deepseek-chat" | "deepseek-reasoner";
