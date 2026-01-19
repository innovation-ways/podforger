# LLM Provider Migration Strategy for PodForger

**Document Version**: 1.0
**Date**: January 2025
**Status**: Draft - Ready for Discussion

---

## Executive Summary

This document analyzes PodForger's LLM requirements, evaluates cloud LLM providers, and provides cost projections and migration recommendations for going live. The key findings are:

1. **Free tiers can cover your needs** - Cerebras offers 1M tokens/day free, which supports up to ~28x current scale at **$0 cost**
2. **LLM costs are negligible even when paying** - Even at 10x current scale, cloud LLM costs would be under $15/month
3. **PodForger's architecture is already cloud-ready** - Multi-provider support exists with minimal code changes needed
4. **Cerebras and Groq emerge as top free tier choices** - Both offer generous free tiers with fast inference

### Quick Decision Matrix

| Your Situation | Recommended Approach | Monthly Cost |
|----------------|---------------------|--------------|
| Low traffic (current scale) | Cerebras free tier | **$0** |
| Growing (10x scale) | Cerebras free tier | **$0** |
| Need reliability/fallback | Cerebras + Groq free | **$0** |
| Very high scale (28x+) | Paid tier (DeepInfra) | ~$3-30 |

---

## Table of Contents

1. [Current State Analysis](#1-current-state-analysis)
2. [Historical Usage Data](#2-historical-usage-data)
3. [LLM Provider Comparison](#3-llm-provider-comparison)
4. [Cost Analysis & Projections](#4-cost-analysis--projections)
5. [Free Tier Analysis](#5-free-tier-analysis) ⭐ **NEW**
6. [Hybrid Architecture Analysis](#6-hybrid-architecture-analysis)
7. [Implementation Impact Assessment](#7-implementation-impact-assessment)
8. [Recommendations](#8-recommendations)
9. [Implementation Roadmap](#9-implementation-roadmap)
10. [Sources & References](#10-sources--references)

---

## 1. Current State Analysis

### 1.1 Current LLM Architecture

PodForger has a **mature, multi-provider LLM integration** with:

| Feature | Status |
|---------|--------|
| Multi-provider support | ✅ Ollama, OpenAI, Anthropic |
| Context-aware selection | ✅ Per-operation configs |
| Priority-based fallback | ✅ Automatic failover |
| Token tracking | ✅ Input/output per operation |
| Cost tracking | ✅ Per-segment and aggregate |
| Prompt management | ✅ Database-driven templates |
| Observability | ✅ Langfuse integration |

### 1.2 Current LLM Operations

| Operation | Usage Context | Description |
|-----------|--------------|-------------|
| Article Classification | `classification` | Determines article relevance for podcasts |
| Script Generation | `script_generation` | Generates episode scripts (6 segment types) |
| Topic Generation | `topic_generation` | Clusters articles into topics |
| Article Summarization | `content_extraction` | Creates podcast-tailored summaries |
| Topic Research | `default` | Generates web search queries |

### 1.3 Current Configuration

All current LLM operations use **local Ollama**:

| Context | Model | Cost |
|---------|-------|------|
| classification | gemma3:4b | $0 (local) |
| script_generation | qwen3:8b | $0 (local) |
| topic_generation | qwen3:8b | $0 (local) |
| content_extraction | qwen3:8b | $0 (local) |
| default | qwen3:8b | $0 (local) |

### 1.4 Supported Providers (Already Implemented)

```python
class LLMProvider(str, enum.Enum):
    OLLAMA = "ollama"
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
```

**Key Files**:
- `backend/app/services/llm_clients/ollama_client.py`
- `backend/app/services/llm_clients/openai_client.py`
- `backend/app/services/llm_clients/anthropic_client.py`
- `backend/app/services/llm_config_selector.py`

---

## 2. Historical Usage Data

### 2.1 Episode Generation Statistics

Based on 153 completed episodes across 13 podcasts:

| Metric | Average | Min | Max |
|--------|---------|-----|-----|
| Articles per episode | 6.58 | 3 | 12 |
| Segments per episode | 5.92 | 1 | 9 |
| Classifications per episode | 19.67 | - | - |

### 2.2 Token Usage - Article Classification

From 3,308 completed classifications:

| Metric | Average | Min | Max |
|--------|---------|-----|-----|
| Input tokens | 1,015 | 318 | 2,893 |
| Output tokens | 115 | 85 | 151 |
| Total tokens | 1,130 | - | - |

**Token Breakdown**:
- Article content: ~900 tokens (avg 3,629 characters / 4)
- Prompt template: ~315 tokens (1,262 characters / 4)

### 2.3 Token Usage - Script Generation

From 1,432 segments with scripts:

| Segment Type | Count | Avg Chars | Est. Output Tokens |
|--------------|-------|-----------|-------------------|
| topic | 434 | 5,710 | ~1,427 |
| news | 216 | 7,484 | ~1,871 |
| intro | 233 | 531 | ~133 |
| outro | 138 | 659 | ~165 |
| main_transition | 129 | 302 | ~75 |
| quick_transition | 282 | 123 | ~31 |

**Per Episode Estimate**:
- Average output tokens: 4,526
- Estimated input tokens: ~2,400 per segment × 6 segments = ~14,400
- Total per episode: ~19,000 tokens

### 2.4 Summary: Tokens Per Episode

| Operation | Input Tokens | Output Tokens | Total |
|-----------|-------------|---------------|-------|
| Classification (~20) | 20,300 | 2,300 | 22,600 |
| Script Generation (~6) | 14,400 | 4,526 | 18,926 |
| **Total per Episode** | **34,700** | **6,826** | **41,526** |

---

## 3. LLM Provider Comparison

### 3.1 Top Providers for PodForger's Use Cases

| Provider | Best For | Pricing Model | JSON Mode |
|----------|----------|---------------|-----------|
| **DeepInfra** | Lowest cost | Per token | ✅ |
| **Groq** | Fastest inference | Per token | ✅ (strict) |
| **Together AI** | Balance/features | Per token | ✅ |
| **Fireworks AI** | Structured outputs | Per token | ✅ (grammar) |
| **OpenRouter** | Flexibility | Meta-provider | Via provider |
| **Cerebras** | Ultra-fast | Per token | ✅ |

### 3.2 Small Model Pricing (7B-8B) - Best for Classification

| Provider | Model | Input/1M | Output/1M |
|----------|-------|----------|-----------|
| **DeepInfra** | Llama 3.1 8B | **$0.03** | **$0.05** |
| Groq | Llama 3.1 8B | ~$0.05 | ~$0.08 |
| Cerebras | Llama 3.1 8B | $0.10 | $0.10 |
| Together AI | Llama 3 8B Lite | $0.10 | $0.10 |
| Fireworks | Small models | $0.10 | $0.10 |

### 3.3 Medium Model Pricing (24B-70B) - Best for Script Generation

| Provider | Model | Input/1M | Output/1M |
|----------|-------|----------|-----------|
| **DeepInfra** | Llama 3.1 70B | $0.23 | $0.40 |
| **Together AI** | Mistral Small 3.1 24B | $0.10 | $0.30 |
| Together AI | Llama 4 Scout 17B | $0.18 | $0.59 |
| Groq | Llama 3.3 70B | $0.59 | $0.79 |
| Cerebras | Llama 3.1 70B | $0.60 | $0.60 |

### 3.4 Speed Comparison

| Provider | Speed (tokens/sec) | Hardware |
|----------|-------------------|----------|
| **Cerebras** | 1,800-3,000+ | Custom Wafer-Scale |
| **Groq** | 1,200+ | Custom LPU |
| Fireworks | 600+ | Optimized GPU |
| Together AI | 300-600 | GPU |
| DeepInfra | 200-400 | GPU |

### 3.5 Free Tiers

| Provider | Free Offer | Rate Limits |
|----------|-----------|-------------|
| **Groq** | Free tier | 14,400 req/day |
| Cerebras | Free tier | Generous |
| Anyscale | $10 credit | No CC required |
| Replicate | $10 credit | Per-second billing |
| Fireworks | $1 credit | Standard |

---

## 4. Cost Analysis & Projections

### 4.1 Cost Per Episode by Provider

Using data: 34,700 input tokens + 6,826 output tokens per episode

| Provider | Model | Input Cost | Output Cost | **Total/Episode** |
|----------|-------|------------|-------------|-------------------|
| **DeepInfra 8B** | Llama 3.1 8B | $0.001 | $0.0003 | **$0.0014** |
| **DeepInfra 70B** | Llama 3.1 70B | $0.008 | $0.0027 | **$0.011** |
| **Together AI** | Mistral 24B | $0.0035 | $0.002 | **$0.0055** |
| Groq 8B | Llama 3.1 8B | $0.0017 | $0.0005 | $0.0022 |
| Groq 70B | Llama 3.3 70B | $0.02 | $0.005 | $0.025 |

### 4.2 Monthly Cost Projections

**Current Scale** (13 podcasts, ~153 episodes/6 months = ~26 episodes/month):

| Scenario | Provider | Monthly Cost |
|----------|----------|--------------|
| All Small Model | DeepInfra 8B | **$0.04** |
| All Medium Model | Together AI 24B | **$0.14** |
| All Large Model | DeepInfra 70B | **$0.29** |
| Hybrid (local class + cloud script) | Mixed | **$0.08** |

**10x Scale** (260 episodes/month):

| Scenario | Provider | Monthly Cost |
|----------|----------|--------------|
| All Small Model | DeepInfra 8B | **$0.36** |
| All Medium Model | Together AI 24B | **$1.43** |
| All Large Model | DeepInfra 70B | **$2.86** |
| Hybrid | Mixed | **$0.80** |

**100x Scale** (2,600 episodes/month - ambitious growth):

| Scenario | Provider | Monthly Cost |
|----------|----------|--------------|
| All Small Model | DeepInfra 8B | **$3.64** |
| All Medium Model | Together AI 24B | **$14.30** |
| All Large Model | DeepInfra 70B | **$28.60** |

### 4.3 Cost Comparison: LLM vs TTS

For perspective, typical TTS costs per episode are $0.10-$1.00 depending on provider and episode length. **LLM costs are 10-100x lower than TTS costs**.

| Component | Cost per Episode | % of Total |
|-----------|------------------|------------|
| LLM (cloud) | $0.005-0.025 | 1-5% |
| TTS (cloud) | $0.10-1.00 | 95-99% |

---

## 5. Free Tier Analysis

### 5.1 PodForger Usage Summary

**Current Scale (13 podcasts, ~26 episodes/month):**

| Metric | Per Episode | Per Day (~0.87 ep) | Per Month |
|--------|-------------|-------------------|-----------|
| Total Tokens | 41,526 | ~36,127 | ~1.08M |
| LLM Requests | ~26 | ~22.6 | ~676 |
| Classifications | ~20 | ~17 | ~520 |
| Script Generations | ~6 | ~5 | ~156 |

**10x Scale (260 episodes/month):**

| Metric | Per Day (~8.7 ep) | Per Month |
|--------|-------------------|-----------|
| Total Tokens | ~361,275 | ~10.8M |
| LLM Requests | ~226 | ~6,760 |

### 5.2 Free Tier Comparison

| Provider | Free Tier Offer | Daily Limit | PodForger Fit (Current) | PodForger Fit (10x) |
|----------|-----------------|-------------|------------------------|---------------------|
| **Cerebras** | 1M tokens/day | 1,000,000 tokens | ✅ **36K << 1M** | ✅ **361K < 1M** |
| **Groq** | Varies by model | 500K-1M tokens | ✅ **Comfortably within** | ✅ **Within limits** |
| **Google Gemini** | Free API tier | 250K TPM, 100-1000 RPD | ✅ **Within limits** | ⚠️ **May hit RPD limits** |
| Together AI | No free tier | $5 minimum required | ❌ | ❌ |
| DeepInfra | No true free tier | Payment required | ❌ | ❌ |
| Fireworks | $1 credit only | One-time credit | ❌ | ❌ |

### 5.3 Detailed Free Tier Breakdown

#### Cerebras (Best Free Tier for PodForger) ⭐

**Free Tier Limits:**
- **1,000,000 tokens/day** (no credit card required)
- 30 requests per minute
- Access to Llama 3.1 8B and 70B models
- **Speed: 1,800-3,000 tokens/sec** (fastest available)

**PodForger Analysis:**
| Scale | Daily Tokens | % of Free Limit | Status |
|-------|-------------|-----------------|--------|
| Current (26 ep/mo) | 36,127 | **3.6%** | ✅ Easily within |
| 10x (260 ep/mo) | 361,275 | **36%** | ✅ Comfortably within |
| 28x (~730 ep/mo) | ~1,000,000 | 100% | ⚠️ At limit |

**Verdict: Cerebras free tier could support PodForger up to ~28x current scale!**

#### Groq (Second Best Free Tier)

**Free Tier Limits (varies by model):**
- **Llama 3.1 8B**: ~500K-1M tokens/day, 1,000 requests/day
- **Llama 3.3 70B**: Similar generous limits
- No credit card required
- **Speed: 1,200+ tokens/sec**

**Specific Limits (as of Jan 2025):**
| Model | Tokens/Day | Requests/Day |
|-------|-----------|--------------|
| Llama 4 Maverick 17B | 500,000 | 1,000 |
| Llama 3.1 8B | ~1,000,000 | Higher |
| Other models | Varies | Check console |

**PodForger Analysis:**
| Scale | Daily Tokens | Daily Requests | Status |
|-------|-------------|----------------|--------|
| Current | 36,127 | 23 | ✅ Well within |
| 10x | 361,275 | 226 | ✅ Within limits |
| ~14x | ~500,000 | ~320 | ⚠️ Token limit |

**Verdict: Groq free tier could support PodForger up to ~14x current scale.**

#### Google Gemini API (Alternative Free Tier)

**Free Tier Limits (December 2025 update):**
| Model | RPM | TPM | RPD |
|-------|-----|-----|-----|
| Gemini 2.5 Pro | 5 | 250,000 | 100 |
| Gemini 2.5 Flash | 10 | 250,000 | 250 |
| Gemini 2.5 Flash-Lite | 15 | 250,000 | 1,000 |

**PodForger Analysis:**
- Current scale: ~23 requests/day = ✅ Within Flash-Lite limit (1000 RPD)
- 10x scale: ~226 requests/day = ⚠️ Would need Flash-Lite model
- Token limit: 250K TPM is ample for batched processing

**Verdict: Viable alternative, but limits were recently reduced. Cerebras/Groq are safer choices.**

### 5.4 Free Tier Strategy Recommendations

#### Option A: Cerebras-First (Recommended) ⭐

```
Primary: Cerebras Free Tier
├── All operations use Cerebras
├── 1M tokens/day = ~28x current scale
├── Fastest inference (1,800+ tok/sec)
├── No credit card needed
└── Fallback: Groq Free Tier
```

**Pros:**
- Zero cost up to significant scale
- Fastest inference available
- Simple setup (single provider)

**Cons:**
- Rate limit of 30 RPM (may need batching for bursts)
- Less model variety than paid tiers

#### Option B: Groq-First

```
Primary: Groq Free Tier
├── Classification: Llama 3.1 8B
├── Script Generation: Llama 3.3 70B
├── 500K-1M tokens/day
└── Fallback: Cerebras Free Tier
```

**Pros:**
- Higher request limits for some models
- Good model variety in free tier
- Very fast inference

**Cons:**
- Limits vary by model (check specific limits)
- Slightly lower daily token cap than Cerebras

#### Option C: Hybrid Free + Local

```
Classification: Local Ollama (gemma3:4b)
├── Free, unlimited
└── No latency concerns for batch operations

Script Generation: Cerebras Free Tier
├── Better quality for creative writing
├── Fast inference for user-facing operations
└── Zero cost within free tier
```

**Pros:**
- Maximum flexibility
- No dependency on cloud for classification
- Best quality for script generation

**Cons:**
- Requires local GPU maintenance
- More complex setup

### 5.5 Free Tier Scaling Limits

| Provider | Max Episodes/Month (Free) | After That |
|----------|--------------------------|------------|
| **Cerebras** | ~730 episodes | $0.10-0.60/M tokens |
| **Groq** | ~360-730 episodes | Pay-as-you-go |
| **Google Gemini** | ~100-200 episodes | Tier 1 pricing |

**Key Insight: Free tiers can support PodForger for a very long time.**

At current scale (26 episodes/month), you're using only **3-7%** of available free tier capacity. Even at 10x growth, you'd still be well within free limits.

### 5.6 Free Tier Implementation

**Cerebras Setup:**

1. Sign up at [inference.cerebras.ai](https://inference.cerebras.ai) (no CC required)
2. Get API key
3. Add to PodForger:

```python
# New client using OpenAI-compatible API
from openai import AsyncOpenAI

class CerebrasClient:
    def __init__(self, model_name: str, api_key_env_var: str):
        self.client = AsyncOpenAI(
            api_key=os.getenv(api_key_env_var),
            base_url="https://api.cerebras.ai/v1"
        )
        self.model_name = model_name
```

4. Database config:

```sql
INSERT INTO llm_configurations (
    config_name, provider_name, model_name, usage_context,
    api_endpoint, api_key_env_var,
    cost_per_1k_input_tokens, cost_per_1k_output_tokens,
    priority, is_active
) VALUES
    ('Cerebras Llama 8B - Classification', 'cerebras', 'llama-3.1-8b',
     'classification', 'https://api.cerebras.ai/v1', 'CEREBRAS_API_KEY',
     0, 0, 1, true),
    ('Cerebras Llama 70B - Script', 'cerebras', 'llama-3.1-70b',
     'script_generation', 'https://api.cerebras.ai/v1', 'CEREBRAS_API_KEY',
     0, 0, 1, true);
```

### 5.7 Free Tier Risks & Mitigations

| Risk | Mitigation |
|------|------------|
| Provider reduces free tier | Have fallback configured (Groq, local Ollama) |
| Rate limits during peak usage | Implement request queuing/batching |
| Model availability changes | Priority-based fallback to alternative models |
| Service outages | Configure multiple providers with automatic failover |

**Recommended Fallback Chain:**
```
1. Cerebras (free) → 2. Groq (free) → 3. Local Ollama → 4. Paid tier
```

---

## 6. Hybrid Architecture Analysis

### 6.1 Your Proposed Approach

> "My initial thinking is maybe a hybrid approach where the article classification could be done locally and the script writing could be done by a provider"

**Assessment: This approach is technically sound and easy to implement.**

### 6.2 Hybrid Configuration Recommendation

| Operation | Provider | Model | Reasoning |
|-----------|----------|-------|-----------|
| Article Classification | **Local (Ollama)** | gemma3:4b | Simple task, high volume, $0 cost |
| Topic Generation | Local (Ollama) | gemma3:8b | Simpler task, can stay local |
| **Script Generation** | **Cloud (Together AI)** | Mistral 24B | Benefits from better models |
| Article Summarization | Local (Ollama) | gemma3:8b | Simple extraction task |
| Topic Research | Local (Ollama) | gemma3:8b | Query generation is simple |

### 6.3 Why This Hybrid Works

**Classification (Keep Local)**:
- Binary decision (relevant/not relevant)
- Smaller 4B models perform well
- High volume (20 per episode)
- Latency not critical

**Script Generation (Move to Cloud)**:
- Creative writing task
- Benefits from larger models
- Lower volume (6 segments per episode)
- Quality matters more than cost

### 6.4 Fallback Strategy

The existing priority system supports automatic fallback:

```
script_generation:
  Priority 1: Together AI (Mistral 24B) - primary
  Priority 2: DeepInfra (Llama 70B) - backup
  Priority 3: Ollama (local) - emergency fallback
```

---

## 7. Implementation Impact Assessment

### 7.1 Code Changes Required

**To add a new cloud provider (e.g., DeepInfra, Together AI):**

| Task | Effort | Files |
|------|--------|-------|
| New LLM client class | Small | `llm_clients/deepinfra_client.py` |
| Update provider enum | Trivial | `models/llm.py` |
| Update client factory | Small | `_create_llm_client()` in services |
| Add API key config | Trivial | `core/config.py` |
| Database configs | Config | SQL insert statements |

**Estimated effort: 1-2 days**

### 7.2 New Client Implementation Pattern

All providers use OpenAI-compatible APIs, so the implementation is straightforward:

```python
# Example: deepinfra_client.py
class DeepInfraClient:
    def __init__(self, model_name: str, api_key_env_var: str):
        self.client = AsyncOpenAI(
            api_key=os.getenv(api_key_env_var),
            base_url="https://api.deepinfra.com/v1/openai"
        )
        self.model_name = model_name

    async def chat_completion(self, messages, temperature=0.3, max_tokens=2500, response_format="json"):
        # Same interface as existing clients
        ...
```

### 7.3 Database Configuration Changes

Add new configurations via SQL or admin panel:

```sql
INSERT INTO llm_configurations (
    config_name, provider_name, model_name, usage_context,
    api_endpoint, api_key_env_var,
    cost_per_1k_input_tokens, cost_per_1k_output_tokens,
    priority, is_active
) VALUES (
    'Together AI - Mistral 24B Script',
    'together_ai',
    'mistralai/Mistral-Small-3.1-24B-Instruct-2503',
    'script_generation',
    'https://api.together.xyz/v1',
    'TOGETHER_API_KEY',
    0.0001,  -- $0.10/1M = $0.0001/1K
    0.0003,  -- $0.30/1M = $0.0003/1K
    1,       -- Primary
    true
);
```

### 7.4 Breaking Changes

**None expected.** The architecture was designed for multi-provider support:

- Unified client interface across all providers
- Database-driven configuration
- Priority-based selection with fallback
- OpenAI-compatible API standard

---

## 8. Recommendations

### 8.1 Primary Recommendation: Free Tier Strategy ⭐

**Given your expected traffic level, this is the recommended approach:**

| Operation | Provider | Model | Cost |
|-----------|----------|-------|------|
| Classification | Cerebras Free | Llama 3.1 8B | **$0** |
| Topic Generation | Cerebras Free | Llama 3.1 8B | **$0** |
| Script Generation | Cerebras Free | Llama 3.1 70B | **$0** |
| Summarization | Cerebras Free | Llama 3.1 8B | **$0** |
| Research | Cerebras Free | Llama 3.1 8B | **$0** |

**Total cost: $0/month** (up to ~730 episodes/month)

**Why Cerebras:**
- 1M tokens/day free = ~28x your current scale
- Fastest inference available (1,800+ tokens/sec)
- No credit card required
- Supports both 8B and 70B models
- OpenAI-compatible API

**Fallback Chain:**
```
Cerebras (free) → Groq (free) → Local Ollama → DeepInfra (paid)
```

### 8.2 Alternative: Hybrid Local + Cloud

If you prefer to keep local infrastructure for classification:

| Operation | Provider | Model | Cost/Episode |
|-----------|----------|-------|--------------|
| Classification | Local Ollama | gemma3:4b | $0.00 |
| Topic Generation | Local Ollama | gemma3:8b | $0.00 |
| Script Generation | Cerebras Free | Llama 3.1 70B | $0.00 |
| Summarization | Local Ollama | gemma3:8b | $0.00 |
| Research | Local Ollama | gemma3:8b | $0.00 |

**Total cost: $0/month** (requires maintaining local GPU)

### 8.3 Alternative: Full Paid Cloud (Maximum Reliability)

For production with SLA requirements:

| Operation | Provider | Model |
|-----------|----------|-------|
| Classification | DeepInfra | Llama 3.1 8B |
| Topic Generation | DeepInfra | Llama 3.1 8B |
| Script Generation | Together AI | Mistral 24B |
| Summarization | DeepInfra | Llama 3.1 8B |
| Research | DeepInfra | Llama 3.1 8B |

**Total cost: ~$0.01/episode or ~$0.26/month at current scale**

### 8.4 Provider Selection Summary

| Provider | Role | Why |
|----------|------|-----|
| **Cerebras** | **Primary (free tier)** | Most generous free tier, fastest speed |
| **Groq** | Fallback (free tier) | Second-best free tier, very fast |
| **DeepInfra** | Paid backup | Cheapest paid pricing |
| **Together AI** | Paid alternative | Best model variety |
| **OpenRouter** | Meta-layer (optional) | Easy provider switching |

### 8.5 What Indie Developers Are Using

Based on community research (Reddit, Hacker News, indie hackers):

1. **DeepInfra** - Most mentioned for cost-conscious developers
2. **Groq** - Popular for free tier and speed
3. **Together AI** - Praised for model variety and reliability
4. **OpenRouter** - Recommended for flexibility and experimentation

Key insight from the community:
> "LLMs are now cheap enough that cost shouldn't be a primary concern. Focus on quality and reliability."

---

## 9. Implementation Roadmap

### Phase 1: Add Cloud Provider Support (1-2 days)

1. Implement `TogetherAIClient` (OpenAI-compatible)
2. Implement `DeepInfraClient` (OpenAI-compatible)
3. Add provider enum values
4. Update `_create_llm_client()` in relevant services
5. Add environment variables to config

### Phase 2: Configure Hybrid Setup (1 day)

1. Add Together AI config for `script_generation` (priority 1)
2. Add DeepInfra config for `script_generation` (priority 2, backup)
3. Keep Ollama configs for classification and other operations
4. Test fallback behavior

### Phase 3: Monitoring & Optimization (ongoing)

1. Monitor costs via existing Langfuse integration
2. Track token usage per provider
3. A/B test model quality if needed
4. Optimize prompts for token efficiency

### Phase 4: Optional Enhancements

1. Add OpenRouter as meta-layer for easy switching
2. Implement batch API for classification (50% cost savings)
3. Add prompt caching support (50% savings on repeated prompts)

---

## 10. Sources & References

### Provider Pricing Documentation

- [Cerebras Pricing](https://www.cerebras.ai/pricing) ⭐ **Recommended**
- [Cerebras Rate Limits](https://inference-docs.cerebras.ai/support/rate-limits)
- [Groq Pricing](https://groq.com/pricing)
- [Groq Rate Limits](https://console.groq.com/docs/rate-limits)
- [Together AI Pricing](https://www.together.ai/pricing)
- [DeepInfra Pricing](https://deepinfra.com/pricing)
- [Fireworks AI Pricing](https://fireworks.ai/pricing)
- [OpenRouter Pricing](https://openrouter.ai/pricing)
- [Google Gemini Rate Limits](https://ai.google.dev/gemini-api/docs/rate-limits)

### Comparison Tools

- [Helicone LLM Cost Calculator](https://www.helicone.ai/llm-cost)
- [Artificial Analysis Leaderboard](https://artificialanalysis.ai/leaderboards/providers)
- [Price Per Token](https://pricepertoken.com/)
- [LLM Price Check](https://llmpricecheck.com/)

### Free Tier Documentation

- [Cerebras Free Tier Announcement](https://news.aibase.com/news/18569)
- [Groq Free Tier FAQ](https://community.groq.com/t/is-there-a-free-tier-and-what-are-its-limits/790)
- [Google Gemini Free Tier Changes](https://www.aifreeapi.com/en/posts/gemini-api-free-tier-limit)
- [Guide to Free AI API Credits](https://fidforward.com/blog/guide_to_free_ai_api_credits/)

### Analysis & Community

- [FutureAGI - Top 11 LLM API Providers 2025](https://futureagi.com/blogs/top-11-llm-api-providers-2025)
- [IntuitionLabs - Low-Cost LLM Comparison](https://intuitionlabs.ai/articles/low-cost-llm-comparison)
- [Helicone - Best LLM API Providers](https://www.helicone.ai/blog/llm-api-providers)
- [OpenRouter Review 2025](https://skywork.ai/blog/openrouter-review-2025/)
- [Hacker News - LLMs are cheap](https://news.ycombinator.com/item?id=44223448)
- [MADAppGang - Best Free AI APIs 2025](https://madappgang.com/blog/best-free-ai-apis-for-2025-build-with-llms-without/)

### Internal Documentation

- [LLM API Providers Pricing Research (detailed)](./reports/LLM_API_PROVIDERS_PRICING_RESEARCH_2025.md)
- [LLM Model Analysis](./LLM_MODEL_ANALYSIS.md)

---

## Appendix A: Token Usage Calculations

### Classification Token Formula

```
Input = article_content (~900 tokens) + prompt_template (~315 tokens)
     ≈ 1,015 tokens (matches observed average)

Output = JSON response with relevance decision
      ≈ 115 tokens (observed average)
```

### Script Generation Token Formula

```
Input per segment = prompt_template (~400 tokens)
                  + podcast_context (~500 tokens)
                  + articles (~1,500 tokens)
                  ≈ 2,400 tokens

Output per segment = script_text (varies by type)
                   ≈ 750 tokens average

Per episode (6 segments) = ~14,400 input + ~4,500 output
```

---

## Appendix B: Provider API Compatibility

All recommended providers support **OpenAI-compatible APIs**:

| Provider | Base URL | Auth |
|----------|----------|------|
| Together AI | `https://api.together.xyz/v1` | Bearer token |
| DeepInfra | `https://api.deepinfra.com/v1/openai` | Bearer token |
| Groq | `https://api.groq.com/openai/v1` | Bearer token |
| Fireworks | `https://api.fireworks.ai/inference/v1` | Bearer token |

This means the existing `AsyncOpenAI` client can be reused with just a different base_url.

---

*Document prepared by Claude Code analysis - January 2025*
