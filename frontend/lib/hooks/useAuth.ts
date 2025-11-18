'use client';

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useRouter } from 'next/navigation';
import { apiClient } from '@/lib/api/client';
import { AUTH_ENDPOINTS, USER_ENDPOINTS } from '@/lib/api/endpoints';
import type {
  RegisterRequest,
  LoginRequest,
  ResetPasswordRequest,
  AuthResponse,
  User,
  UserUpdateRequest,
} from '@/lib/api/types';

// Query key factory
const authKeys = {
  me: ['auth', 'me'] as const,
};

// Get current user
export function useAuth() {
  const { data, isLoading, error } = useQuery({
    queryKey: authKeys.me,
    queryFn: async () => {
      const token = localStorage.getItem('access_token');
      if (!token) {
        throw new Error('No token');
      }
      return apiClient<User>(AUTH_ENDPOINTS.ME);
    },
    retry: false,
    staleTime: 5 * 60 * 1000, // 5 minutes
  });

  return {
    user: data,
    isAuthenticated: !!data,
    isLoading,
    error,
  };
}

// Register mutation
export function useRegister() {
  const router = useRouter();
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (data: RegisterRequest) => {
      // Step 1: Register the user
      const user = await apiClient<User>(AUTH_ENDPOINTS.REGISTER, {
        method: 'POST',
        body: JSON.stringify(data),
      });

      // Step 2: Automatically login to get token
      const formData = new URLSearchParams();
      formData.append('username', data.email);
      formData.append('password', data.password);

      const authResponse = await apiClient<AuthResponse>(AUTH_ENDPOINTS.LOGIN, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/x-www-form-urlencoded',
        },
        body: formData.toString(),
      });

      // Store token
      localStorage.setItem('access_token', authResponse.access_token);

      // Return combined response with user and token
      return { ...authResponse, user };
    },
    onSuccess: (response) => {
      // Set user in cache
      queryClient.setQueryData(authKeys.me, response.user);
      // Invalidate user-specific queries to refetch with new auth context
      queryClient.invalidateQueries({ queryKey: ['user', 'preferences'] });
      queryClient.invalidateQueries({ queryKey: ['user', 'profile'] });
      // Redirect to dashboard
      router.push('/dashboard');
    },
  });
}

// Login mutation
export function useLogin() {
  const router = useRouter();
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (data: LoginRequest) => {
      // FastAPI-Users expects form data, not JSON
      const formData = new URLSearchParams();
      formData.append('username', data.email);
      formData.append('password', data.password);

      const authResponse = await apiClient<AuthResponse>(AUTH_ENDPOINTS.LOGIN, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/x-www-form-urlencoded',
        },
        body: formData.toString(),
      });

      // Store token
      localStorage.setItem('access_token', authResponse.access_token);

      // Fetch user details
      const user = await apiClient<User>(AUTH_ENDPOINTS.ME);

      return { ...authResponse, user };
    },
    onSuccess: (response) => {
      queryClient.setQueryData(authKeys.me, response.user);
      // Invalidate user-specific queries to refetch with new auth context
      queryClient.invalidateQueries({ queryKey: ['user', 'preferences'] });
      queryClient.invalidateQueries({ queryKey: ['user', 'profile'] });
      router.push('/dashboard');
    },
  });
}

// Logout mutation
export function useLogout() {
  const router = useRouter();
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async () => {
      await apiClient(AUTH_ENDPOINTS.LOGOUT, {
        method: 'POST',
      });
      // Clear token
      localStorage.removeItem('access_token');
    },
    onSuccess: () => {
      queryClient.clear();
      router.push('/login');
    },
  });
}

// Reset password mutation
export function useResetPassword() {
  return useMutation({
    mutationFn: (data: ResetPasswordRequest) =>
      apiClient(AUTH_ENDPOINTS.RESET_PASSWORD, {
        method: 'POST',
        body: JSON.stringify(data),
      }),
  });
}

// Update user mutation
export function useUpdateUser() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (data: UserUpdateRequest) => {
      return apiClient<User>(USER_ENDPOINTS.UPDATE_ME, {
        method: 'PATCH',
        body: JSON.stringify(data),
      });
    },
    onSuccess: (updatedUser) => {
      // Update the user in cache
      queryClient.setQueryData(authKeys.me, updatedUser);
    },
  });
}

// Resend verification email mutation
export function useResendVerificationEmail() {
  return useMutation({
    mutationFn: async () => {
      return apiClient<{ message: string }>(AUTH_ENDPOINTS.RESEND_VERIFICATION, {
        method: 'POST',
      });
    },
  });
}
