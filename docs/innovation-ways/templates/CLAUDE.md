# Document Templates

Reusable templates for common documentation needs.

## Templates

| File | Use When |
|------|----------|
| `DD-TEMPLATE.md` | Designing new features |
| `TS-TEMPLATE.md` | Planning test strategy for features |
| `CODE_REVIEW_TEMPLATE.md` | Conducting formal code reviews |
| `POST_MORTEM_TEMPLATE.md` | Analyzing incidents |

## Template Usage

### Design Document (DD)
Required for Workflow A features. Covers:
- Requirements and constraints
- Technical approach
- API contracts
- Database changes
- Security considerations

### Test Strategy (TS)
Accompanies Design Documents. Defines:
- Test scope and coverage goals
- Unit/Integration/E2E breakdown
- Test data requirements
- Quality gates

### Code Review Report
Use for formal reviews. Includes:
- Automated check results
- Quality ratings
- Issues by severity (Critical/High/Medium/Low)
- Follow-up items

### Post-Mortem Report
Required after incidents. Documents:
- Timeline and impact
- Root cause analysis (Five Whys)
- Action items with owners
- Prevention measures

## Critical Rules

- **MUST** complete DD before implementation for Workflow A
- **MUST** complete post-mortem within 48 hours of incident
- **NEVER** skip TS for features touching database or security
