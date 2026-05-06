---
name: secure-frontend-coding
description: Implement secure frontend code with XSS prevention, output sanitization, and client-side security patterns. Use when asked to write secure frontend code, prevent XSS, sanitize output, or fix client-side vulnerabilities (e.g., "prevent XSS in this component", "sanitize user input", "secure the frontend", "fix client-side security").
---

# Secure Frontend Coding

Implement frontend code with security as a primary concern, preventing XSS and client-side vulnerabilities.

## XSS Prevention

### React Auto-Escaping

```tsx
// SAFE: React auto-escapes by default
function UserProfile({ user }: { user: User }) {
  return (
    <div>
      <h1>{user.name}</h1>  {/* Safe: auto-escaped */}
      <p>{user.bio}</p>     {/* Safe: auto-escaped */}
    </div>
  );
}

// DANGEROUS: dangerouslySetInnerHTML bypasses escaping
function UnsafeComponent({ html }: { html: string }) {
  // NEVER do this with user input
  return <div dangerouslySetInnerHTML={{ __html: html }} />;
}

// SAFE: Sanitize if HTML is truly needed
import DOMPurify from 'dompurify';

function SafeHtmlComponent({ html }: { html: string }) {
  const sanitized = DOMPurify.sanitize(html, {
    ALLOWED_TAGS: ['b', 'i', 'em', 'strong', 'a', 'p'],
    ALLOWED_ATTR: ['href'],
  });
  return <div dangerouslySetInnerHTML={{ __html: sanitized }} />;
}
```

### URL Handling

```tsx
// DANGEROUS: User-controlled URLs
function DangerousLink({ url }: { url: string }) {
  // Could be: javascript:alert('xss')
  return <a href={url}>Click me</a>;
}

// SAFE: Validate URL protocol
function SafeLink({ url }: { url: string }) {
  const isValidUrl = (url: string): boolean => {
    try {
      const parsed = new URL(url);
      return ['http:', 'https:'].includes(parsed.protocol);
    } catch {
      return false;
    }
  };

  if (!isValidUrl(url)) {
    return null; // Don't render invalid URLs
  }

  return (
    <a
      href={url}
      target="_blank"
      rel="noopener noreferrer"  // Prevent window.opener access
    >
      External Link
    </a>
  );
}
```

## Input Sanitization

### Form Input Validation

```tsx
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { zodResolver } from '@hookform/resolvers/zod';

const userSchema = z.object({
  email: z.string().email('Invalid email'),
  name: z.string()
    .min(2, 'Name too short')
    .max(100, 'Name too long')
    .regex(/^[a-zA-Z\s'-]+$/, 'Invalid characters'),
  website: z.string().url().optional().or(z.literal('')),
});

type UserForm = z.infer<typeof userSchema>;

function SecureForm() {
  const { register, handleSubmit, formState: { errors } } = useForm<UserForm>({
    resolver: zodResolver(userSchema),
  });

  const onSubmit = (data: UserForm) => {
    // Data is validated and typed
    api.updateUser(data);
  };

  return (
    <form onSubmit={handleSubmit(onSubmit)}>
      <input {...register('email')} type="email" />
      {errors.email && <span>{errors.email.message}</span>}
      {/* ... */}
    </form>
  );
}
```

### File Upload Security

```tsx
const ALLOWED_TYPES = ['image/jpeg', 'image/png', 'image/gif'];
const MAX_SIZE = 5 * 1024 * 1024; // 5MB

function SecureFileUpload() {
  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    // Validate type
    if (!ALLOWED_TYPES.includes(file.type)) {
      toast.error('Invalid file type. Only JPEG, PNG, GIF allowed.');
      e.target.value = '';
      return;
    }

    // Validate size
    if (file.size > MAX_SIZE) {
      toast.error('File too large. Maximum size is 5MB.');
      e.target.value = '';
      return;
    }

    // Validate file extension matches type
    const ext = file.name.split('.').pop()?.toLowerCase();
    const validExtensions = ['jpg', 'jpeg', 'png', 'gif'];
    if (!ext || !validExtensions.includes(ext)) {
      toast.error('Invalid file extension.');
      e.target.value = '';
      return;
    }

    uploadFile(file);
  };

  return (
    <input
      type="file"
      accept={ALLOWED_TYPES.join(',')}
      onChange={handleFileChange}
    />
  );
}
```

## Secure State Management

### Sensitive Data Handling

```tsx
// DON'T store sensitive data in state that persists
// BAD
const [creditCard, setCreditCard] = useState('');
localStorage.setItem('payment', creditCard);

// BETTER: Clear sensitive data after use
const [creditCard, setCreditCard] = useState('');

const handlePayment = async () => {
  await processPayment(creditCard);
  setCreditCard(''); // Clear immediately after use
};

// BEST: Don't store on client at all
// Use tokenization services (Stripe Elements, etc.)
```

### Authentication State

```tsx
// Store only non-sensitive auth info client-side
interface AuthState {
  isAuthenticated: boolean;
  user: {
    id: string;
    email: string;
    role: string;
  } | null;
  // NEVER store tokens in state/localStorage for SPAs
  // Use httpOnly cookies instead
}

// For session management, prefer httpOnly cookies
// Set by server, automatically sent with requests
// Not accessible to JavaScript
```

## Content Security Policy

```tsx
// next.config.js
const securityHeaders = [
  {
    key: 'Content-Security-Policy',
    value: `
      default-src 'self';
      script-src 'self' 'unsafe-inline' 'unsafe-eval';
      style-src 'self' 'unsafe-inline';
      img-src 'self' data: https:;
      font-src 'self';
      connect-src 'self' https://api.example.com;
      frame-ancestors 'none';
    `.replace(/\s{2,}/g, ' ').trim(),
  },
  {
    key: 'X-Frame-Options',
    value: 'DENY',
  },
  {
    key: 'X-Content-Type-Options',
    value: 'nosniff',
  },
];

module.exports = {
  async headers() {
    return [{ source: '/:path*', headers: securityHeaders }];
  },
};
```

## API Communication Security

```tsx
// Always use HTTPS
const API_BASE = process.env.NEXT_PUBLIC_API_URL; // https://...

// Include CSRF token for state-changing requests
const api = {
  async post(endpoint: string, data: unknown) {
    const response = await fetch(`${API_BASE}${endpoint}`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-CSRF-Token': getCsrfToken(), // From cookie or meta tag
      },
      credentials: 'include', // Send cookies
      body: JSON.stringify(data),
    });
    return response.json();
  },
};
```

## Output Requirements

1. **Never use dangerouslySetInnerHTML** with user input
2. **Validate all URLs** before using in href/src
3. **Sanitize HTML** if absolutely necessary
4. **Use httpOnly cookies** for auth tokens
5. **Implement CSP** headers

## Anti-Patterns

- **Don't store tokens in localStorage**: Use httpOnly cookies
- **Don't trust client-side validation alone**: Server must validate
- **Don't render user HTML**: Sanitize or escape
- **Don't use eval() or new Function()**: Code injection risk
