/**
 * Custom Admin Login Page
 * Matches main app login design with gray background and full-width inputs
 */

'use client';

import { useState } from 'react';
import { useLogin, useNotify } from 'react-admin';
import {
  Card,
  CardContent,
  TextField,
  Button,
  Box,
  Typography,
  CircularProgress,
} from '@mui/material';

export const CustomLoginPage = () => {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const login = useLogin();
  const notify = useNotify();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);

    try {
      // React-admin authProvider expects 'username' parameter, not 'email'
      await login({ username: email, password });
    } catch (error) {
      notify(
        error instanceof Error ? error.message : 'Login failed. Please check your credentials.',
        { type: 'error' }
      );
      setLoading(false);
    }
  };

  return (
    <Box
      sx={{
        display: 'flex',
        flexDirection: 'column',
        minHeight: '100vh',
        alignItems: 'center',
        justifyContent: 'center',
        background: (theme) =>
          theme.palette.mode === 'light'
            ? '#f9fafb' // gray-50
            : '#111827', // gray-900
      }}
    >
      <Box
        sx={{
          width: '100%',
          maxWidth: '28rem', // max-w-md
          px: 2,
        }}
      >
        <Box sx={{ mb: 3, textAlign: 'center' }}>
          <Typography
            variant="h3"
            component="h1"
            sx={{
              fontWeight: 'bold',
              fontSize: '1.875rem', // text-3xl
              color: (theme) =>
                theme.palette.mode === 'light'
                  ? 'rgba(0, 0, 0, 0.87)'
                  : '#f1f5f9',
            }}
          >
            Admin Login
          </Typography>
          <Typography
            variant="body2"
            sx={{
              mt: 1,
              color: (theme) =>
                theme.palette.mode === 'light'
                  ? 'rgba(0, 0, 0, 0.6)'
                  : '#cbd5e1',
            }}
          >
            Access PodForger Admin Panel
          </Typography>
        </Box>

        <Card
          sx={{
            backgroundColor: (theme) =>
              theme.palette.mode === 'light' ? '#ffffff' : '#1e293b',
            boxShadow: (theme) =>
              theme.palette.mode === 'light'
                ? '0 1px 3px 0 rgb(0 0 0 / 0.1), 0 1px 2px -1px rgb(0 0 0 / 0.1)'
                : '0 10px 15px -3px rgb(0 0 0 / 0.3), 0 4px 6px -4px rgb(0 0 0 / 0.3)',
          }}
        >
          <CardContent sx={{ p: 4 }}>
            <form onSubmit={handleSubmit}>
              <Box sx={{ mb: 3 }}>
                <TextField
                  fullWidth
                  id="email"
                  name="email"
                  label="Email"
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  required
                  autoComplete="email"
                  autoFocus
                  variant="outlined"
                  sx={{
                    '& .MuiOutlinedInput-root': {
                      backgroundColor: (theme) =>
                        theme.palette.mode === 'light' ? '#ffffff' : '#0f172a',
                    },
                  }}
                />
              </Box>

              <Box sx={{ mb: 3 }}>
                <TextField
                  fullWidth
                  id="password"
                  name="password"
                  label="Password"
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                  autoComplete="current-password"
                  variant="outlined"
                  sx={{
                    '& .MuiOutlinedInput-root': {
                      backgroundColor: (theme) =>
                        theme.palette.mode === 'light' ? '#ffffff' : '#0f172a',
                    },
                  }}
                />
              </Box>

              <Button
                type="submit"
                fullWidth
                variant="contained"
                disabled={loading}
                sx={{
                  py: 1.5,
                  textTransform: 'none',
                  fontSize: '1rem',
                  fontWeight: 500,
                  backgroundColor: '#6366f1', // primary purple
                  '&:hover': {
                    backgroundColor: '#4f46e5', // primary dark
                  },
                }}
              >
                {loading ? (
                  <>
                    <CircularProgress size={20} sx={{ mr: 1 }} />
                    Logging in...
                  </>
                ) : (
                  'Log In'
                )}
              </Button>
            </form>
          </CardContent>
        </Card>
      </Box>
    </Box>
  );
};
