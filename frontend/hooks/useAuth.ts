/**
 * Hook for auth operations — login, register, logout, and current user hydration.
 */
"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { authApi } from "@/lib/api";
import { useAuthStore } from "@/store/auth";

export function useAuth() {
  const { user, isLoading, setUser, setLoading, logout: clearUser } = useAuthStore();
  const router = useRouter();

  // Hydrate user from the backend on first mount
  useEffect(() => {
    if (user) return;
    setLoading(true);
    authApi
      .me()
      .then((res) => setUser(res.data))
      .catch(() => setUser(null));
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const logout = async () => {
    await authApi.logout().catch(() => null);
    clearUser();
    router.push("/login");
  };

  return { user, isLoading, logout };
}
