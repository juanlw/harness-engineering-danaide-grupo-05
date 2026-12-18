import { useCallback, useState } from "react";
import { ClientHome } from "./components/ClientHome";
import { Login } from "./components/Login";
import { clearSession, loadSession, saveSession } from "./session";
import type { Session } from "./types";

export default function App() {
  const [session, setSession] = useState<Session | null>(() => loadSession());
  const [notice, setNotice] = useState<string | null>(null);

  const login = useCallback((next: Session) => {
    saveSession(next);
    setNotice(null);
    setSession(next);
  }, []);

  const logout = useCallback((reason?: string) => {
    clearSession();
    setNotice(reason ?? null);
    setSession(null);
  }, []);

  if (session === null) return <Login onLogin={login} notice={notice} />;
  return <ClientHome session={session} onLogout={logout} />;
}
