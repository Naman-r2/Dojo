import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import api, { session } from './api';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [ready, setReady] = useState(false); // false until the stored token has been checked

  useEffect(() => {
    session.onExpired = () => setUser(null);
    if (!session.getToken()) {
      setReady(true);
      return;
    }
    api.getMe()
      .then(setUser)
      .catch(() => {}) // a 401 already cleared the token in api.js; other errors keep it
      .finally(() => setReady(true));
  }, []);

  const login = useCallback(async (email, password) => {
    await api.login(email, password);
    setUser(await api.getMe());
  }, []);

  const logout = useCallback(() => {
    session.clear();
    setUser(null);
  }, []);

  const value = useMemo(() => ({ user, setUser, ready, login, logout }), [user, ready, login, logout]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export const useAuth = () => useContext(AuthContext);
