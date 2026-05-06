---
name: typescript-advanced
description: Master advanced TypeScript with generics, strict type safety, and enterprise patterns. Use when asked to write complex TypeScript, design type systems, optimize type inference, or implement advanced patterns (e.g., "create type-safe X", "fix TypeScript errors", "design types for Y", "implement generics for Z").
---

# Advanced TypeScript

Write type-safe TypeScript with advanced generics, strict typing, and enterprise patterns.

## Generic Patterns

### Basic Generics
```typescript
// Generic function
function identity<T>(value: T): T {
  return value;
}

// Generic with constraints
function getProperty<T, K extends keyof T>(obj: T, key: K): T[K] {
  return obj[key];
}

// Generic class
class Repository<T extends { id: number }> {
  private items: Map<number, T> = new Map();

  get(id: number): T | undefined {
    return this.items.get(id);
  }

  save(item: T): void {
    this.items.set(item.id, item);
  }
}
```

### Advanced Generic Patterns
```typescript
// Conditional types
type UnwrapPromise<T> = T extends Promise<infer U> ? U : T;

// Mapped types
type Readonly<T> = {
  readonly [P in keyof T]: T[P];
};

type Partial<T> = {
  [P in keyof T]?: T[P];
};

// Template literal types
type EventName<T extends string> = `on${Capitalize<T>}`;
type ClickEvent = EventName<'click'>; // 'onClick'
```

## Utility Types

### Built-in Utilities
```typescript
interface User {
  id: number;
  name: string;
  email: string;
  password: string;
}

// Pick specific fields
type UserPublic = Pick<User, 'id' | 'name' | 'email'>;

// Omit fields
type UserWithoutPassword = Omit<User, 'password'>;

// Make all optional
type UserUpdate = Partial<User>;

// Make all required
type UserRequired = Required<User>;

// Extract function return type
type GetUserReturn = ReturnType<typeof getUser>;

// Extract function parameters
type GetUserParams = Parameters<typeof getUser>;
```

### Custom Utility Types
```typescript
// Deep partial
type DeepPartial<T> = {
  [P in keyof T]?: T[P] extends object ? DeepPartial<T[P]> : T[P];
};

// NonNullable properties
type NonNullableProperties<T> = {
  [P in keyof T]: NonNullable<T[P]>;
};

// Extract array element type
type ArrayElement<T> = T extends (infer U)[] ? U : never;
```

## Type Guards

```typescript
// Type predicate
function isUser(value: unknown): value is User {
  return (
    typeof value === 'object' &&
    value !== null &&
    'id' in value &&
    'name' in value
  );
}

// Discriminated unions
type Result<T> =
  | { success: true; data: T }
  | { success: false; error: string };

function handleResult<T>(result: Result<T>) {
  if (result.success) {
    // TypeScript knows result.data exists here
    console.log(result.data);
  } else {
    // TypeScript knows result.error exists here
    console.error(result.error);
  }
}

// Assertion functions
function assertDefined<T>(
  value: T | undefined | null,
  message?: string
): asserts value is T {
  if (value === undefined || value === null) {
    throw new Error(message ?? 'Value is not defined');
  }
}
```

## API Type Safety

```typescript
// Typed API client
interface ApiEndpoints {
  '/users': {
    GET: { response: User[] };
    POST: { body: UserCreate; response: User };
  };
  '/users/:id': {
    GET: { response: User };
    PUT: { body: UserUpdate; response: User };
    DELETE: { response: void };
  };
}

type ApiMethod = 'GET' | 'POST' | 'PUT' | 'DELETE';

async function api<
  Path extends keyof ApiEndpoints,
  Method extends keyof ApiEndpoints[Path] & ApiMethod
>(
  path: Path,
  method: Method,
  body?: ApiEndpoints[Path][Method] extends { body: infer B } ? B : never
): Promise<ApiEndpoints[Path][Method] extends { response: infer R } ? R : never> {
  // Implementation
}

// Usage with full type safety
const users = await api('/users', 'GET'); // User[]
const user = await api('/users', 'POST', { name: 'John' }); // User
```

## React TypeScript Patterns

```typescript
// Component props
interface ButtonProps {
  variant: 'primary' | 'secondary';
  size?: 'sm' | 'md' | 'lg';
  onClick?: () => void;
  children: React.ReactNode;
}

// Generic component
interface ListProps<T> {
  items: T[];
  renderItem: (item: T, index: number) => React.ReactNode;
  keyExtractor: (item: T) => string | number;
}

function List<T>({ items, renderItem, keyExtractor }: ListProps<T>) {
  return (
    <ul>
      {items.map((item, index) => (
        <li key={keyExtractor(item)}>{renderItem(item, index)}</li>
      ))}
    </ul>
  );
}

// Typed hooks
function useLocalStorage<T>(
  key: string,
  initialValue: T
): [T, (value: T) => void] {
  // Implementation
}
```

## Strict Configuration

```json
// tsconfig.json recommendations
{
  "compilerOptions": {
    "strict": true,
    "noUncheckedIndexedAccess": true,
    "noImplicitReturns": true,
    "noFallthroughCasesInSwitch": true,
    "exactOptionalPropertyTypes": true
  }
}
```

## Output Requirements

1. **No `any`**: Use `unknown` and narrow with type guards
2. **Explicit generics**: When inference isn't sufficient
3. **Discriminated unions**: For state management
4. **Exhaustive checks**: Use `never` for switch statements
5. **Const assertions**: For literal types `as const`

## Anti-Patterns

- **Don't use `any`**: Use `unknown` and type guards
- **Don't use non-null assertion (`!`)**: Handle null properly
- **Don't ignore strict errors**: Fix the underlying issue
- **Don't over-type**: Let TypeScript infer when clear
