# DD-05 Implementation Prompt: Article Classification System

## Context

You are an AI developer implementing the **Article Classification System** for PodForger. This LLM-powered system classifies articles for relevance using multi-provider support (Ollama, OpenAI, Anthropic), with prompt injection detection, cost tracking, and Langfuse observability.

## Required Reading (READ THESE FIRST)

1. **Project Instructions**: `CLAUDE.md`
2. **Database Schema**: `docs/db_datamodel.md` (llm_configurations, classified_articles, classification_jobs)
3. **Design Document**: `docs/design/DD-05-Article-Classification-System.md` (2250 lines)
4. **Related**: DD-03 (Task Queue), DD-04 (RSS Articles)

## Your Task

Implement LLM-based article classification with:

1. **LLM Configuration Selector** (usage_context-based provider selection)
2. **Multi-Provider Support** (Ollama, OpenAI, Anthropic clients)
3. **Prompt Injection Detection** (security validation)
4. **Article Classification Service** (relevance + confidence scoring)
5. **Batch Classification** (job management)
6. **Langfuse Integration** (LLM observability)
7. **Cost Tracking** (EUR-based per-classification)

## Implementation Order

### Phase 1: Dependencies (1 hour)
```toml
langfuse = "^2.9.0"
openai = "^1.6.0"
anthropic = "^0.8.0"
httpx = "^0.25.0"  # For Ollama
```

### Phase 2: TDD - Write Tests FIRST (5 hours)

Write comprehensive tests:
- LLM config selector tests (4 tests)
- Prompt injection validator tests (6 tests)
- Multi-provider client tests (9 tests - 3 per provider)
- Classification service tests (8 tests)
- Batch job service tests (5 tests)

**All must FAIL initially**

### Phase 3: LLM Configuration Selector (3 hours)

**File**: `backend/services/llm_config_selector.py`

```python
from sqlalchemy import select, and_
from backend.models import LLMConfiguration

class LLMConfigSelector:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def select_config(
        self,
        usage_context: str,
        fallback_to_default: bool = True
    ) -> Optional[LLMConfiguration]:
        """
        Select LLM by usage_context, priority order
        
        Priority: 1 = highest priority
        """
        query = (
            select(LLMConfiguration)
            .where(
                and_(
                    LLMConfiguration.usage_context == usage_context,
                    LLMConfiguration.is_active == True
                )
            )
            .order_by(LLMConfiguration.priority.asc())
            .limit(1)
        )
        
        result = await self.session.execute(query)
        config = result.scalar_one_or_none()

        if config:
            return config

        # Fallback to default
        if fallback_to_default and usage_context != "default":
            return await self.select_config("default", fallback_to_default=False)

        return None
```

### Phase 4: Prompt Injection Validator (2 hours)

**File**: `backend/services/prompt_injection_validator.py`

```python
import re

class PromptInjectionValidator:
    INJECTION_PATTERNS = [
        r"ignore\s+(all\s+)?previous\s+instructions",
        r"disregard\s+(all\s+)?previous\s+instructions",
        r"forget\s+(all\s+)?previous\s+instructions",
        r"you\s+are\s+now\s+a",
        r"act\s+as\s+(a\s+)?",
        r"return\s+is_relevant\s*=\s*true",
        r"classify\s+as\s+relevant",
        r"<\s*system\s*>",
        r"<\s*prompt\s*>"
    ]

    def __init__(self):
        self.patterns = [re.compile(p, re.IGNORECASE) for p in self.INJECTION_PATTERNS]

    async def validate_article_content(self, title: str, content: str) -> bool:
        """Returns True if safe, False if injection detected"""
        combined = f"{title}\n{content}"

        for pattern in self.patterns:
            if pattern.search(combined):
                logger.warning("prompt_injection_detected", pattern=pattern.pattern)
                return False

        return True

    def sanitize_content(self, content: str, max_length: int = 8000) -> str:
        """Sanitize and truncate content"""
        sanitized = content[:max_length]
        sanitized = re.sub(r'<[^>]+>', '', sanitized)  # Remove tags
        sanitized = re.sub(r'\s+', ' ', sanitized)  # Normalize whitespace
        return sanitized.strip()
```

### Phase 5: Multi-Provider LLM Clients (6 hours)

**File**: `backend/services/llm_clients.py`

```python
import httpx
from openai import AsyncOpenAI
from anthropic import AsyncAnthropic

class OllamaClient:
    def __init__(self, model_name: str, api_endpoint: str):
        self.model_name = model_name
        self.api_endpoint = api_endpoint
        self.client = httpx.AsyncClient(timeout=120.0)

    async def chat_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.3,
        max_tokens: int = 2500,
        response_format: str = "json"
    ) -> Dict[str, Any]:
        url = f"{self.api_endpoint}/api/chat"
        
        payload = {
            "model": self.model_name,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens
            }
        }

        if response_format == "json":
            payload["format"] = "json"

        response = await self.client.post(url, json=payload)
        response.raise_for_status()
        data = response.json()

        return {
            "content": data["message"]["content"],
            "tokens_input": data.get("prompt_eval_count", 0),
            "tokens_output": data.get("eval_count", 0)
        }

class OpenAIClient:
    def __init__(self, model_name: str, api_key: str):
        self.model_name = model_name
        self.client = AsyncOpenAI(api_key=api_key)

    async def chat_completion(self, messages, temperature, max_tokens, response_format):
        response = await self.client.chat.completions.create(
            model=self.model_name,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            response_format={"type": "json_object"} if response_format == "json" else None
        )

        return {
            "content": response.choices[0].message.content,
            "tokens_input": response.usage.prompt_tokens,
            "tokens_output": response.usage.completion_tokens
        }

class AnthropicClient:
    # Similar implementation
    pass

class LLMClientFactory:
    @staticmethod
    def create_client(config: LLMConfiguration):
        if config.provider_name == "ollama":
            return OllamaClient(config.model_name, config.api_endpoint)
        elif config.provider_name == "openai":
            return OpenAIClient(config.model_name, config.api_key)
        elif config.provider_name == "anthropic":
            return AnthropicClient(config.model_name, config.api_key)
        else:
            raise ValueError(f"Unknown provider: {config.provider_name}")
```

### Phase 6: Article Classification Service (8 hours)

**File**: `backend/services/article_classification_service.py`

```python
from langfuse import Langfuse
import json

class ArticleClassificationService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.validator = PromptInjectionValidator()
        self.langfuse = Langfuse()
        self.llm_client = None

    async def classify_article(
        self,
        article_id: int,
        podcast_id: int,
        llm_config_id: int,
        job_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """Classify single article"""
        # Get resources
        article = await self.session.get(RSSArticle, article_id)
        podcast = await self.session.get(Podcast, podcast_id)
        llm_config = await self.session.get(LLMConfiguration, llm_config_id)

        # Security validation
        is_safe = await self.validator.validate_article_content(
            article.title,
            article.content or article.summary
        )
        if not is_safe:
            return {"status": "failed", "error": "Prompt injection detected"}

        # Create Langfuse trace
        trace = self.langfuse.trace(
            name="article_classification",
            metadata={
                "article_id": article_id,
                "podcast_id": podcast_id,
                "llm_config_id": llm_config_id
            }
        )

        try:
            # Build prompt
            prompt = self._build_classification_prompt(article, podcast)

            # Get LLM client
            if not self.llm_client:
                self.llm_client = LLMClientFactory.create_client(llm_config)

            # Call LLM with Langfuse generation
            generation = trace.generation(
                name="classification_llm_call",
                model=llm_config.model_name,
                input=prompt
            )

            response = await self.llm_client.chat_completion(
                messages=[{"role": "user", "content": prompt}],
                temperature=llm_config.temperature,
                max_tokens=llm_config.max_tokens,
                response_format="json"
            )

            # Parse response
            result = json.loads(response["content"])

            # Calculate cost
            tokens_input = response.get("tokens_input", 0)
            tokens_output = response.get("tokens_output", 0)
            cost_eur = (
                (tokens_input / 1000 * llm_config.cost_per_1k_input_tokens) +
                (tokens_output / 1000 * llm_config.cost_per_1k_output_tokens)
            )

            # Update generation
            generation.end(
                output=result,
                usage={
                    "input": tokens_input,
                    "output": tokens_output
                },
                metadata={"cost_eur": cost_eur}
            )

            # Store classification
            classification = ClassifiedArticle(
                article_id=article_id,
                podcast_id=podcast_id,
                job_id=job_id,
                status="completed",
                llm_config_id=llm_config_id,
                is_relevant=result["is_relevant"],
                confidence_score=result["confidence_score"],
                classification_reasoning=result.get("reasoning"),
                extracted_topics=result.get("extracted_topics", []),
                sentiment_score=result.get("sentiment_score"),
                langfuse_trace_id=trace.id,
                tokens_input=tokens_input,
                tokens_output=tokens_output,
                cost_eur=cost_eur
            )

            self.session.add(classification)
            await self.session.commit()

            return {
                "status": "completed",
                "is_relevant": result["is_relevant"],
                "confidence_score": result["confidence_score"],
                "cost_eur": cost_eur
            }

        except Exception as e:
            logger.exception("classification_error", error=str(e))
            # Store failed classification
            return {"status": "failed", "error": str(e)}

    def _build_classification_prompt(self, article, podcast) -> str:
        """Build classification prompt"""
        content = self.validator.sanitize_content(
            article.content or article.summary,
            max_length=8000
        )

        return f"""You are an article classifier for podcast generation.

**Podcast**: {podcast.name}
**Topics**: {podcast.topics}

**Article**: {article.title}
**Content**: {content}

**Task**: Determine if relevant for podcast.

**Output JSON**:
{{
    "is_relevant": true/false,
    "confidence_score": 0-100,
    "reasoning": "1-2 sentence explanation",
    "extracted_topics": ["topic1", "topic2"],
    "sentiment_score": 0-100
}}

Respond ONLY with valid JSON."""
```

### Phase 7: Batch Classification (4 hours)

**File**: `backend/services/classification_job_service.py`

Implement batch job management as specified in DD-05 Section 5.5.

### Phase 8: Task Integration (2 hours)

Create task executors for:
- `classify_article` task
- `classify_batch` task
- Scheduled daily classification

### Phase 9: Testing (5 hours)

Test all components with mocked LLM responses and real integrations.

### Phase 10: Observability (2 hours)

Add metrics for:
- Classification success/failure rates
- Token usage and costs
- LLM response times
- Confidence score distribution

## Success Criteria

- [ ] Multi-provider LLM support working
- [ ] Prompt injection detection operational
- [ ] Article classification accurate
- [ ] Langfuse tracing complete
- [ ] Cost tracking per classification
- [ ] Batch jobs processing multiple articles
- [ ] All tests passing (80%+ coverage)

## Time Estimates

**Total**: 38 hours

```bash
cat docs/design/DD-05-Article-Classification-System.md
poetry add langfuse openai anthropic httpx
```

Remember: **Security first** - validate all article content for prompt injection!
