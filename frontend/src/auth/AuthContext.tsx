import { createContext, useContext, useState, type ReactNode } from "react";

import { api } from "../api/client";

type AuthContextValue = {
  token: string | null;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, displayName: string, password: string) => Promise<void>;
  logout: () => void;
};

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState<string | null>(() => localStorage.getItem("auth_token"));

  async function login(email: string, password: string) {
    const result = await api.login(email, password);
    localStorage.setItem("auth_token", result.access_token);
    setToken(result.access_token);
  }

  async function register(email: string, displayName: string, password: string) {
    await api.register(email, displayName, password);
  }

  function logout() {
    localStorage.removeItem("auth_token");
    setToken(null);
  }

  return (
    <AuthContext.Provider value={{ token, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used inside AuthProvider");
  return context;
}
