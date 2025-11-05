/**
 * React-Admin Auth Provider
 * Handles JWT authentication with admin role validation
 */

import { AuthProvider } from 'react-admin';

const apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';
const authUrl = process.env.NEXT_PUBLIC_AUTH_URL || 'http://localhost:8000';

export const authProvider: AuthProvider = {
  // Called when user attempts to log in
  login: async ({ username, password }) => {
    // Step 1: Login with FastAPI-Users JWT (returns only token)
    const formData = new URLSearchParams();
    formData.append('username', username); // Email as username
    formData.append('password', password);

    const loginResponse = await fetch(`${authUrl}/auth/jwt/login`, {
      method: 'POST',
      body: formData,
      headers: new Headers({ 'Content-Type': 'application/x-www-form-urlencoded' }),
    });

    if (loginResponse.status < 200 || loginResponse.status >= 300) {
      throw new Error('Invalid credentials');
    }

    const { access_token } = await loginResponse.json();

    // Step 2: Fetch user data using the token
    const userResponse = await fetch(`${authUrl}/users/me`, {
      method: 'GET',
      headers: new Headers({
        'Authorization': `Bearer ${access_token}`,
        'Content-Type': 'application/json',
      }),
    });

    if (userResponse.status < 200 || userResponse.status >= 300) {
      throw new Error('Failed to fetch user data');
    }

    const user = await userResponse.json();

    // Store JWT token and user info
    localStorage.setItem('token', access_token);
    localStorage.setItem('user', JSON.stringify(user));

    // Check if user is admin
    if (user.role !== 'admin') {
      localStorage.removeItem('token');
      localStorage.removeItem('user');
      throw new Error('Access denied. Admin privileges required.');
    }
  },

  // Called when user clicks logout
  logout: () => {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    return Promise.resolve();
  },

  // Called when API returns 401 or 403
  checkError: ({ status }: { status: number }) => {
    if (status === 401 || status === 403) {
      localStorage.removeItem('token');
      localStorage.removeItem('user');
      return Promise.reject();
    }
    return Promise.resolve();
  },

  // Called when user navigates to protected page
  checkAuth: () => {
    const token = localStorage.getItem('token');
    const user = localStorage.getItem('user');

    if (!token || !user) {
      return Promise.reject();
    }

    const userData = JSON.parse(user);
    if (userData.role !== 'admin') {
      return Promise.reject({ message: 'Access denied. Admin privileges required.' });
    }

    return Promise.resolve();
  },

  // Called to get user identity
  getIdentity: () => {
    const user = localStorage.getItem('user');
    if (user) {
      const userData = JSON.parse(user);
      return Promise.resolve({
        id: userData.id || userData.user_id, // Support both id (alias) and user_id
        fullName: userData.full_name || userData.email,
        avatar: undefined, // No avatar field in current schema
      });
    }
    return Promise.reject();
  },

  // Called to get user permissions
  getPermissions: () => {
    const user = localStorage.getItem('user');
    if (user) {
      const userData = JSON.parse(user);
      return Promise.resolve(userData.role);
    }
    return Promise.reject();
  },
};
