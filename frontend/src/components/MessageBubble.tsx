import { useState } from "react";
import type { ChatMessage } from "../types";
import MarkdownView from "./MarkdownView";

function ThinkingPanel({ reasoning, streaming }: { reasoning: string; streaming: boolean }) {
  const [open, setOpen] = useState(true);
  return (
    <div className="thinking">
      <button className="thinking-head" onClick={() => setOpen((v) => !v)}>
        <span className={`thinking-dot ${streaming ? "blink" : ""}`} />
        深度思考{streaming ? "中…" : "已完成"}
        <span className="thinking-caret">{open ? "▾" : "▸"}</span>
      </button>
      {open && <div className="thinking-body">{reasoning}</div>}
    </div>
  );
}

export default function MessageBubble({ msg }: { msg: ChatMessage }) {
  if (msg.role === "user") {
    return (
      <div className="row user">
        <div className="bubble user-bubble">{msg.content}</div>
      </div>
    );
  }

  const showCursor = msg.streaming && !msg.content;
  return (
    <div className="row assistant">
      <div className="avatar">DS</div>
      <div className="bubble assistant-bubble">
        {msg.reasoning && (
          <ThinkingPanel reasoning={msg.reasoning} streaming={!!msg.streaming && !msg.content} />
        )}
        {msg.content ? (
          <MarkdownView text={msg.content} />
        ) : showCursor ? (
          <span className="typing">
            <i /> <i /> <i />
          </span>
        ) : null}
      </div>
    </div>
  );
}
