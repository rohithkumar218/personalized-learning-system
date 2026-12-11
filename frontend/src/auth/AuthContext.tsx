import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";

import { apiRequest, initializeCsrf } from "../lib/api";
import { ApiError } from "../lib/api";

export interface AuthUser {
  id: number;
  full_name: string;
  email: string;
  role: "student" | "admin";
  is_active: boolean;
  created_at: string;
  profile: {
    educational_qualification: string;
    learning_interests: string[];
    learning_goals: string;
    profile_image: string | null;
    updated_at: string;
  };
}

export interface RegistrationData {
  full_name: string;
  email: string;
  password: string;
  confirm_password: string;
  educational_qualification: string;
  learning_interests: string[];
  learning_goals: string;
}

interface AuthContextValue {
  user: AuthUser | null;
  ready: boolean;
  initializationError: string | null;
  login: (
    email: string,
    password: string,
    rememberMe: boolean,
    expectedRole?: "student" | "admin",
  ) => Promise<AuthUser>;
  loginWithGoogle: (
    credential: string,
    rememberMe?: boolean,
    expectedRole?: "student" | "admin",
  ) => Promise<AuthUser>;
  register: (data: RegistrationData) => Promise<AuthUser>;
  logout: () => Promise<void>;
  updateProfile: (data: Partial<RegistrationData>) => Promise<AuthUser>;
  changePassword: (currentPassword: string, newPassword: string) => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [ready, setReady] = useState(false);
  const [initializationError, setInitializationError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    const handleUnauthorized = () => {
      if (active) setUser(null);
    };
    window.addEventListener("auth:unauthorized", handleUnauthorized);

    void (async () => {
      try {
        await initializeCsrf();
        const currentUser = await apiRequest<AuthUser>("/auth/me");
        if (active) setUser(currentUser);
      } catch (error) {
        if (active && error instanceof Error && !("status" in error && error.status === 401)) {
          setInitializationError(error.message);
        }
      } finally {
        if (active) setReady(true);
      }
    })();

    return () => {
      active = false;
      window.removeEventListener("auth:unauthorized", handleUnauthorized);
    };
  }, []);

  const login = useCallback(
    async (
      email: string,
      password: string,
      rememberMe: boolean,
      expectedRole?: "student" | "admin",
    ) => {
      const authenticatedUser = await apiRequest<AuthUser>("/auth/login", {
        method: "POST",
        body: JSON.stringify({
          email,
          password,
          remember_me: rememberMe,
          expected_role: expectedRole,
        }),
      });
      setUser(authenticatedUser);
      setInitializationError(null);
      return authenticatedUser;
    },
    [],
  );

  const loginWithGoogle = useCallback(
    async (
      credential: string,
      rememberMe = false,
      expectedRole?: "student" | "admin",
    ) => {
      const authenticatedUser = await apiRequest<AuthUser>("/auth/google", {
        method: "POST",
        body: JSON.stringify({
          credential,
          remember_me: rememberMe,
          expected_role: expectedRole,
        }),
      });
      setUser(authenticatedUser);
      setInitializationError(null);
      return authenticatedUser;
    },
    [],
  );

  const register = useCallback(async (data: RegistrationData) => {
    await apiRequest<AuthUser>("/auth/register", {
      method: "POST",
      body: JSON.stringify(data),
    });
    return login(data.email, data.password, false);
  }, [login]);

  const logout = useCallback(async () => {
    try {
      await apiRequest<void>("/auth/logout", { method: "POST" });
      setUser(null);
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) {
        setUser(null);
        return;
      }
      throw error;
    }
  }, []);

  const updateProfile = useCallback(async (data: Partial<RegistrationData>) => {
    const updatedUser = await apiRequest<AuthUser>("/auth/profile", {
      method: "PATCH",
      body: JSON.stringify({
        full_name: data.full_name,
        educational_qualification: data.educational_qualification,
        learning_interests: data.learning_interests,
        learning_goals: data.learning_goals,
      }),
    });
    setUser(updatedUser);
    return updatedUser;
  }, []);

  const changePassword = useCallback(async (currentPassword: string, newPassword: string) => {
    await apiRequest<void>("/auth/password", {
      method: "POST",
      body: JSON.stringify({ current_password: currentPassword, new_password: newPassword }),
    });
    setUser(null);
  }, []);

  const value = useMemo(
    () => ({
      user,
      ready,
      initializationError,
      login,
      loginWithGoogle,
      register,
      logout,
      updateProfile,
      changePassword,
    }),
    [user, ready, initializationError, login, loginWithGoogle, register, logout, updateProfile, changePassword],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used within AuthProvider.");
  return context;
}
