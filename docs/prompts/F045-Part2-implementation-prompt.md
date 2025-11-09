# Implementation Prompt: F045-Part2 - Spotify Integration: RSS Feed Generation & Hosting

**Feature ID**: F045-Part2
**Type**: Implementation
**Target Agent**: Developer Agent
**Prerequisites**: F045-Part1 complete, design document approved

---

## Task Overview

Implement Spotify-compliant RSS feed generation and hosting for PodForger podcasts.

**What you're building**:
- RSS feed generation service (converts podcast/episode data to RSS 2.0 XML)
- RSS validation service (validates against Spotify requirements)
- Public RSS endpoint (`GET /api/v1/rss/spotify/{podcast_id}.xml`)
- Redis caching (5-minute TTL) with ETag support
- Cache invalidation mechanism

**Dependencies**: Part 1 (OAuth) must be complete.

---

## TDD Requirements

**Workflow**:
1. 🔴 RED: Write failing tests
2. 🟢 GREEN: Minimal implementation
3. 🔵 REFACTOR: Clean up

**Coverage Target**: 85%+

**Example TDD Flow**:
```python
# 🔴 RED
def test_generate_rss_feed_includes_podcast_title():
    service = SpotifyRSSFeedService(db_session)
    podcast = create_test_podcast(title="Tech News")

    rss_xml = await service.generate_feed(podcast.id)

    assert "<title>Tech News</title>" in rss_xml
    # FAILS - service doesn't exist yet

# 🟢 GREEN
class SpotifyRSSFeedService:
    async def generate_feed(self, podcast_id: int) -> str:
        podcast = await self.db.get(Podcast, podcast_id)
        return f"<rss><channel><title>{podcast.title}</title></channel></rss>"

# 🔵 REFACTOR
# Add proper XML generation, namespaces, validation
```

---

## Implementation Steps

### Step 1: RSS Feed Generation Service (TDD Required)

**🔴 RED - Write Tests First**:

Create `backend/tests/unit/services/test_spotify_rss_service.py`:
```python
class TestSpotifyRSSFeedService:
    @pytest.mark.asyncio
    async def test_generate_feed_returns_valid_xml(self, db_session):
        """Should generate valid XML with RSS 2.0 structure"""
        service = SpotifyRSSFeedService(db_session)
        podcast = await create_test_podcast()

        rss_xml = await service.generate_feed(podcast.id)

        # Verify XML parseable
        tree = ET.fromstring(rss_xml)
        assert tree.tag == "rss"
        assert tree.attrib["version"] == "2.0"
        # FAILS - service doesn't exist

    @pytest.mark.asyncio
    async def test_feed_includes_itunes_namespace(self, db_session):
        """Should include iTunes namespace for podcast metadata"""
        service = SpotifyRSSFeedService(db_session)
        podcast = await create_test_podcast()

        rss_xml = await service.generate_feed(podcast.id)

        assert 'xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd"' in rss_xml
        # FAILS

    # Add 28 more tests (30 total) covering:
    # - Channel metadata
    # - Episode items
    # - Enclosure URLs
    # - Special character escaping
    # - Edge cases
```

**🟢 GREEN - Implement Service**:

Create `backend/app/services/spotify_rss_feed_service.py`:
```python
from lxml import etree as ET
from sqlalchemy.ext.asyncio import AsyncSession
from backend.app.models.podcast import Podcast
from backend.app.models.episode import Episode
from backend.app.core.config import settings
import logging

logger = logging.getLogger(__name__)

class SpotifyRSSFeedService:
    """Generate Spotify-compliant RSS 2.0 feeds"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def generate_feed(self, podcast_id: int) -> str:
        """Generate RSS feed for podcast"""

        # Fetch podcast and episodes
        podcast = await self._fetch_podcast(podcast_id)
        episodes = await self._fetch_published_episodes(podcast_id)

        # Build RSS XML
        rss = self._build_rss_element()
        channel = self._build_channel(podcast)
        rss.append(channel)

        # Add episodes
        for episode in episodes:
            item = self._build_episode_item(episode, podcast)
            channel.append(item)

        # Convert to string
        xml_string = ET.tostring(
            rss,
            encoding="utf-8",
            xml_declaration=True,
            pretty_print=True
        ).decode("utf-8")

        return xml_string

    def _build_rss_element(self) -> ET.Element:
        """Build root RSS element with namespaces"""
        return ET.Element(
            "rss",
            version="2.0",
            nsmap={
                "itunes": "http://www.itunes.com/dtds/podcast-1.0.dtd",
                "spotify": "http://www.spotify.com/ns/rss",
                "content": "http://purl.org/rss/1.0/modules/content/"
            }
        )

    def _build_channel(self, podcast: Podcast) -> ET.Element:
        """Build channel element with podcast metadata"""
        channel = ET.Element("channel")

        # Required elements
        ET.SubElement(channel, "title").text = podcast.title
        ET.SubElement(channel, "link").text = f"{settings.RSS_BASE_URL}/podcasts/{podcast.id}"
        ET.SubElement(channel, "description").text = podcast.description
        ET.SubElement(channel, "language").text = podcast.language or "en"

        # iTunes metadata
        ET.SubElement(channel, "{http://www.itunes.com/dtds/podcast-1.0.dtd}author").text = "PodForger AI"
        ET.SubElement(channel, "{http://www.itunes.com/dtds/podcast-1.0.dtd}email").text = f"podcast-{podcast.id}@podforger.example.com"

        # Image
        image_elem = ET.SubElement(channel, "{http://www.itunes.com/dtds/podcast-1.0.dtd}image")
        image_elem.attrib["href"] = f"{settings.RSS_BASE_URL}/api/v1/podcasts/{podcast.id}/cover"

        # Explicit
        ET.SubElement(channel, "{http://www.itunes.com/dtds/podcast-1.0.dtd}explicit").text = "false"

        # Categories
        self._add_categories(channel, podcast)

        return channel

    def _build_episode_item(self, episode: Episode, podcast: Podcast) -> ET.Element:
        """Build item element for episode"""
        item = ET.Element("item")

        # Required elements
        ET.SubElement(item, "title").text = episode.title
        ET.SubElement(item, "description").text = self._escape_cdata(episode.description or "")
        ET.SubElement(item, "link").text = f"{settings.RSS_BASE_URL}/episodes/{episode.id}"

        # GUID (unique and permanent)
        guid = ET.SubElement(item, "guid")
        guid.text = f"podforger-episode-{episode.id}"
        guid.attrib["isPermaLink"] = "false"

        # Pub date (RFC 822 format)
        if episode.published_at:
            pub_date = episode.published_at.strftime("%a, %d %b %Y %H:%M:%S GMT")
            ET.SubElement(item, "pubDate").text = pub_date

        # Enclosure (audio file)
        enclosure = ET.SubElement(item, "enclosure")
        enclosure.attrib["url"] = self._get_audio_url(episode)
        enclosure.attrib["length"] = str(episode.audio_file_size or 0)
        enclosure.attrib["type"] = "audio/mpeg"

        # iTunes metadata
        if episode.duration_seconds:
            ET.SubElement(item, "{http://www.itunes.com/dtds/podcast-1.0.dtd}duration").text = str(episode.duration_seconds)

        ET.SubElement(item, "{http://www.itunes.com/dtds/podcast-1.0.dtd}explicit").text = "false"
        ET.SubElement(item, "{http://www.itunes.com/dtds/podcast-1.0.dtd}episodeType").text = "full"

        return item

    async def _fetch_podcast(self, podcast_id: int) -> Podcast:
        """Fetch podcast from database"""
        podcast = await self.db.get(Podcast, podcast_id)
        if not podcast:
            raise ValueError(f"Podcast {podcast_id} not found")
        return podcast

    async def _fetch_published_episodes(self, podcast_id: int) -> list[Episode]:
        """Fetch published episodes in reverse chronological order"""
        from sqlalchemy import select
        result = await self.db.execute(
            select(Episode)
            .where(Episode.podcast_id == podcast_id)
            .where(Episode.status == "completed")
            .where(Episode.published == True)
            .order_by(Episode.published_at.desc())
            .limit(100)  # Limit to 100 episodes
        )
        return result.scalars().all()

    def _get_audio_url(self, episode: Episode) -> str:
        """Generate audio enclosure URL"""
        return f"{settings.AUDIO_BASE_URL}/episodes/{episode.id}/audio.mp3"

    def _escape_cdata(self, text: str) -> str:
        """Escape text for CDATA"""
        return text.replace("]]>", "]]&gt;")

    def _add_categories(self, channel: ET.Element, podcast: Podcast):
        """Add iTunes categories"""
        # Default categories
        categories = ["Technology", "News"]

        for category in categories:
            cat_elem = ET.SubElement(channel, "{http://www.itunes.com/dtds/podcast-1.0.dtd}category")
            cat_elem.attrib["text"] = category
```

**Run tests** → should pass

---

### Step 2: RSS Validation Service (TDD Required)

**🔴 RED - Write Tests**:
```python
class TestSpotifyRSSValidator:
    def test_valid_feed_passes_validation(self):
        """Should validate correct RSS feed"""
        validator = SpotifyRSSValidator()
        rss_xml = generate_valid_rss_feed()

        result = validator.validate(rss_xml)

        assert result.valid == True
        assert len(result.errors) == 0
        # FAILS - validator doesn't exist

    def test_missing_itunes_image_fails(self):
        """Should fail if itunes:image missing"""
        validator = SpotifyRSSValidator()
        rss_xml = generate_rss_without_image()

        result = validator.validate(rss_xml)

        assert result.valid == False
        assert "itunes:image" in str(result.errors)
        # FAILS

    # Add 13 more validation tests
```

**🟢 GREEN - Implement Validator**:

Create `backend/app/services/spotify_rss_validator.py`:
```python
from lxml import etree as ET
from dataclasses import dataclass

@dataclass
class ValidationResult:
    valid: bool
    errors: list[str]
    warnings: list[str]
    spotify_ready: bool

class SpotifyRSSValidator:
    """Validate RSS feeds against Spotify requirements"""

    def validate(self, rss_xml: str) -> ValidationResult:
        """Validate RSS feed"""
        errors = []
        warnings = []

        try:
            tree = ET.fromstring(rss_xml.encode())
        except ET.XMLSyntaxError as e:
            return ValidationResult(
                valid=False,
                errors=[f"Invalid XML: {str(e)}"],
                warnings=[],
                spotify_ready=False
            )

        # Check RSS version
        if tree.attrib.get("version") != "2.0":
            errors.append("RSS version must be 2.0")

        # Check required channel elements
        channel = tree.find("channel")
        if channel is None:
            errors.append("Missing <channel> element")
            return ValidationResult(False, errors, warnings, False)

        # Required elements
        required_elements = ["title", "link", "description"]
        for elem in required_elements:
            if channel.find(elem) is None:
                errors.append(f"Missing required <{elem}> element")

        # iTunes image required
        itunes_ns = "{http://www.itunes.com/dtds/podcast-1.0.dtd}"
        if channel.find(f"{itunes_ns}image") is None:
            errors.append("Missing <itunes:image> element (required by Spotify)")

        # Check episodes
        items = channel.findall("item")
        if len(items) == 0:
            warnings.append("No episodes found (Spotify requires at least 1)")

        # Validate each episode
        for idx, item in enumerate(items):
            self._validate_episode(item, idx + 1, errors, warnings)

        valid = len(errors) == 0
        spotify_ready = valid and len(warnings) == 0

        return ValidationResult(valid, errors, warnings, spotify_ready)

    def _validate_episode(self, item: ET.Element, episode_num: int, errors: list, warnings: list):
        """Validate episode item"""
        # Required: enclosure
        enclosure = item.find("enclosure")
        if enclosure is None:
            errors.append(f"Episode {episode_num}: Missing <enclosure>")
        else:
            # Check enclosure attributes
            if not enclosure.attrib.get("url"):
                errors.append(f"Episode {episode_num}: Enclosure missing URL")
            if not enclosure.attrib.get("type"):
                errors.append(f"Episode {episode_num}: Enclosure missing type")
            if not enclosure.attrib.get("length"):
                warnings.append(f"Episode {episode_num}: Enclosure missing length")

        # Recommended: duration
        itunes_ns = "{http://www.itunes.com/dtds/podcast-1.0.dtd}"
        if item.find(f"{itunes_ns}duration") is None:
            warnings.append(f"Episode {episode_num}: Missing <itunes:duration>")
```

**Run tests** → should pass

---

### Step 3: Public RSS Endpoint & Caching (TDD Required)

**🔴 RED - Write Integration Tests**:
```python
class TestSpotifyRSSEndpoints:
    @pytest.mark.asyncio
    async def test_get_rss_feed_returns_xml(self, client: AsyncClient):
        """Should return RSS XML for podcast"""
        podcast = await create_test_podcast()
        episode = await create_test_episode(podcast_id=podcast.id, published=True)

        response = await client.get(f"/api/v1/rss/spotify/{podcast.id}.xml")

        assert response.status_code == 200
        assert response.headers["content-type"] == "application/rss+xml; charset=utf-8"
        assert podcast.title in response.text
        # FAILS - endpoint doesn't exist

    @pytest.mark.asyncio
    async def test_rss_feed_cached_for_5_minutes(self, client: AsyncClient, redis_client):
        """Should cache RSS feed in Redis"""
        podcast = await create_test_podcast()

        # First request
        response1 = await client.get(f"/api/v1/rss/spotify/{podcast.id}.xml")

        # Check cache
        cached = await redis_client.get(f"rss:spotify:{podcast.id}")
        assert cached is not None

        # Second request (should be cached)
        response2 = await client.get(f"/api/v1/rss/spotify/{podcast.id}.xml")

        assert response1.text == response2.text
        # FAILS - caching not implemented
```

**🟢 GREEN - Implement Endpoint**:

Create `backend/app/api/v1/rss/spotify.py`:
```python
from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.ext.asyncio import AsyncSession
from redis.asyncio import Redis
from backend.app.core.database import get_db
from backend.app.core.redis import get_redis
from backend.app.services.spotify_rss_feed_service import SpotifyRSSFeedService
import hashlib
import logging

router = APIRouter(prefix="/rss/spotify", tags=["RSS Feeds"])
logger = logging.getLogger(__name__)

@router.get("/{podcast_id}.xml")
async def get_spotify_rss_feed(
    podcast_id: int,
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis)
):
    """Public RSS feed for Spotify for Podcasters"""

    # Check cache first
    cache_key = f"rss:spotify:{podcast_id}"
    cached_feed = await redis.get(cache_key)

    if cached_feed:
        logger.info(f"RSS feed cache hit for podcast {podcast_id}")
        return Response(
            content=cached_feed,
            media_type="application/rss+xml; charset=utf-8",
            headers={
                "Cache-Control": "public, max-age=300",
                "ETag": hashlib.sha256(cached_feed.encode()).hexdigest()[:16]
            }
        )

    # Generate feed
    try:
        service = SpotifyRSSFeedService(db)
        rss_xml = await service.generate_feed(podcast_id)

        # Cache for 5 minutes
        await redis.setex(cache_key, 300, rss_xml)

        logger.info(f"Generated and cached RSS feed for podcast {podcast_id}")

        return Response(
            content=rss_xml,
            media_type="application/rss+xml; charset=utf-8",
            headers={
                "Cache-Control": "public, max-age=300",
                "ETag": hashlib.sha256(rss_xml.encode()).hexdigest()[:16]
            }
        )

    except ValueError as e:
        logger.error(f"Podcast {podcast_id} not found: {e}")
        raise HTTPException(status_code=404, detail="Podcast not found")
    except Exception as e:
        logger.error(f"RSS generation error for podcast {podcast_id}: {e}")
        raise HTTPException(status_code=503, detail="RSS feed temporarily unavailable")

@router.post("/{podcast_id}/invalidate-cache")
async def invalidate_rss_cache(
    podcast_id: int,
    redis: Redis = Depends(get_redis)
):
    """Invalidate RSS cache (internal use)"""
    cache_key = f"rss:spotify:{podcast_id}"
    await redis.delete(cache_key)
    logger.info(f"Invalidated RSS cache for podcast {podcast_id}")
    return {"success": True, "message": f"RSS cache invalidated for podcast {podcast_id}"}
```

**Register router**:
```python
# backend/app/main.py
from backend.app.api.v1.rss import spotify as rss_router

app.include_router(rss_router.router, prefix="/api/v1")
```

**Run tests** → should pass

---

### Step 4: Validation Endpoint (TDD Required)

Implement `POST /api/v1/integrations/spotify/{podcast_id}/validate-rss` endpoint using `SpotifyRSSValidator`.

---

## Security Checklist

- [ ] RSS feed contains NO user personal data
- [ ] RSS feed contains NO OAuth credentials
- [ ] XML injection prevented (use lxml, no string concatenation)
- [ ] CDATA sections properly escaped
- [ ] Rate limiting applied to public endpoint (100 req/min)
- [ ] No sensitive data logged

---

## Definition of Done

- [ ] RSS generation service implemented
- [ ] RSS validation service implemented
- [ ] Public RSS endpoint functional
- [ ] Redis caching working (5-min TTL)
- [ ] Cache invalidation working
- [ ] ETag support implemented
- [ ] 85%+ test coverage
- [ ] All tests passing
- [ ] Performance targets met (< 500ms generation, < 50ms cached)
- [ ] docs/api-design.md updated

---

**Start with Step 1: RSS Generation Service. Follow TDD strictly. Good luck!**
