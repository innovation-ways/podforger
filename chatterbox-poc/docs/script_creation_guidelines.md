# Script Creation Guidelines

How to write effective multi-speaker scripts for Chatterbox TTS podcast generation.

## Script Format Specification

### Basic Format
Each line of dialogue must follow this pattern:
```
Speaker N: [dialogue text]
```

Where:
- `Speaker` is the literal keyword (case-sensitive)
- `N` is a number from 0-3 (supporting up to 4 speakers)
- `:` separates the speaker identifier from the text
- Dialogue text follows after a single space

### Example Script (2 Speakers)
```
Speaker 0: Welcome to Tech Talk! I'm your host, and today we're discussing AI.
Speaker 1: Thanks for having me. I'm excited to share what we've learned.
Speaker 0: Let's start with the basics. What makes this technology different?
Speaker 1: Great question. The key innovation is in how it handles context.
Speaker 0: That's fascinating. Can you give us a practical example?
Speaker 1: Sure. Imagine you're building a voice assistant...
```

### Example Script (3 Speakers)
```
Speaker 0: Welcome everyone! Today we have two experts joining us.
Speaker 1: Hi, glad to be here representing the research side.
Speaker 2: And I'm here to talk about practical applications.
Speaker 0: Let's dive right in. What are the biggest challenges?
Speaker 1: From a research perspective, data quality is critical.
Speaker 2: And from implementation, it's latency and reliability.
Speaker 0: How do you balance those competing concerns?
```

### Example Script (4 Speakers)
```
Speaker 0: Welcome to our panel discussion on the future of audio AI.
Speaker 1: Thanks for organizing this. Important topic.
Speaker 2: Agreed. Lots of rapid developments lately.
Speaker 3: Looking forward to sharing our team's perspective.
Speaker 0: Let's go around the table. Speaker 1, what trends do you see?
Speaker 1: The convergence of text and audio models is remarkable.
Speaker 0: Speaker 2, your thoughts?
Speaker 2: I'd add that real-time processing is becoming standard.
Speaker 0: And Speaker 3?
Speaker 3: Democratization is the big story. Open source is changing everything.
```

## Speaker Naming Conventions

### Voice File Mapping
Each speaker number maps to a voice reference file:

| Script | Voice File | Typical Role |
|--------|------------|--------------|
| `Speaker 0` | `speaker_0.wav` | Host/Interviewer |
| `Speaker 1` | `speaker_1.wav` | Primary Guest |
| `Speaker 2` | `speaker_2.wav` | Secondary Guest |
| `Speaker 3` | `speaker_3.wav` | Tertiary Guest |

### Custom Mapping
The API allows custom voice mapping:
```json
{
  "voice_mapping": {
    "0": "host_male.wav",
    "1": "expert_female.wav",
    "2": "analyst_male.wav"
  }
}
```

## Text Formatting Best Practices

### Sentence Length
- **Optimal**: 10-50 words per line
- **Maximum**: ~300 characters per segment (model constraint)
- **Avoid**: Very short lines (<5 words) or very long paragraphs

### Good Example
```
Speaker 0: Let me ask you about the technical challenges you faced during development.
```

### Problematic Examples
```
Speaker 0: Why?                          # Too short - may sound unnatural
Speaker 0: Let me ask you about the...   # 500+ characters - will be truncated
```

### Breaking Long Content
Split long passages into multiple exchanges:

**Instead of:**
```
Speaker 1: The system uses a transformer architecture with 500 million parameters, trained on half a million hours of audio data, and employs a novel attention mechanism that allows for real-time processing while maintaining high quality output across multiple languages.
```

**Use:**
```
Speaker 1: The system uses a transformer architecture with 500 million parameters.
Speaker 0: That's substantial. What about the training data?
Speaker 1: We trained on half a million hours of audio data.
Speaker 0: And the attention mechanism?
Speaker 1: It's novel - allows real-time processing while maintaining high quality.
```

## Punctuation Impact on Speech

### Punctuation Guide

| Punctuation | Effect on Speech |
|-------------|------------------|
| `.` | Natural pause, sentence end |
| `,` | Short pause, continuation |
| `!` | Emphasis, excitement |
| `?` | Rising intonation |
| `-` | Mid-thought pause |
| `...` | Trailing off (use sparingly) |

### Examples
```
Speaker 0: This is incredible!           # Excited delivery
Speaker 0: This is incredible.           # Neutral statement
Speaker 0: This is incredible?           # Questioning/skeptical
Speaker 0: This is... incredible.        # Thoughtful pause
Speaker 0: This is - incredible.         # Mid-sentence emphasis
```

### Punctuation to Avoid
- `;` semicolons (convert to `,` or `.`)
- `:` colons within text (convert to `,` or `-`)
- `—` em dashes (use `-` instead)
- Multiple `!!!` or `???` (use single)

## Segment Length Recommendations

### Timing Estimates
- ~150 words per minute of output
- ~1 second per 2.5 words (approximate)

| Segment Length | Approx. Duration | Use Case |
|----------------|------------------|----------|
| 5-10 words | 2-4 seconds | Quick reactions, interjections |
| 15-30 words | 6-12 seconds | Standard dialogue turn |
| 40-60 words | 16-24 seconds | Longer explanations |
| 60+ words | 25+ seconds | Consider splitting |

### Pacing Variety
Good podcasts vary segment lengths:
```
Speaker 0: What do you think?                                    # 4 words - quick
Speaker 1: That's a great question. Let me explain my perspective on this. The key insight is that we're seeing a fundamental shift in how these systems are designed and deployed.                                           # 30 words - medium
Speaker 0: Interesting.                                          # 1 word - reaction
Speaker 1: And there's more. The implications extend beyond just technology into how we think about communication itself.                # 18 words - medium
```

## Common Issues and Solutions

### Issue: Unnatural Pauses
**Cause**: Missing punctuation
**Solution**: Add commas for natural breath points
```
# Bad
Speaker 0: I think that the technology is really impressive and will change things

# Good
Speaker 0: I think that the technology is really impressive, and will change things.
```

### Issue: Words Run Together
**Cause**: Missing spaces after punctuation
**Solution**: Ensure space after all punctuation
```
# Bad
Speaker 0: Hello,world.How are you?

# Good
Speaker 0: Hello, world. How are you?
```

### Issue: Mispronounced Acronyms
**Cause**: Model reads letters individually
**Solution**: Spell out or hyphenate
```
# May sound wrong
Speaker 0: The API uses REST and JSON.

# Better
Speaker 0: The A-P-I uses REST and JSON.
# Or
Speaker 0: The application programming interface uses REST and JSON.
```

### Issue: Numbers Read Incorrectly
**Cause**: Ambiguous number formatting
**Solution**: Write numbers as words or clarify format
```
# Ambiguous
Speaker 0: We processed 1000000 requests.

# Clear
Speaker 0: We processed one million requests.
# Or
Speaker 0: We processed 1 million requests.
```

## Quality Checklist

Before submitting a script, verify:

- [ ] All lines follow `Speaker N:` format
- [ ] Speaker numbers are consistent (0-3)
- [ ] No segment exceeds ~300 characters
- [ ] Proper punctuation for natural pauses
- [ ] Numbers formatted for clear pronunciation
- [ ] Acronyms clarified if needed
- [ ] Good mix of segment lengths for natural pacing
- [ ] Each speaker has a voice file assigned

## Template: 2-Person Interview

```
Speaker 0: Welcome to [Podcast Name]! I'm [Host Name], and today I'm speaking with [Guest Name].
Speaker 1: Thanks for having me, [Host Name]. Great to be here.
Speaker 0: Let's start with the basics. Can you tell us about your background?
Speaker 1: Of course. I've been working in [field] for [time period]...
Speaker 0: That's fascinating. What drew you to this area?
Speaker 1: [Response about motivation/origin story]
Speaker 0: And what are you working on now?
Speaker 1: [Current project description]
Speaker 0: What challenges have you faced?
Speaker 1: [Challenges and how they were overcome]
Speaker 0: What advice would you give to others in this field?
Speaker 1: [Key advice/takeaways]
Speaker 0: Thanks so much for joining us today!
Speaker 1: My pleasure. Thanks for having me.
Speaker 0: That's all for today. See you next time!
```
