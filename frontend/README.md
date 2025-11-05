# PodForger Frontend

AI-powered podcast studio frontend built with Next.js 15, React 19, and TypeScript.

## Status

**Module 1 (Foundation & Authentication)**: ✅ COMPLETE
- Next.js 15 project with TypeScript and Tailwind CSS
- Dark/light theme system with persistence
- Complete authentication flow (register, login, password reset)
- Protected routes with authentication middleware
- API client infrastructure with TanStack Query
- 25 Playwright E2E tests

## Tech Stack

- **Framework**: Next.js 15 (App Router)
- **UI Library**: React 19
- **Language**: TypeScript 5.3+
- **Styling**: Tailwind CSS v4 + shadcn/ui components
- **Forms**: React Hook Form + Zod validation
- **State Management**: TanStack Query v5
- **Theme**: next-themes (dark/light mode)
- **Testing**: Playwright (E2E)
- **Icons**: lucide-react

## Prerequisites

- Node.js 18+
- npm 9+

## Getting Started

### Installation

```bash
# Install dependencies
npm install

# Set up environment variables
cp .env.example .env.local

# Edit .env.local with your backend API URL
# NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
```

### Development

```bash
# Start development server
npm run dev

# Open http://localhost:3000
```

### Testing

```bash
# Run Playwright E2E tests
npx playwright test

# Run tests in UI mode (interactive)
npx playwright test --ui

# Run specific test file
npx playwright test tests/e2e/auth-login.spec.ts
```

### Build

```bash
# Create production build
npm run build

# Start production server
npm start
```

### Quality Checks

```bash
# TypeScript type checking
npx tsc --noEmit

# ESLint
npm run lint

# Format code with Prettier (if configured)
npx prettier --write .
```

## Project Structure

```
frontend/
├── app/                      # Next.js App Router
│   ├── (auth)/              # Authentication pages group
│   │   ├── login/
│   │   ├── register/
│   │   └── reset-password/
│   ├── (dashboard)/         # Protected dashboard group
│   │   ├── dashboard/
│   │   └── podcasts/
│   ├── layout.tsx           # Root layout
│   ├── page.tsx             # Home page
│   └── globals.css          # Global styles
├── components/
│   ├── ui/                  # shadcn/ui components
│   ├── auth/                # Authentication components
│   └── shared/              # Shared components
├── lib/
│   ├── api/                 # API client
│   ├── hooks/               # Custom hooks
│   ├── providers/           # Context providers
│   └── utils/               # Utilities
└── tests/
    └── e2e/                 # Playwright E2E tests
```

## Features Implemented

### Module 1: Foundation & Authentication ✅

#### Authentication
- ✅ User registration with email/password
- ✅ User login with JWT tokens (httpOnly cookies)
- ✅ Password reset flow
- ✅ Protected routes with automatic redirect
- ✅ Logout functionality

#### Forms & Validation
- ✅ Client-side validation with Zod schemas
- ✅ Password strength requirements (min 8 chars, uppercase, number, special char)
- ✅ Email format validation
- ✅ Password confirmation matching
- ✅ Error message display

#### Theme System
- ✅ Dark/light mode toggle
- ✅ System preference detection
- ✅ Theme persistence via localStorage
- ✅ Smooth transitions

#### UI Components
- ✅ Responsive authentication forms
- ✅ Loading states and spinners
- ✅ Accessible with keyboard navigation
- ✅ Mobile-first design
- ✅ shadcn/ui component library

## Testing

### E2E Test Coverage

**Total Tests**: 25 scenarios across 5 test suites

1. **Theme Toggle** (3 tests)
   - Toggle functionality
   - Theme persistence
   - System preference

2. **User Registration** (8 tests)
   - Form display
   - Successful registration
   - Email validation
   - Password strength validation
   - Password confirmation
   - Duplicate email handling
   - Keyboard accessibility
   - Mobile viewport

3. **User Login** (7 tests)
   - Form display
   - Successful login
   - Invalid credentials
   - Required field validation
   - Navigation to register
   - Navigation to password reset
   - Keyboard accessibility

4. **Password Reset** (4 tests)
   - Form display
   - Successful reset request
   - Email validation
   - Resend functionality

5. **Protected Routes** (3 tests)
   - Redirect unauthenticated users
   - Allow authenticated access
   - Return URL after login

### Running Tests

```bash
# All tests
npx playwright test

# Specific suite
npx playwright test tests/e2e/auth-login.spec.ts

# With browser UI
npx playwright test --ui

# Debug mode
npx playwright test --debug
```

## Environment Variables

```env
# Backend API URL
NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
```

## API Integration

The frontend connects to the PodForger backend API at the URL specified in `NEXT_PUBLIC_API_URL`.

### Authentication Endpoints

- `POST /auth/register` - User registration
- `POST /auth/login` - User login
- `POST /auth/logout` - User logout
- `GET /auth/me` - Get current user
- `POST /auth/reset-password` - Request password reset

### API Client

Located in `lib/api/client.ts`, provides:
- Automatic JSON headers
- Credentials (cookies) handling
- Error handling with custom `ApiError` class
- TypeScript type safety

## Development Guidelines

### Adding New Components

1. Place in appropriate directory (`components/auth/`, `components/shared/`, etc.)
2. Use TypeScript with proper types
3. Add `data-testid` attributes for testing
4. Follow existing naming conventions

### Adding New Pages

1. Create in `app/` directory
2. Use route groups `(auth)` or `(dashboard)` as appropriate
3. Protected pages should be in `(dashboard)` group

### Writing Tests

1. Follow TDD: Write tests first (RED phase)
2. Implement to make tests pass (GREEN phase)
3. Refactor while keeping tests green (REFACTOR phase)
4. Use descriptive test names
5. Test user flows, not implementation details

## Accessibility

- WCAG 2.1 AA compliant
- Keyboard navigation support
- Screen reader compatible
- Proper ARIA labels
- Focus indicators
- Color contrast ratios meet standards

## Browser Support

- Chrome/Chromium (tested)
- Firefox (tested)
- Safari/WebKit (tested)
- Mobile Chrome (tested)

## Next Steps

**Module 2**: Landing Page & Public Library
**Module 3**: User Dashboard
**Module 4**: Podcast Management
**Module 5**: Episode Details & Playback
**Module 6**: Settings & Preferences

See `docs/design/` for detailed specifications.

## Contributing

See `CONTRIBUTING.md` in project root for development workflow and quality standards.

## License

[Add license information]
