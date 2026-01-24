---
name: system-architecture-design
description: Design scalable system architectures with focus on maintainability and long-term technical decisions. Use when asked to design systems, make architectural decisions, plan system scalability, or evaluate technical strategies (e.g., "design the architecture for X", "how should we scale Y?", "architectural decision for Z").
---

# System Architecture Design

Design scalable, maintainable systems with sound architectural decisions and long-term technical strategy.

## Architecture Principles

### Core Principles

| Principle | Description | Application |
|-----------|-------------|-------------|
| **Separation of Concerns** | Each component has single purpose | Layered architecture |
| **Loose Coupling** | Minimize dependencies between components | Interfaces, events |
| **High Cohesion** | Related functionality together | Domain-driven design |
| **Scalability** | Handle growth without redesign | Horizontal scaling |
| **Resilience** | Continue operating despite failures | Circuit breakers |

### Architecture Decision Framework

```
1. CONTEXT    → What problem are we solving?
2. FORCES     → What constraints and drivers exist?
3. OPTIONS    → What approaches are available?
4. DECISION   → Which option and why?
5. CONSEQUENCES → What are the trade-offs?
```

## System Design Patterns

### Layered Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Presentation Layer                       │
│            (API Controllers, Web UI, CLI)                   │
├─────────────────────────────────────────────────────────────┤
│                    Application Layer                        │
│        (Use Cases, Orchestration, Application Services)     │
├─────────────────────────────────────────────────────────────┤
│                      Domain Layer                           │
│         (Entities, Value Objects, Domain Services)          │
├─────────────────────────────────────────────────────────────┤
│                   Infrastructure Layer                      │
│         (Database, External APIs, Message Queues)           │
└─────────────────────────────────────────────────────────────┘
```

### Microservices Decomposition

```
Decomposition Strategies:
1. By Business Capability (preferred)
   - User Management Service
   - Order Processing Service
   - Inventory Service

2. By Subdomain (DDD)
   - Core Domain → In-house, high investment
   - Supporting Domain → Buy or build
   - Generic Domain → Off-the-shelf

3. By Data Ownership
   - Each service owns its data
   - No shared databases
```

### Event-Driven Architecture

```
┌─────────┐     Event      ┌─────────────┐     Event      ┌─────────┐
│ Service │ ──────────────►│ Event Broker│ ──────────────►│ Service │
│    A    │                │  (Kafka)    │                │    B    │
└─────────┘                └─────────────┘                └─────────┘
                                 │
                                 │ Event
                                 ▼
                           ┌─────────┐
                           │ Service │
                           │    C    │
                           └─────────┘

Benefits:
- Loose coupling
- Scalability
- Audit trail
- Replay capability
```

## Scalability Patterns

### Horizontal vs Vertical Scaling

| Aspect | Horizontal | Vertical |
|--------|------------|----------|
| Approach | Add more machines | Bigger machine |
| Complexity | Higher (distributed) | Lower |
| Cost curve | Linear | Exponential |
| Limits | Practically unlimited | Hardware limits |
| Stateless | Required | Not required |

### Scaling Strategies

```
Read-Heavy Workloads:
├── Read replicas
├── Caching (Redis, CDN)
└── Denormalization

Write-Heavy Workloads:
├── Sharding
├── Queue-based writes
└── Event sourcing

Both:
├── Load balancing
├── Auto-scaling
└── Database optimization
```

### Caching Strategy

```
┌─────────────────────────────────────────────────────────────┐
│                      Cache Hierarchy                        │
├─────────────────────────────────────────────────────────────┤
│ L1: Browser/Client Cache    │ Fastest, limited control    │
│ L2: CDN                     │ Static assets, edge caching │
│ L3: Application Cache       │ Redis, computed results     │
│ L4: Database Query Cache    │ Frequent queries            │
└─────────────────────────────────────────────────────────────┘

Cache Invalidation Strategies:
- TTL (Time-To-Live)
- Event-based invalidation
- Write-through
- Cache-aside
```

## Resilience Patterns

### Circuit Breaker

```
States:
CLOSED → Service healthy, requests pass through
OPEN   → Service unhealthy, fail fast
HALF_OPEN → Testing if service recovered

┌────────┐    failures >= threshold    ┌────────┐
│ CLOSED │ ─────────────────────────► │  OPEN  │
└────────┘                             └────────┘
    ▲                                      │
    │                                      │ timeout
    │                                      ▼
    │        success               ┌───────────┐
    └────────────────────────────  │ HALF_OPEN │
                                   └───────────┘
                    failure ──────────┘
```

### Bulkhead Pattern

```
Isolate components to prevent cascade failures:

┌─────────────────────────────────────────────────┐
│                  Application                     │
├─────────────────┬─────────────────┬─────────────┤
│   Thread Pool   │   Thread Pool   │  Thread Pool│
│   (Critical)    │   (Standard)    │  (Batch)    │
│   10 threads    │   20 threads    │  5 threads  │
├─────────────────┼─────────────────┼─────────────┤
│ Payment Service │ Product Service │ Report Svc  │
└─────────────────┴─────────────────┴─────────────┘

If Report Service fails, Critical/Standard unaffected
```

## Architecture Documentation

### C4 Model

```
Level 1: System Context
- Shows system in environment
- Users and external systems

Level 2: Container Diagram
- Applications, databases
- High-level technology

Level 3: Component Diagram
- Major components within containers
- Responsibilities and interactions

Level 4: Code Diagram (optional)
- Classes, interfaces
- Implementation details
```

### Architecture Decision Record (ADR)

```markdown
# ADR-001: [Decision Title]

## Status
[Proposed | Accepted | Deprecated | Superseded]

## Context
[What is the issue we're addressing?]

## Decision
[What is the change we're making?]

## Consequences
[What are the positive and negative effects?]

## Alternatives Considered
[What other options did we evaluate?]
```

## Output Format

```markdown
## System Architecture: [System Name]

### Overview
[High-level description and goals]

### Architecture Diagram
[C4 or similar diagram]

### Components
| Component | Responsibility | Technology |
|-----------|----------------|------------|

### Data Flow
1. [Step-by-step data flow description]

### Scalability Approach
- Current: [How it handles current load]
- Growth: [How it scales with growth]

### Resilience
- Failure modes identified
- Recovery mechanisms
- SLA targets

### Trade-offs
| Decision | Benefit | Cost |
|----------|---------|------|

### ADRs
- ADR-001: [Key decision 1]
- ADR-002: [Key decision 2]
```

## Anti-Patterns

- **Don't over-engineer**: Complexity has costs
- **Don't ignore operations**: Design for observability
- **Don't assume scale**: Start simple, evolve
- **Don't skip documentation**: Architecture knowledge is critical
