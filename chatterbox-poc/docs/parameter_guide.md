# Parameter Guide: Chatterbox TTS

Detailed explanation of all generation parameters and their effects on output quality.

## Parameter Overview

| Parameter | Range | Default | Impact |
|-----------|-------|---------|--------|
| Exaggeration | 0.25 - 2.0 | 0.5 | Voice expressiveness |
| CFG/Pace | 0.0 - 1.0 | 0.3 | Speaking rate/adherence |
| Temperature | 0.05 - 5.0 | 0.8 | Output variability |
| Seed | 0+ | 0 | Reproducibility |
| min_p | 0.0 - 1.0 | 0.05 | Token filtering |
| top_p | 0.0 - 1.0 | 1.0 | Nucleus sampling |
| Repetition Penalty | 1.0 - 2.0 | 1.2 | Reduce repetition |

---

## Exaggeration

**Range**: 0.25 - 2.0
**Default**: 0.5
**Affects**: Voice expressiveness, emotion intensity

### How It Works
Controls the emotion/expressiveness scaling factor in the T3 model. Higher values amplify the emotional characteristics extracted from the reference audio.

### Value Guide

| Value | Effect | Best For |
|-------|--------|----------|
| 0.25 | Very subdued, monotone | Formal narration, documentation |
| 0.5 | Neutral, balanced | General conversation, interviews |
| 0.7 | Slightly expressive | Engaging content, storytelling |
| 1.0 | Notably expressive | Entertainment, dynamic content |
| 1.5+ | Highly dramatic | Extreme use cases (may be unstable) |

### Examples
```
Exaggeration 0.3: "This is amazing." → Flat, matter-of-fact delivery
Exaggeration 0.5: "This is amazing." → Natural enthusiasm
Exaggeration 0.8: "This is amazing." → Clear excitement
Exaggeration 1.2: "This is amazing." → Very animated (use carefully)
```

### Recommendations
- **Start at 0.5** and adjust based on content
- **Expressive content** (excitement, storytelling): Try 0.6-0.8
- **Professional content** (news, documentation): Try 0.3-0.5
- **Avoid > 1.0** unless specifically testing - can cause instability

---

## CFG/Pace (Classifier-Free Guidance Weight)

**Range**: 0.0 - 1.0
**Default**: 0.3
**Affects**: Speaking pace, style adherence

### How It Works
CFG weight controls how strongly the model adheres to the conditioning (text and voice prompt) vs. generating freely. Higher values = stricter adherence, often slower/more deliberate speech.

### Value Guide

| Value | Effect | Best For |
|-------|--------|----------|
| 0.0 | Fast, free-flowing | Quick reactions, casual speech |
| 0.3 | Natural pace | Most content |
| 0.5 | Deliberate pace | Clear enunciation, presentations |
| 0.7+ | Slow, precise | Formal readings, emphasis |

### Interaction with Exaggeration
- **High exaggeration + Low CFG**: Fast, energetic delivery
- **High exaggeration + High CFG**: Slow, dramatic delivery
- **Low exaggeration + Low CFG**: Quick, subdued delivery
- **Low exaggeration + High CFG**: Measured, neutral delivery

### Recommendations
- **For fast speakers**: Lower to 0.2-0.3
- **For clear enunciation**: Raise to 0.4-0.5
- **If reference audio is fast**: Lower CFG to compensate
- **For dramatic pauses**: Higher CFG + careful punctuation

---

## Temperature

**Range**: 0.05 - 5.0
**Default**: 0.8
**Affects**: Output variability, creativity

### How It Works
Temperature controls the randomness in token selection during generation. Higher temperature = more varied/creative outputs but potentially less coherent.

### Value Guide

| Value | Effect | Best For |
|-------|--------|----------|
| 0.05-0.3 | Very deterministic | Consistent, repeatable output |
| 0.5-0.7 | Low variability | Reliable production use |
| 0.8 | Balanced (default) | General use |
| 1.0-1.5 | More varied | Creative exploration |
| 2.0+ | Highly random | Experimental only |

### Recommendations
- **Production use**: 0.6-0.9 for reliable quality
- **Consistency needed**: Lower to 0.5-0.7
- **Same text, different takes**: Use different seeds at temp 0.8
- **Avoid > 1.5** in production - quality degrades

---

## Random Seed

**Range**: 0+
**Default**: 0 (random)
**Affects**: Reproducibility

### How It Works
Sets the random number generator seed for deterministic output. Same seed + same parameters = identical output.

### Usage

| Seed | Behavior |
|------|----------|
| 0 | Random seed each generation |
| 1+ | Fixed seed for reproducibility |

### Use Cases
- **Testing**: Fixed seed for A/B comparisons
- **Production**: Random (0) for natural variation
- **Debugging**: Fixed seed to reproduce issues
- **Multiple takes**: Try seeds 1, 2, 3, etc. and pick best

### Example Workflow
```python
# Generate multiple takes of the same line
for seed in range(1, 6):
    wav = generate(text, seed=seed)
    # Compare and pick the best one
```

---

## min_p (Minimum Probability)

**Range**: 0.0 - 1.0
**Default**: 0.05
**Affects**: Token filtering threshold

### How It Works
Filters out tokens with probability below `min_p * max_probability`. This is a newer sampling technique that adapts to the confidence of the model.

### Value Guide

| Value | Effect |
|-------|--------|
| 0.0 | Disabled (use top_p only) |
| 0.02-0.05 | Light filtering |
| 0.05-0.1 | Moderate filtering (recommended) |
| 0.1+ | Aggressive filtering |

### Advantages over top_p
- **Adapts to confidence**: When model is certain, more filtering; when uncertain, more options
- **Better with high temperature**: Handles temperature scaling better than top_p
- **Recommended approach**: Use min_p and disable top_p (set to 1.0)

### Recommendations
- **Default combo**: min_p=0.05, top_p=1.0
- **More varied output**: Lower min_p to 0.02
- **More focused output**: Raise min_p to 0.08-0.1

---

## top_p (Nucleus Sampling)

**Range**: 0.0 - 1.0
**Default**: 1.0 (disabled)
**Affects**: Token selection pool

### How It Works
Considers only the smallest set of tokens whose cumulative probability exceeds `top_p`. Lower values = fewer tokens considered.

### Value Guide

| Value | Effect |
|-------|--------|
| 1.0 | Disabled (consider all tokens) |
| 0.9 | Light filtering |
| 0.8 | Moderate filtering (original default) |
| 0.5-0.7 | Aggressive filtering |

### Interaction with min_p
When both are active, filtering is combined. The recommended approach is:
- **Modern setup**: min_p=0.05, top_p=1.0 (disable top_p)
- **Classic setup**: min_p=0.0, top_p=0.8

### Recommendations
- **Keep at 1.0** (disabled) when using min_p
- If using top_p instead: 0.8-0.9 is typical range
- Don't use aggressive values for both simultaneously

---

## Repetition Penalty

**Range**: 1.0 - 2.0
**Default**: 1.2
**Affects**: Token repetition frequency

### How It Works
Penalizes tokens that have already appeared, reducing repetitive patterns. Applied multiplicatively to logits.

### Value Guide

| Value | Effect |
|-------|--------|
| 1.0 | No penalty (repetition allowed) |
| 1.1 | Light penalty |
| 1.2 | Moderate penalty (default) |
| 1.3-1.5 | Strong penalty |
| 1.5+ | Very strong (may hurt quality) |

### When to Adjust
- **Repetitive output**: Increase to 1.3-1.4
- **Stilted/unnatural speech**: Decrease to 1.1
- **Long-form content**: May need higher (1.3+)
- **Short phrases**: Lower is usually fine (1.1-1.2)

### Recommendations
- **Start at 1.2** for most content
- **Increase if** you hear repeated words/phrases
- **Decrease if** speech sounds choppy or unnatural
- **Don't exceed 1.5** unless specifically addressing severe repetition

---

## Parameter Presets

### Preset: Standard Podcast
```json
{
  "exaggeration": 0.5,
  "cfg_weight": 0.3,
  "temperature": 0.8,
  "seed": 0,
  "min_p": 0.05,
  "top_p": 1.0,
  "repetition_penalty": 1.2
}
```
Balanced settings for natural conversation.

### Preset: Energetic/Excited
```json
{
  "exaggeration": 0.7,
  "cfg_weight": 0.2,
  "temperature": 0.9,
  "seed": 0,
  "min_p": 0.05,
  "top_p": 1.0,
  "repetition_penalty": 1.2
}
```
More animated delivery with faster pace.

### Preset: Professional/Formal
```json
{
  "exaggeration": 0.35,
  "cfg_weight": 0.5,
  "temperature": 0.7,
  "seed": 0,
  "min_p": 0.05,
  "top_p": 1.0,
  "repetition_penalty": 1.15
}
```
Measured, clear delivery for business content.

### Preset: Dramatic/Storytelling
```json
{
  "exaggeration": 0.8,
  "cfg_weight": 0.4,
  "temperature": 0.85,
  "seed": 0,
  "min_p": 0.05,
  "top_p": 1.0,
  "repetition_penalty": 1.25
}
```
Expressive delivery with deliberate pacing.

### Preset: Consistent/Reproducible
```json
{
  "exaggeration": 0.5,
  "cfg_weight": 0.3,
  "temperature": 0.6,
  "seed": 42,
  "min_p": 0.08,
  "top_p": 1.0,
  "repetition_penalty": 1.2
}
```
Low variability for consistent output.

---

## Troubleshooting

### Issue: Speech too fast
- Increase `cfg_weight` to 0.4-0.5
- Slightly increase `exaggeration` to 0.55-0.6

### Issue: Speech too slow
- Decrease `cfg_weight` to 0.2-0.25
- Ensure reference audio isn't from a slow speaker

### Issue: Monotone output
- Increase `exaggeration` to 0.6-0.7
- Use a more expressive reference audio sample

### Issue: Unstable/glitchy audio
- Reduce `exaggeration` (stay below 1.0)
- Lower `temperature` to 0.6-0.7
- Increase `repetition_penalty` to 1.3

### Issue: Repeated words/phrases
- Increase `repetition_penalty` to 1.3-1.4
- Slightly increase `temperature` to 0.85-0.9

### Issue: Output varies too much
- Lower `temperature` to 0.6-0.7
- Increase `min_p` to 0.08-0.1
- Use a fixed `seed`

### Issue: Output too predictable
- Increase `temperature` to 0.9-1.0
- Lower `min_p` to 0.02-0.03
- Use `seed=0` for random variation
