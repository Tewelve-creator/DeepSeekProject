import { useCallback, useEffect, useRef, useState } from "react";
import { clearAuth, getStoredUser, sessionApi, streamChat } from "../api";
import MessageBubble from "../components/MessageBubble";
import type { ChatMessage, ChatSessionInfo, ModelName } from "../types";

const MODELS: { value: ModelName; label: string }[] = [
  { value: "deepseek-chat", label: "DeepSeek-V3(通用)" },
  { value: "deepseek-reasoner", label: "DeepSeek-R1(深度思考)" },
];

export default function ChatPage({ onLogout }: { onLogout: () => void }) {
  const user = getStoredUser();
  const [sessions, setSessions] = useState<ChatSessionInfo[]>([]);
  const [currentId, setCurrentId] = useState<number | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [model, setModel] = useState<ModelName>("deepseek-chat");
  const [thinking, setThinking] = useState(true);
  const [webSearch, setWebSearch] = useState(false);
  const [busy, setBusy] = useState(false);
  const abortRef = useRef<AbortController | null>(null);
  const scrollRef = useRef<HTMLDivElement>(null);

  const loadSessions = useCallback(async () => {
    try {
      const list = await sessionApi.list();
      setSessions(list);
      if (list.length === 0) {
        const created = await sessionApi.create();
        setSessions([created]);
        setCurrentId(created.id);
        setMessages([]);
      } else if (currentId === null) {
        selectSession(list[0].id);
      }
    } catch (err) {
      alert(err instanceof Error ? err.message : "加载会话失败");
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [currentId]);

  useEffect(() => {
    void loadSessions();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  function scrollToBottom() {
    requestAnimationFrame(() => {
      if (scrollRef.current) scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    });
  }

  async function selectSession(id: number) {
    if (busy) return;
    setCurrentId(id);
    try {
      const msgs = await sessionApi.messages(id);
      setMessages(msgs.map((m) => ({ ...m, streaming: false })));
    } catch (err) {
      alert(err instanceof Error ? err.message : "加载消息失败");
    }
  }

  async function newSession() {
    try {
      const s = await sessionApi.create();
      setSessions((prev) => [s, ...prev]);
      setCurrentId(s.id);
      setMessages([]);
    } catch (err) {
      alert(err instanceof Error ? err.message : "新建会话失败");
    }
  }

  async function removeSession(id: number, e: React.MouseEvent) {
    e.stopPropagation();
    if (!confirm("确定删除该会话及其全部消息?")) return;
    try {
      await sessionApi.remove(id);
      const rest = sessions.filter((s) => s.id !== id);
      setSessions(rest);
      if (currentId === id) {
        if (rest.length) selectSession(rest[0].id);
        else {
          const s = await sessionApi.create();
          setSessions([s]);
          setCurrentId(s.id);
          setMessages([]);
        }
      }
    } catch (err) {
      alert(err instanceof Error ? err.message : "删除失败");
    }
  }

  async function renameSession(id: number, e: React.MouseEvent) {
    e.stopPropagation();
    const target = sessions.find((s) => s.id === id);
    const name = prompt("重命名会话", target?.title ?? "");
    if (!name || !name.trim()) return;
    try {
      await sessionApi.rename(id, name.trim());
      setSessions((prev) => prev.map((s) => (s.id === id ? { ...s, title: name.trim() } : s)));
    } catch (err) {
      alert(err instanceof Error ? err.message : "重命名失败");
    }
  }

  // 纯函数式更新:不修改 prev 内的对象,避免 StrictMode 双调用导致的 token 重复叠加
  function patchLast(patch: Partial<ChatMessage>, append = false) {
    setMessages((prev) => {
      if (prev.length === 0) return prev;
      const last = prev[prev.length - 1];
      let updated: ChatMessage;
      if (append && patch.content) {
        updated = { ...last, content: last.content + patch.content };
      } else if (append && patch.reasoning) {
        updated = { ...last, reasoning: (last.reasoning ?? "") + patch.reasoning };
      } else {
        updated = { ...last, ...patch };
      }
      return [...prev.slice(0, -1), updated];
    });
  }

  async function send() {
    const text = input.trim();
    if (!text || busy || currentId === null) return;
    setInput("");
    setBusy(true);
    setMessages((prev) => [
      ...prev,
      { role: "user", content: text },
      { role: "assistant", content: "", reasoning: "", streaming: true },
    ]);
    scrollToBottom();

    const controller = new AbortController();
    abortRef.current = controller;
    try {
      await streamChat({
        sessionId: currentId,
        content: text,
        model,
        enableThinking: thinking || model === "deepseek-reasoner",
        enableWebSearch: webSearch,
        signal: controller.signal,
        onEvent: (ev) => {
          if (ev.type === "reasoning") {
            patchLast({ reasoning: ev.delta }, true);
            scrollToBottom();
          } else if (ev.type === "content") {
            patchLast({ content: ev.delta }, true);
            scrollToBottom();
          } else if (ev.type === "error") {
            patchLast({
              content: `⚠️ ${ev.message}`,
              streaming: false,
            });
          } else if (ev.type === "done") {
            patchLast({ streaming: false });
          }
        },
      });
    } catch (err) {
      if (controller.signal.aborted) {
        patchLast({ content: "\n\n_（已停止生成）_", streaming: false });
      } else {
        patchLast({ content: `⚠️ ${err instanceof Error ? err.message : "网络错误"}`, streaming: false });
      }
    } finally {
      patchLast({ streaming: false });
      setBusy(false);
      abortRef.current = null;
      void sessionApi.list().then(setSessions).catch(() => undefined);
    }
  }

  function stop() {
    abortRef.current?.abort();
  }

  return (
    <div className="chat-layout">
      <aside className="sidebar">
        <button className="new-chat" onClick={newSession}>
          ＋ 新建对话
        </button>
        <div className="session-list">
          {sessions.map((s) => (
            <div
              key={s.id}
              className={s.id === currentId ? "session active" : "session"}
              onClick={() => selectSession(s.id)}
            >
              <span className="session-title">{s.title}</span>
              <button className="icon-btn" title="重命名" onClick={(e) => renameSession(s.id, e)}>
                ✎
              </button>
              <button className="icon-btn" title="删除" onClick={(e) => removeSession(s.id, e)}>
                🗑
              </button>
            </div>
          ))}
        </div>
        <div className="sidebar-foot">
          <span className="who">{user?.username}</span>
          <button
            className="logout"
            onClick={() => {
              clearAuth();
              onLogout();
            }}
          >
            退出
          </button>
        </div>
      </aside>

      <main className="chat-main">
        <header className="toolbar">
          <div className="model-switch">
            <label>模型</label>
            <select value={model} onChange={(e) => setModel(e.target.value as ModelName)}>
              {MODELS.map((m) => (
                <option key={m.value} value={m.value}>
                  {m.label}
                </option>
              ))}
            </select>
          </div>
          <button
            className={`toggle ${thinking ? "on" : ""}`}
            onClick={() => setThinking((v) => !v)}
            title="开启后展示模型思考过程"
          >
            🧠 深度思考
          </button>
          <button
            className={`toggle ${webSearch ? "on" : ""}`}
            onClick={() => setWebSearch((v) => !v)}
            title="联网检索最新信息"
          >
            🔍 联网搜索
          </button>
        </header>

        <div className="messages" ref={scrollRef}>
          {messages.length === 0 && (
            <div className="empty-hint">
              <h2>有什么可以帮你的?</h2>
              <p>支持 Markdown 流式渲染、深度思考、联网搜索与模型切换。</p>
            </div>
          )}
          {messages.map((m, i) => (
            <MessageBubble key={i} msg={m} />
          ))}
        </div>

        <div className="composer">
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                void send();
              }
            }}
            placeholder="输入消息,Enter 发送 / Shift+Enter 换行"
            rows={3}
          />
          {busy ? (
            <button className="send stop" onClick={stop}>
              停止
            </button>
          ) : (
            <button className="send" onClick={() => void send()} disabled={!input.trim()}>
              发送
            </button>
          )}
        </div>
      </main>
    </div>
  );
}
