import { useCallback, useState } from "react";
import { ClientHome } from "./components/ClientHome";
import { Login } from "./components/Login";
import { clearSession, loadSession, saveSession } from "./session";
import type { Session } from "./types";

export default function App() {
  const [session, setSession] = useState<Session | null>(() => loadSession());

  const login = useCallback((next: Session) => {
    saveSession(next);
    setSession(next);
  }, []);

  const logout = useCallback(() => {
    clearSession();
    setSession(null);
  }, []);

  if (session === null) return <Login onLogin={login} />;
  return <ClientHome session={session} onLogout={logout} />;
}
