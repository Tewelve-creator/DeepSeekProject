import { useState } from "react";
import { getToken } from "./api";
import ChatPage from "./pages/ChatPage";
import LoginPage from "./pages/LoginPage";

export default function App() {
  const [loggedIn, setLoggedIn] = useState<boolean>(() => !!getToken());

  if (!loggedIn) {
    return <LoginPage onSuccess={() => setLoggedIn(true)} />;
  }
  return <ChatPage onLogout={() => setLoggedIn(false)} />;
}
