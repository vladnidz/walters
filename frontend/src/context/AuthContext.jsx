import React, { createContext, useContext, useState, useEffect } from 'react';
import axios from 'axios';
import { login as apiLogin, logout as apiLogout, me as apiMe } from '../api/auth';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = localStorage.getItem('token');
    if (token) {
      axios.defaults.headers.common['Authorization'] = `Token ${token}`;
      apiMe()
        .then((res) => setUser(res.data))
        .catch(() => {
          localStorage.removeItem('token');
          delete axios.defaults.headers.common['Authorization'];
        })
        .finally(() => setLoading(false));
    } else {
      setLoading(false);
    }
  }, []);

  const login = async (username, password) => {
    const res = await apiLogin({ username, password });
    const { token, user: userData, redirect_url: redirectUrl } = res.data;
    localStorage.setItem('token', token);
    axios.defaults.headers.common['Authorization'] = `Token ${token}`;
    const mergedUser = redirectUrl ? { ...userData, redirect_url: redirectUrl } : userData;
    setUser(mergedUser);
    return mergedUser;
  };

  const logout = async () => {
    try {
      await apiLogout();
    } catch (_) {
      // ignore errors on logout
    }
    localStorage.removeItem('token');
    delete axios.defaults.headers.common['Authorization'];
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
