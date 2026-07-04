import { createContext, useContext, useState, useCallback, type ReactNode } from 'react';

interface AuthState {
  token: string | null;
  role: string | null;
  login: (username: string, password: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState<string | null>(() => localStorage.getItem('eh_token'));
  const [role, setRole] = useState<string | null>(() => localStorage.getItem('eh_role'));

  const login = useCallback(async (username: string, password: string) => {
    const res = await fetch('/api/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password }),
    });
    if (!res.ok) throw new Error('Invalid username or password');
    const body = await res.json();
    localStorage.setItem('eh_token', body.access_token);
    localStorage.setItem('eh_role', body.role);
    setToken(body.access_token);
    setRole(body.role);
  }, []);

  const logout = useCallback(() => {
    localStorage.removeItem('eh_token');
    localStorage.removeItem('eh_role');
    setToken(null);
    setRole(null);
  }, []);

  return <AuthContext.Provider value={{ token, role, login, logout }}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthState {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
}
