import { useState } from "react";
import { authApi, saveAuth } from "../api";

type Tab = "login" | "register";

export default function LoginPage({ onSuccess }: { onSuccess: () => void }) {
  const [tab, setTab] = useState<Tab>("login");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    if (tab === "register" && password !== confirm) {
      setError("两次输入的密码不一致");
      return;
    }
    setBusy(true);
    try {
      const resp =
        tab === "login"
          ? await authApi.login(username, password)
          : await authApi.register(username, password);
      saveAuth(resp.token, resp.user);
      onSuccess();
    } catch (err) {
      setError(err instanceof Error ? err.message : "操作失败,请稍后重试");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="login-wrap">
      <form className="login-card" onSubmit={handleSubmit}>
        <h1 className="login-title">DeepSeek 智能对话</h1>
        <div className="login-tabs">
          <button
            type="button"
            className={tab === "login" ? "tab active" : "tab"}
            onClick={() => setTab("login")}
          >
            登 录
          </button>
          <button
            type="button"
            className={tab === "register" ? "tab active" : "tab"}
            onClick={() => setTab("register")}
          >
            注 册
          </button>
        </div>

        <label className="field">
          <span>用户名</span>
          <input
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            placeholder="3-32 位,支持中文/字母/数字"
            autoComplete="username"
            required
          />
        </label>
        <label className="field">
          <span>密码</span>
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="至少 6 位"
            autoComplete={tab === "login" ? "current-password" : "new-password"}
            required
          />
        </label>
        {tab === "register" && (
          <label className="field">
            <span>确认密码</span>
            <input
              type="password"
              value={confirm}
              onChange={(e) => setConfirm(e.target.value)}
              placeholder="再次输入密码"
              autoComplete="new-password"
              required
            />
          </label>
        )}

        {error && <p className="login-error">{error}</p>}

        <button className="login-submit" type="submit" disabled={busy}>
          {busy ? "请稍候…" : tab === "login" ? "登 录" : "注册并登录"}
        </button>
        <p className="login-hint">
          {tab === "login" ? "还没有账号?" : "已有账号?"}{" "}
          <a
            onClick={(e) => {
              e.preventDefault();
              setTab(tab === "login" ? "register" : "login");
              setError("");
            }}
            href="#"
          >
            {tab === "login" ? "去注册" : "去登录"}
          </a>
        </p>
      </form>
    </div>
  );
}
