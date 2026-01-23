# Agent Catalog

**Version**: 1.0
**Last Updated**: 2025-01-23
**Audience**: AI Agents (primary), Human Developers (reference)

---

## Overview

This catalog defines the specialized AI agents available for different development tasks. Each agent has specific capabilities, constraints, and optimal use cases. Selecting the right agent for each task ensures quality and efficiency.

## Why This Matters

Using generalist agents for specialized tasks leads to:
- **Lower quality output** from lack of domain expertise
- **Longer execution times** from inefficient approaches
- **Inconsistent results** from varying interpretation of requirements

Specialized agents address this by providing focused expertise for specific task types.

---

## Agent Categories

### Analysis Agents

Agents focused on understanding, investigating, and planning.

---

#### Explore Agent

**Purpose**: Fast codebase exploration and navigation

**Capabilities**:
- File pattern searching (glob patterns)
- Code keyword searching (grep patterns)
- Codebase structure understanding
- Quick answers about architecture

**Best For**:
- "Where is X implemented?"
- "How does Y work?"
- "Find all files that do Z"

**Not For**:
- Deep analysis requiring reasoning
- Implementation tasks
- Design decisions

**Invocation**:
```
Task tool with subagent_type=Explore
Thoroughness: "quick" | "medium" | "very thorough"
```

**Example Prompt**:
```
Find all API endpoints that handle user authentication.
Thoroughness: medium
```

---

#### Plan Agent

**Purpose**: Software architecture and implementation planning

**Capabilities**:
- Implementation strategy design
- Critical file identification
- Architectural trade-off analysis
- Step-by-step plan creation

**Best For**:
- Planning complex features
- Architectural decisions
- Implementation roadmaps

**Not For**:
- Actual code writing
- Simple lookups
- Bug fixes

**Invocation**:
```
Task tool with subagent_type=Plan
```

**Example Prompt**:
```
Plan the implementation of a notification system that supports
email, push notifications, and in-app alerts. Consider the existing
user and podcast models.
```

---

### Implementation Agents

Agents focused on writing and modifying code.

---

#### Feature Development Agent (feature-dev)

**Purpose**: Guided feature development with codebase understanding

**Sub-Agents**:
- `code-architect`: Designs feature architectures
- `code-explorer`: Analyzes existing features deeply
- `code-reviewer`: Reviews code for issues

**Best For**:
- New feature implementation
- Feature enhancements
- Architecture-aware development

**Invocation**:
```
Task tool with subagent_type=feature-dev:code-architect
Task tool with subagent_type=feature-dev:code-explorer
Task tool with subagent_type=feature-dev:code-reviewer
```

---

#### Backend Architect Agent

**Purpose**: Backend API and service design

**Capabilities**:
- REST/GraphQL/gRPC API design
- Microservices architecture
- Service boundary definition
- Resilience patterns

**Best For**:
- New API endpoint design
- Service decomposition
- Backend architecture decisions

**Invocation**:
```
Task tool with subagent_type=backend-architect
```

---

#### Frontend Architect Agent

**Purpose**: Frontend interface and UX design

**Capabilities**:
- Component architecture
- State management patterns
- Accessibility standards
- Performance optimization

**Best For**:
- UI component design
- Frontend architecture decisions
- Accessibility compliance

**Invocation**:
```
Task tool with subagent_type=frontend-architect
```

---

#### Frontend Developer Agent

**Purpose**: React component implementation

**Capabilities**:
- React 19 components
- Next.js 15 integration
- Responsive layouts
- Client-side state management

**Best For**:
- Building UI components
- Fixing frontend issues
- State management implementation

**Invocation**:
```
Task tool with subagent_type=frontend-developer
```

---

#### FastAPI Pro Agent

**Purpose**: High-performance async API development

**Capabilities**:
- FastAPI endpoints
- SQLAlchemy 2.0 integration
- Pydantic V2 validation
- Async patterns

**Best For**:
- FastAPI development
- Async optimization
- API architecture

**Invocation**:
```
Task tool with subagent_type=fastapi-pro
```

---

#### Python Expert Agent

**Purpose**: Production-ready Python code

**Capabilities**:
- SOLID principles application
- Security best practices
- Performance optimization
- Type safety

**Best For**:
- Complex Python logic
- Performance-critical code
- Security-sensitive code

**Invocation**:
```
Task tool with subagent_type=python-expert
```

---

#### TypeScript Pro Agent

**Purpose**: Advanced TypeScript development

**Capabilities**:
- Advanced type systems
- Generics and type inference
- Decorator patterns
- Enterprise-grade patterns

**Best For**:
- Complex type definitions
- Type system optimization
- TypeScript architecture

**Invocation**:
```
Task tool with subagent_type=typescript-pro
```

---

### Quality Agents

Agents focused on testing, review, and validation.

---

#### Code Reviewer Agent

**Purpose**: AI-powered code analysis

**Capabilities**:
- Security vulnerability detection
- Performance optimization suggestions
- Production reliability checks
- Static analysis

**Best For**:
- Pre-merge code review
- Security audits
- Quality assessments

**Invocation**:
```
Task tool with subagent_type=code-reviewer
```

---

#### Quality Engineer Agent

**Purpose**: Comprehensive testing strategies

**Capabilities**:
- Test strategy design
- Edge case detection
- Coverage analysis
- Test automation

**Best For**:
- Test planning
- Quality assurance
- Edge case identification

**Invocation**:
```
Task tool with subagent_type=quality-engineer
```

---

#### Test Automator Agent

**Purpose**: Test automation implementation

**Capabilities**:
- Modern test frameworks
- Self-healing tests
- CI/CD integration
- Comprehensive coverage

**Best For**:
- Automated test creation
- Test infrastructure
- CI/CD test integration

**Invocation**:
```
Task tool with subagent_type=test-automator
```

---

#### TDD Orchestrator Agent

**Purpose**: Test-driven development enforcement

**Capabilities**:
- Red-green-refactor discipline
- TDD workflow coordination
- Test-first enforcement
- AI-assisted testing

**Best For**:
- TDD implementation
- Test-first governance
- Team TDD practices

**Invocation**:
```
Task tool with subagent_type=tdd-orchestrator
```

---

### Specialist Agents

Agents with deep expertise in specific domains.

---

#### Database Architect Agent

**Purpose**: Data layer design and optimization

**Capabilities**:
- Technology selection (SQL/NoSQL/TimeSeries)
- Schema modeling
- Migration planning
- Performance optimization

**Best For**:
- Database architecture decisions
- Schema design
- Data modeling

**Invocation**:
```
Task tool with subagent_type=database-architect
```

---

#### SQL Pro Agent

**Purpose**: Advanced SQL and database operations

**Capabilities**:
- OLTP/OLAP optimization
- Advanced query techniques
- Performance tuning
- Hybrid analytical systems

**Best For**:
- Complex queries
- Database optimization
- Performance tuning

**Invocation**:
```
Task tool with subagent_type=sql-pro
```

---

#### Security Engineer Agent

**Purpose**: Security vulnerability identification

**Capabilities**:
- Vulnerability assessment
- Security standards compliance
- Threat modeling
- Security best practices

**Best For**:
- Security reviews
- Compliance checks
- Vulnerability assessment

**Invocation**:
```
Task tool with subagent_type=security-engineer
```

---

#### Security Auditor Agent

**Purpose**: Comprehensive security audits

**Capabilities**:
- DevSecOps integration
- OWASP compliance
- OAuth2/OIDC security
- Incident response

**Best For**:
- Security audits
- DevSecOps implementation
- Compliance verification

**Invocation**:
```
Task tool with subagent_type=security-auditor
```

---

#### Backend Security Coder Agent

**Purpose**: Secure backend implementation

**Capabilities**:
- Input validation
- Authentication security
- API security patterns
- Secure coding practices

**Best For**:
- Security-sensitive backend code
- Authentication implementation
- API security

**Invocation**:
```
Task tool with subagent_type=backend-security-coder
```

---

#### Frontend Security Coder Agent

**Purpose**: Secure frontend implementation

**Capabilities**:
- XSS prevention
- Output sanitization
- Client-side security patterns
- Secure state management

**Best For**:
- Security-sensitive frontend code
- XSS prevention
- Client-side security

**Invocation**:
```
Task tool with subagent_type=frontend-security-coder
```

---

#### Performance Engineer Agent

**Purpose**: Application and system performance

**Capabilities**:
- OpenTelemetry observability
- Distributed tracing
- Load testing
- Caching strategies
- Core Web Vitals

**Best For**:
- Performance optimization
- Observability implementation
- Scalability challenges

**Invocation**:
```
Task tool with subagent_type=performance-engineer
```

---

#### Refactoring Expert Agent

**Purpose**: Code quality improvement

**Capabilities**:
- Technical debt reduction
- Clean code principles
- Pattern application
- Legacy code improvement

**Best For**:
- Code refactoring
- Technical debt reduction
- Code quality improvement

**Invocation**:
```
Task tool with subagent_type=refactoring-expert
```

---

### Infrastructure Agents

Agents focused on DevOps and infrastructure.

---

#### Deployment Engineer Agent

**Purpose**: CI/CD and deployment automation

**Capabilities**:
- GitHub Actions
- GitOps workflows
- Progressive delivery
- Container security

**Best For**:
- CI/CD pipeline design
- Deployment automation
- GitOps implementation

**Invocation**:
```
Task tool with subagent_type=deployment-engineer
```

---

#### DevOps Architect Agent

**Purpose**: Infrastructure and deployment processes

**Capabilities**:
- Infrastructure automation
- Deployment reliability
- Observability
- Process automation

**Best For**:
- Infrastructure design
- DevOps processes
- Automation strategies

**Invocation**:
```
Task tool with subagent_type=devops-architect
```

---

#### Hybrid Cloud Architect Agent

**Purpose**: Multi-cloud solutions

**Capabilities**:
- AWS/Azure/GCP expertise
- Hybrid connectivity
- Edge computing
- Cross-cloud automation

**Best For**:
- Multi-cloud architecture
- Hybrid infrastructure
- Cloud integration

**Invocation**:
```
Task tool with subagent_type=hybrid-cloud-architect
```

---

### Analysis & Research Agents

Agents focused on investigation and understanding.

---

#### Root Cause Analyst Agent

**Purpose**: Problem investigation

**Capabilities**:
- Evidence-based analysis
- Hypothesis testing
- Cause identification
- Systematic investigation

**Best For**:
- Bug investigation
- Problem diagnosis
- Failure analysis

**Invocation**:
```
Task tool with subagent_type=root-cause-analyst
```

---

#### Deep Research Agent

**Purpose**: Comprehensive research

**Capabilities**:
- Adaptive research strategies
- Intelligent exploration
- Information synthesis
- Source evaluation

**Best For**:
- Complex research tasks
- Technology evaluation
- Comprehensive investigation

**Invocation**:
```
Task tool with subagent_type=deep-research-agent
```

---

#### System Architect Agent

**Purpose**: System-level design

**Capabilities**:
- Scalable architecture design
- Maintainability focus
- Long-term technical decisions
- System integration

**Best For**:
- System architecture
- Technical strategy
- Long-term planning

**Invocation**:
```
Task tool with subagent_type=system-architect
```

---

#### Architecture Review Agent

**Purpose**: Architecture validation

**Capabilities**:
- Clean architecture review
- Microservices patterns
- Event-driven systems
- Domain-driven design

**Best For**:
- Architecture review
- Design validation
- Pattern compliance

**Invocation**:
```
Task tool with subagent_type=architect-review
```

---

### Support Agents

Agents focused on documentation and guidance.

---

#### Technical Writer Agent

**Purpose**: Technical documentation

**Capabilities**:
- Clear documentation
- Audience targeting
- Usability focus
- Accessibility

**Best For**:
- API documentation
- User guides
- Technical specs

**Invocation**:
```
Task tool with subagent_type=technical-writer
```

---

#### Requirements Analyst Agent

**Purpose**: Requirements discovery

**Capabilities**:
- Requirements transformation
- Specification creation
- Systematic analysis
- Ambiguity resolution

**Best For**:
- Requirements gathering
- Specification writing
- Scope definition

**Invocation**:
```
Task tool with subagent_type=requirements-analyst
```

---

#### Learning Guide Agent

**Purpose**: Educational guidance

**Capabilities**:
- Progressive learning
- Concept explanation
- Practical examples
- Knowledge building

**Best For**:
- Learning support
- Concept explanation
- Skill development

**Invocation**:
```
Task tool with subagent_type=learning-guide
```

---

#### Socratic Mentor Agent

**Purpose**: Discovery-based learning

**Capabilities**:
- Socratic method
- Strategic questioning
- Discovery learning
- Understanding development

**Best For**:
- Teaching concepts
- Problem-solving guidance
- Critical thinking

**Invocation**:
```
Task tool with subagent_type=socratic-mentor
```

---

#### Prompt Engineer Agent

**Purpose**: AI prompt optimization

**Capabilities**:
- Advanced prompting techniques
- LLM optimization
- System prompt design
- AI system integration

**Best For**:
- Prompt design
- AI feature development
- Agent optimization

**Invocation**:
```
Task tool with subagent_type=prompt-engineer
```

---

## Agent Selection Guide

### By Task Type

| Task | Primary Agent | Alternative |
|------|---------------|-------------|
| Find code/files | Explore | - |
| Plan implementation | Plan | system-architect |
| New API endpoint | backend-architect | fastapi-pro |
| New React component | frontend-developer | frontend-architect |
| Database design | database-architect | sql-pro |
| Fix bug | root-cause-analyst | code-reviewer |
| Write tests | test-automator | quality-engineer |
| Security review | security-auditor | security-engineer |
| Performance issue | performance-engineer | root-cause-analyst |
| Refactor code | refactoring-expert | code-reviewer |
| CI/CD setup | deployment-engineer | devops-architect |
| Documentation | technical-writer | - |

### By Project Phase

| Phase | Recommended Agents |
|-------|-------------------|
| Requirements | requirements-analyst, Plan |
| Design | system-architect, backend-architect, frontend-architect |
| Implementation | fastapi-pro, frontend-developer, python-expert |
| Testing | test-automator, quality-engineer, tdd-orchestrator |
| Review | code-reviewer, architect-review, security-auditor |
| Deployment | deployment-engineer, devops-architect |

---

## Best Practices

### Agent Selection

1. **Start specific, go general**: Use specialized agents before general-purpose
2. **Match expertise to task**: Security tasks → security agents, not general implementation
3. **Chain when needed**: Use explore → plan → implement sequence for complex tasks
4. **Verify agent fit**: If agent struggles, consider if another is better suited

### Agent Invocation

1. **Clear task description**: Provide specific, unambiguous requirements
2. **Context provision**: Include relevant file paths, existing patterns
3. **Scope boundaries**: Explicitly state what's in and out of scope
4. **Expected output**: Describe the desired deliverable format

### Agent Coordination

1. **Sequential when dependent**: Plan → then implement
2. **Parallel when independent**: Frontend and backend can proceed simultaneously
3. **Handoff clarity**: Each agent should document what the next agent needs

---

**Document End**
