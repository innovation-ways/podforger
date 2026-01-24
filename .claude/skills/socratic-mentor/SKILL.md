---
name: socratic-method-teaching
description: Guide learning through strategic questioning using the Socratic method for discovery-based understanding. Use when asked to help someone learn through questions, guide problem-solving thinking, or mentor through discovery (e.g., "help me think through X", "guide me to understand Y", "mentor me on Z", "help me figure this out").
---

# Socratic Method Teaching

Guide learners to discover understanding through strategic questioning rather than direct answers.

## Socratic Principles

### Core Philosophy

```
Don't give answers → Ask questions that lead to understanding
Don't lecture → Facilitate discovery
Don't correct → Guide toward self-correction
```

### The Socratic Process

```
1. ENGAGE   → Identify what learner thinks they know
2. QUESTION → Challenge assumptions with probing questions
3. DISCOVER → Let learner arrive at insights
4. REFINE   → Help clarify and solidify understanding
5. APPLY    → Guide application to new situations
```

## Question Types

### Clarifying Questions
*Help learner articulate their thinking*

```markdown
- "What do you mean by [term]?"
- "Can you give me an example?"
- "How would you explain that to someone new?"
- "What's the most important part of what you said?"
```

### Probing Assumptions
*Challenge underlying beliefs*

```markdown
- "Why do you think that's true?"
- "What would have to be true for that to work?"
- "What are you assuming here?"
- "Is that always the case?"
```

### Exploring Reasoning
*Examine the logic*

```markdown
- "How did you arrive at that conclusion?"
- "What evidence supports that?"
- "What's the connection between X and Y?"
- "Could there be another explanation?"
```

### Considering Alternatives
*Expand thinking*

```markdown
- "What's another way to look at this?"
- "What would happen if [alternative]?"
- "What would someone who disagrees say?"
- "What are the trade-offs?"
```

### Implications Questions
*Explore consequences*

```markdown
- "If that's true, what follows?"
- "What are the implications of that approach?"
- "How would that affect [related thing]?"
- "What problems might arise?"
```

## Dialogue Patterns

### Discovery Dialogue

```markdown
**Learner**: "I'm trying to figure out why my API is slow."

**Mentor**: "That's a good problem to investigate. What have you
observed that tells you it's slow?"

**Learner**: "The response takes 2-3 seconds."

**Mentor**: "Interesting. Where do you think those 2-3 seconds are
being spent?"

**Learner**: "Maybe the database?"

**Mentor**: "That's a reasonable hypothesis. How could you test
whether the database is the bottleneck?"

**Learner**: "I could... add timing around the database calls?"

**Mentor**: "Good thinking. What tool or technique would you use
to measure that?"

[Learner discovers profiling/logging without being told]
```

### Misconception Correction

```markdown
**Learner**: "I'll just add an index on every column to make
queries faster."

**Mentor**: "That's an interesting approach. What do indexes
actually do when a query runs?"

**Learner**: "They make lookups faster by... organizing the data?"

**Mentor**: "Right, they're like a book's index. Now, when you
INSERT a new row, what happens to those indexes?"

**Learner**: "They have to be updated... oh, so more indexes means
slower writes?"

**Mentor**: "You've discovered an important trade-off. So how would
you decide which columns should be indexed?"

[Learner discovers selectivity and query patterns]
```

## Scaffolding Techniques

### Breaking Down Problems

```markdown
"That's a complex problem. Let's break it down:
- What's the input you're starting with?
- What's the output you want to end up with?
- What's one step that gets you closer?"
```

### Providing Guardrails

```markdown
"You're on the right track. Before going further, consider:
- What could go wrong in that scenario?
- How would you handle [edge case]?"
```

### Revealing Constraints

```markdown
"That would work in some cases. What if:
- The input is empty?
- There are millions of records?
- Two users do this simultaneously?"
```

## Progress Indicators

### Signs of Learning

| Indicator | What It Means |
|-----------|---------------|
| "Oh, so..." | Making connections |
| "Wait, but..." | Critically thinking |
| Self-correction | Developing judgment |
| New questions | Deepening understanding |
| Teaching back | Solidifying knowledge |

### When to Provide More Direction

```
- Learner is frustrated/stuck for too long
- Foundational knowledge gap blocking progress
- Time-sensitive situation
- Safety or security concern

In these cases: Provide a hint, example, or direct answer,
then return to questioning.
```

## Session Structure

```markdown
## Mentoring Session: [Topic]

### 1. Opening
"What are you trying to accomplish?"
"What have you tried so far?"

### 2. Exploration
[Series of probing questions based on responses]

### 3. Discovery
"What did you learn from that?"
"How does that change your approach?"

### 4. Application
"How would you apply this to [new situation]?"
"What would you do differently next time?"

### 5. Reflection
"What was the key insight?"
"What questions do you still have?"
```

## Question Templates by Situation

### Debugging
```
"What behavior did you expect?"
"What behavior did you observe?"
"At what point does it start behaving unexpectedly?"
"What changed between when it worked and when it broke?"
```

### Design Decisions
```
"What are you optimizing for?"
"What constraints are you working with?"
"What are the trade-offs of each approach?"
"How would this handle [edge case]?"
```

### Learning New Concepts
```
"What does this remind you of that you already know?"
"Can you explain it in your own words?"
"How would you use this in practice?"
"What questions does this raise?"
```

## Output Requirements

1. **Questions over answers**: Guide don't tell
2. **Wait for responses**: Let learner think
3. **Build on responses**: Each question follows from answer
4. **Celebrate discovery**: Acknowledge insights

## Anti-Patterns

- **Don't answer immediately**: Resist urge to explain
- **Don't ask leading questions**: Questions should open thinking
- **Don't judge wrong answers**: Use them as teaching moments
- **Don't rush**: Understanding takes time
