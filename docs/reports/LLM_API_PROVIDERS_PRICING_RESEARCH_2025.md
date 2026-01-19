# LLM API Providers Pricing Research (January 2025)

## Executive Summary

This comprehensive research covers 11 LLM API providers focusing on **cheap and fast** options suitable for indie developers and small startups. The research is targeted at a production podcast generation platform requiring:

1. **Article Classification**: Small context, simple JSON output
2. **Script Generation**: Medium context, structured text output

### Key Findings

| Recommendation | Provider | Use Case | Cost (per 1M tokens) |
|---------------|----------|----------|---------------------|
| **Best Overall Value** | DeepInfra | Both tasks | $0.03-0.05 input, $0.05-0.40 output |
| **Fastest Inference** | Groq | Real-time tasks | $0.05-0.64 (varies by model) |
| **Best Free Tier** | Groq | Prototyping | 14,400 requests/day free |
| **Best for JSON Mode** | Fireworks AI | Classification | $0.10+ with native JSON schema |
| **Budget Champion** | DeepSeek (via DeepInfra) | Script generation | $0.28-0.55 input |
| **Meta-Provider** | OpenRouter | Flexibility | No markup, 5.5% platform fee |

---

## Provider Deep Dive

### 1. Together AI

**Website**: [together.ai](https://www.together.ai/pricing)

#### Pricing (per million tokens)

| Model | Input | Output | Notes |
|-------|-------|--------|-------|
| Llama 3 8B Lite | $0.10 | $0.10 | 6x cheaper than GPT-4o-mini |
| Llama 4 Scout 17B | $0.18 | $0.59 | Efficient MoE |
| Llama 4 Maverick 17B | $0.27 | $0.85 | Frontier performance |
| Mistral Small 3.1 24B | $0.10 | $0.30 | Great for classification |
| GPT-OSS-20B | $0.05 | $0.20 | OpenAI open-source |
| GPT-OSS-120B | $0.16 | $0.60 | Larger variant |

#### Features
- **200+ models** including Llama, Qwen, Mistral, DeepSeek
- **Turbo and Lite endpoints** for optimized cost/speed
- **OpenAI-compatible API**
- **Batch API**: 50% discount for async workloads
- **JSON mode**: Supported on most models
- **Function calling**: Yes

#### Rate Limits
- Rate limits scale with usage and payment history
- Scale Plan: Up to 9,000 RPM, 5M TPM
- Enterprise: Custom limits
- Free credits for new users (30-90 day expiration)

#### Speed
- Sub-100ms latency on optimized endpoints
- Automated horizontal scaling

---

### 2. Groq

**Website**: [groq.com/pricing](https://groq.com/pricing)

#### Pricing (per million tokens)

| Model | Input | Output | Speed (tokens/s) |
|-------|-------|--------|------------------|
| Llama 3.1 8B | ~$0.05 | ~$0.08 | 1,200+ |
| Llama 3.3 70B | $0.59 | $0.79 | 300+ |
| Mistral models | ~$0.11 | varies | 600+ |
| DeepSeek R1 Distill | varies | ~$0.99 | varies |

#### Features
- **LPU (Language Processing Unit)**: Custom hardware for ultra-fast inference
- **18x faster** than traditional GPUs
- **JSON mode**: Full structured outputs with `strict: true`
- **Function calling**: OpenAI-compatible tool use
- **Batch API**: 50% cost reduction
- **Prompt caching**: 50% discount on cached tokens

#### Rate Limits
| Tier | Requests/Day | Features |
|------|-------------|----------|
| Free | 14,400 | No credit card required |
| Developer | Pay-as-you-go | Higher limits |
| Enterprise | Custom | Priority support |

#### Speed Characteristics
- **Up to 1,200 tokens/sec** for lightweight models
- **Time to First Token**: ~0.45 seconds
- Best for real-time, latency-sensitive applications

**Warning**: For longer context (10K+ tokens), TTFT increases by ~560%

---

### 3. Fireworks AI

**Website**: [fireworks.ai/pricing](https://fireworks.ai/pricing)

#### Pricing (per million tokens)

| Model Size | Input | Output |
|------------|-------|--------|
| Small (up to 4B params) | $0.10 | $0.10 |
| Medium models | $0.20-0.50 | $0.20-1.00 |
| Large/specialized | up to $3.00 | varies |
| DeepSeek R1 | ~$7-8 | ~$7-8 |

#### Features
- **FireAttention inference engine**: 4x lower latency than vLLM
- **JSON mode**: Native JSON schema support
- **Grammar mode**: Custom BNF grammars for structured output
- **Reasoning mode**: `<think>...</think>` sections with JSON output
- **HIPAA and SOC2 compliant**
- **Cached tokens**: 50% discount
- **Batch inference**: 50% of serverless pricing
- **Fine-tuning**: Same price as base models

#### Rate Limits
- $1 free credits for new users
- Scales with usage

#### Speed
- Among the fastest providers
- TTFT: ~0.4 seconds (Llama 3.1 70B)

---

### 4. DeepInfra

**Website**: [deepinfra.com/pricing](https://deepinfra.com/pricing)

#### Pricing (per million tokens)

| Model | Input | Output | Context |
|-------|-------|--------|---------|
| Llama 3.1 8B Instruct | $0.03 | $0.05 | 128K |
| Llama 3.1 70B Instruct | $0.23 | $0.40 | 128K |
| Llama 3.1 405B Instruct | $1.79 | $1.79 | 128K |
| Llama 4 Scout 17B | $0.08 | $0.30 | 10M |
| Hermes 3 405B | $1.00 | $1.00 | 131K |

#### Features
- **2-6x cheaper** than other platforms for same models
- **Pay-what-you-use**: No contracts or upfront costs
- **OpenAI-compatible API**
- Some models billed by inference time instead of tokens

#### Rate Limits
- 200 concurrent requests per model (default)
- HTTP 429 on rate limit
- Can request increases via dashboard

#### Speed
- Competitive throughput
- Auto-scaling for busy models

---

### 5. Anyscale Endpoints

**Website**: [anyscale.com](https://www.anyscale.com/blog/anyscale-endpoints-fast-and-scalable-llm-apis)

#### Pricing (per million tokens)

| Model | Input | Output |
|-------|-------|--------|
| Llama 2 70B | $1.00 | $1.00 |
| Mistral 7B | $0.15 | $0.15 |
| Mixtral 8x7B | $0.50 | $0.50 |
| Embeddings (gte-large) | $0.05 | - |

#### Features
- OpenAI API/SDK compatible
- Private endpoints in customer's AWS/GCP
- Fast model addition (hours, not weeks)

#### Rate Limits
- $10 free credits for new users
- No credit card required to start

#### Fine-Tuning
- Llama 2 70B: $5 fixed + $4/M tokens
- Inference on fine-tuned: $1/M tokens

---

### 6. Replicate

**Website**: [replicate.com/pricing](https://replicate.com/pricing)

#### Pricing (per million tokens)

| Model | Input | Output | Context |
|-------|-------|--------|---------|
| Llama 3 8B Instruct | $0.05 | $0.25 | 8K |
| Mistral 7B | $0.05 | $0.25 | 4K |
| Mixtral 8x7B Instruct | $0.30 | $1.00 | 4K |

#### Features
- Many models billed by **time**, not tokens
- GPU billing: T4 ($0.000225/s), A100 ($0.00115/s)
- Automatic scaling
- $10 free credits for new users

#### Billing Model
- Per-second billing on actual compute time
- No idle capacity charges

---

### 7. Mistral AI (Direct)

**Website**: [mistral.ai/pricing](https://mistral.ai/pricing)

#### Pricing (per million tokens)

| Model | Input | Output | Context |
|-------|-------|--------|---------|
| Devstral Small 2 (24B) | $0.10 | $0.30 | - |
| Codestral 2508 | $0.30 | $0.90 | 256K |
| Mistral Medium 3/3.1 | $0.40 | $2.00 | 131K |
| Mistral Large 3 | $2.00-6.00 | varies | - |
| Devstral 2 (123B) | FREE (limited) | $0.40/$2.00 after | - |

#### Features
- Apache 2.0 licensed models (no licensing costs)
- Native JSON mode
- Function calling
- Undercuts OpenAI/Anthropic significantly

---

### 8. OpenRouter (Meta-Provider)

**Website**: [openrouter.ai/pricing](https://openrouter.ai/pricing)

#### Pricing Model
- **No markup** on provider pricing
- Platform fee: **5.5%** (min $0.80) for card purchases
- Crypto: **5.0%** flat
- BYOK (Bring Your Own Key): Free first 1M requests/month, then 5%

#### Features
- **500+ models** via single API
- **Automatic fallback/routing**
- Pay only for successful model runs
- Credits expire after 1 year
- No subscription required

#### Best For
- Switching between providers without code changes
- A/B testing different models
- Redundancy and fallback strategies

---

### 9. Perplexity Sonar API

**Website**: [docs.perplexity.ai/getting-started/pricing](https://docs.perplexity.ai/getting-started/pricing)

#### Pricing

| Model | Input/M tokens | Output/M tokens | Request Fee |
|-------|----------------|-----------------|-------------|
| Sonar | $1.00 | $1.00 | $5/K requests |
| Sonar Pro | $3.00 | $15.00 | $18/K requests |
| Sonar Deep Research | $2.00 | $8.00 | varies |

#### Features
- Built-in web search integration
- Citation tokens now free (except Deep Research)
- Grounded answers with sources

#### Notes
- Higher cost due to search context
- Best for research-heavy tasks, not classification

---

### 10. Cloudflare Workers AI

**Website**: [developers.cloudflare.com/workers-ai/platform/pricing](https://developers.cloudflare.com/workers-ai/platform/pricing)

#### Pricing
- Base: **$0.011 per 1,000 Neurons**
- Pricing varies by model size, task type, and input/output

#### Features
- Serverless inference
- Supports up to Llama 3.1 70B
- Edge deployment (low latency globally)
- **Free tier** included

#### Workers Paid Plan
- $5/month minimum
- Includes Workers, Pages, KV, etc.

#### Best For
- Edge deployments
- Low-latency global inference
- Existing Cloudflare customers

---

### 11. Cerebras (Bonus - Fastest)

**Website**: [cerebras.ai/pricing](https://www.cerebras.ai/pricing)

#### Pricing (per million tokens)

| Model | Input | Output |
|-------|-------|--------|
| Llama 3.1 8B | $0.10 | $0.10 |
| Llama 3.1 70B | $0.60 | $0.60 |
| Llama 3.1 405B | $6.00 | $12.00 |

#### Features
- **World's fastest inference**: 1,800-3,000+ tokens/sec
- **20x faster** than GPU solutions
- 100x higher price-performance
- Available via AWS Marketplace

#### Tiers
- Free: Generous limits
- Developer: $10 minimum to start
- Enterprise: Custom SLAs

---

## Comparison Tables

### Small Model Pricing (7B-8B parameters)

| Provider | Model | Input/M | Output/M | Speed | JSON Mode |
|----------|-------|---------|----------|-------|-----------|
| DeepInfra | Llama 3.1 8B | $0.03 | $0.05 | Good | Yes |
| Groq | Llama 3.1 8B | ~$0.05 | ~$0.08 | Fastest | Yes |
| Cerebras | Llama 3.1 8B | $0.10 | $0.10 | Very Fast | Yes |
| Together AI | Llama 3 8B Lite | $0.10 | $0.10 | Fast | Yes |
| Fireworks | Small models | $0.10 | $0.10 | Fast | Yes |
| Replicate | Llama 3 8B | $0.05 | $0.25 | Moderate | Limited |
| Anyscale | Mistral 7B | $0.15 | $0.15 | Good | Yes |

### Medium Model Pricing (70B parameters)

| Provider | Model | Input/M | Output/M | Speed |
|----------|-------|---------|----------|-------|
| DeepInfra | Llama 3.1 70B | $0.23 | $0.40 | Good |
| Groq | Llama 3.3 70B | $0.59 | $0.79 | Fastest |
| Cerebras | Llama 3.1 70B | $0.60 | $0.60 | Very Fast |
| Together AI | Llama 70B | ~$0.88 | ~$0.88 | Fast |
| Fireworks | Llama 70B | ~$0.90 | ~$0.90 | Fast |

### Free Tier Comparison

| Provider | Free Credits | Rate Limits | Notes |
|----------|-------------|-------------|-------|
| Groq | Free tier | 14,400 req/day | Most generous |
| Together AI | Initial credits | Limited | 30-90 day expiry |
| DeepInfra | Small credits | 200 concurrent | Goes far due to low prices |
| Fireworks | $1 credit | Standard | Quick start |
| Anyscale | $10 credit | Standard | No CC required |
| Replicate | $10 credit | Standard | Per-second billing |
| Cloudflare | Free tier | Limited | Edge deployment |
| Cerebras | Free tier | Generous | Fastest option |

---

## Recommendations for PodForger

### Article Classification (Small context, JSON output)

**Primary Recommendation: DeepInfra + Llama 3.1 8B**
- Cost: $0.03 input / $0.05 output per million tokens
- Why: Extremely cheap, reliable, supports JSON mode
- Alternative: Groq for speed-critical classification

**Estimated Cost (1000 articles/month)**:
- ~500 tokens input per article = 500K tokens
- ~100 tokens output per article = 100K tokens
- Total: ~$0.02/month

### Script Generation (Medium context, structured output)

**Primary Recommendation: Together AI + Llama 4 Scout or Mistral Small 3.1**
- Cost: $0.10-0.18 input / $0.30-0.59 output
- Why: Good quality, reasonable cost, excellent structured output support
- Alternative: DeepInfra + Llama 3.1 70B for better quality at $0.23/$0.40

**Estimated Cost (100 episodes/month)**:
- ~5,000 tokens input per script = 500K tokens
- ~3,000 tokens output per script = 300K tokens
- Total: ~$0.05-0.20/month

### Fallback Strategy

Use **OpenRouter** as a meta-layer to:
1. Automatically route to cheapest available provider
2. Fallback on provider outages
3. A/B test different models

---

## Cost Projection for PodForger

| Task | Volume/Month | Tokens | Provider | Monthly Cost |
|------|-------------|--------|----------|--------------|
| Article Classification | 5,000 articles | 3M total | DeepInfra 8B | $0.09 |
| Script Generation | 500 episodes | 4M total | Together AI | $0.72 |
| **Total** | - | 7M tokens | - | **~$0.81** |

With 10x growth:
- 50,000 articles + 5,000 episodes = ~70M tokens
- Estimated cost: **~$8/month**

---

## Sources

### Official Pricing Pages
- [Together AI Pricing](https://www.together.ai/pricing)
- [Groq Pricing](https://groq.com/pricing)
- [Fireworks AI Pricing](https://fireworks.ai/pricing)
- [DeepInfra Pricing](https://deepinfra.com/pricing)
- [Mistral AI Pricing](https://mistral.ai/pricing)
- [OpenRouter Pricing](https://openrouter.ai/pricing)
- [Perplexity Pricing](https://docs.perplexity.ai/getting-started/pricing)
- [Cloudflare Workers AI Pricing](https://developers.cloudflare.com/workers-ai/platform/pricing/)
- [Cerebras Pricing](https://www.cerebras.ai/pricing)
- [Replicate Pricing](https://replicate.com/pricing)

### Comparison Tools & Articles
- [Helicone LLM Cost Calculator](https://www.helicone.ai/llm-cost)
- [Artificial Analysis Provider Leaderboard](https://artificialanalysis.ai/leaderboards/providers)
- [Price Per Token](https://pricepertoken.com/)
- [LLM Price Check](https://llmpricecheck.com/)
- [eesel AI - Together AI Pricing Guide](https://www.eesel.ai/blog/together-ai-pricing)
- [eesel AI - Groq Pricing Guide](https://www.eesel.ai/blog/groq-pricing)
- [FutureAGI - Top 11 LLM API Providers 2025](https://futureagi.com/blogs/top-11-llm-api-providers-2025)
- [IntuitionLabs - Low-Cost LLM Comparison](https://intuitionlabs.ai/articles/low-cost-llm-comparison)
- [Helicone Blog - Best LLM API Providers](https://www.helicone.ai/blog/llm-api-providers)

### Community Discussions
- [Hacker News - LLMs are cheap](https://news.ycombinator.com/item?id=44223448)
- [Hacker News - Price Per Token Tool](https://news.ycombinator.com/item?id=44682465)
- [GoPenAI - Token Arbitrage Benchmark 2025](https://blog.gopenai.com/the-token-arbitrage-groq-vs-deepinfra-vs-cerebras-vs-fireworks-vs-hyperbolic-2025-benchmark-ccd3c2720cc8)

### Feature Documentation
- [Groq Structured Outputs](https://console.groq.com/docs/structured-outputs)
- [Fireworks Structured Outputs](https://docs.fireworks.ai/structured-responses/structured-response-formatting)
- [Together AI Rate Limits](https://docs.together.ai/docs/rate-limits)
- [DeepInfra Rate Limits](https://deepinfra.com/docs/advanced/rate-limits)
- [Groq Rate Limits](https://console.groq.com/docs/rate-limits)

---

## Key Takeaways

1. **Prices have dropped 90%+ since 2024** - LLM APIs are now incredibly cheap
2. **Open-source models match proprietary** - Llama, Mistral perform excellently
3. **Speed vs. Cost tradeoff** - Groq/Cerebras fastest, DeepInfra cheapest
4. **JSON mode is standard** - All major providers support structured outputs
5. **Free tiers are generous** - Groq offers 14,400 req/day free
6. **OpenRouter for flexibility** - No markup, easy provider switching

For PodForger's use case, the LLM API costs will be **negligible** (under $10/month even at scale) compared to TTS costs.

---

*Report generated: January 2025*
*Research based on publicly available pricing as of January 2025. Prices may change.*
