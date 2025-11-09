# Design Document: F036-Part2 - RSS Feed Generation Service & API Endpoints

**Feature ID**: F036-Part2
**Feature Name**: RSS Feed Generation per Podcast - Part 2: RSS Generation Service & API Endpoints
**Priority**: HIGH
**Effort Estimate**: Medium (2-3 days)
**Dependencies**: F036-Part1 (Database Schema & Metadata Service)
**Phase**: 2 Completion
**Created**: 2025-11-09
**Status**: Planning

---

## 1. Overview

### 1.1 Purpose

Implement RSS 2.0 feed generation service and API endpoints to serve podcast feeds compatible with all major podcast apps (Apple Podcasts, Spotify, Pocket Casts, Overcast, etc.).

### 1.2 Problem Statement

**Current State** (after Part 1):
- Database schema exists (`podcast_rss_config` table)
- RSSMetadataService manages RSS metadata
- No RSS XML generation capability
- No public feed endpoint
- No feed validation
- Users cannot subscribe to podcasts via RSS URL

**Consequences Without RSS Feed Generation**:
1. **No Distribution**: Podcasts cannot be added to Apple Podcasts, Spotify
2. **No Subscriptions**: Users cannot subscribe in podcast apps
3. **No Discovery**: Podcasts not indexed by podcast directories
4. **Platform Lock-in**: Users can only listen on PodForger.com
5. **Missing Standard Compliance**: Cannot validate feeds against RSS 2.0 spec

### 1.3 Goals

**Primary Goals**:
- Generate valid RSS 2.0 XML with iTunes podcast namespace
- Serve public RSS feed via GET endpoint
- Implement authenticated RSS config management endpoints
- Validate feeds against RSS 2.0 and Apple Podcasts requirements
- Add ETag/caching headers for performance
- Achieve 85%+ test coverage

**Secondary Goals**:
- Support conditional GET requests (304 Not Modified)
- XML syntax validation
- Podcast directory submission compatibility
- Feed caching for performance
- Error handling for missing/incomplete metadata

### 1.4 Non-Goals

- **Frontend RSS configuration UI** (Part 3 - Frontend)
- **Google Podcasts metadata** (future enhancement)
- **Spotify-specific tags** (future enhancement)
- **Feed statistics/analytics** (future feature)
- **Feed encryption** (not required for RSS 2.0)

### 1.5 Success Criteria

✅ RSSFeedGenerationService generates valid RSS 2.0 XML
✅ Public feed endpoint serves XML with correct Content-Type
✅ RSS config CRUD endpoints work with authentication
✅ Feed validation detects missing required fields
✅ ETag headers enable conditional GET (304 responses)
✅ 85%+ test coverage (service + endpoints)
✅ All tests passing
✅ docs/api-design.md updated with 4 new endpoints
✅ No linting or security errors

---

## 2. Database Changes

### 2.1 New Tables

**No new tables required** for Part 2. Uses existing `podcast_rss_config` from Part 1.

---

### 2.2 Modified Tables

**No table modifications required** for Part 2.

---

### 2.3 Migration Details

**No migration required** for Part 2 (uses Part 1 schema).

---

## 3. API Changes

### API Changes Required
- [X] **YES** - 4 new API endpoints

---

### 3.1 Public RSS Feed Endpoint

#### Endpoint: GET /api/v1/public/podcasts/{podcast_id}/feed

**Purpose**: Serve RSS 2.0 XML feed for podcast (public, unauthenticated).

**Authentication**: None (public endpoint)

**Authorization**: None (publicly accessible)

**URL Parameters**:
- `podcast_id` (integer, required) - ID of the podcast

**Query Parameters**: None

**Request Headers**:
- `If-None-Match` (optional) - ETag from previous request for conditional GET

**Request Body**: None

**Response** (200 OK):
```http
HTTP/1.1 200 OK
Content-Type: application/rss+xml; charset=utf-8
ETag: "abc123def456"
Cache-Control: public, max-age=3600
Last-Modified: Fri, 09 Nov 2025 12:00:00 GMT

<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd">
  <channel>
    <title>Tech News Daily</title>
    <link>https://podforger.com/podcasts/123</link>
    <description>Daily technology news podcast</description>
    <language>en</language>
    <itunes:author>John Doe</itunes:author>
    <itunes:category text="Technology">
      <itunes:category text="Tech News"/>
    </itunes:category>
    <itunes:explicit>no</itunes:explicit>
    <itunes:image href="https://podforger.com/api/v1/podcasts/123/cover"/>
    <itunes:owner>
      <itunes:name>Jane Smith</itunes:name>
      <itunes:email>jane@example.com</itunes:email>
    </itunes:owner>
    <item>
      <title>Episode 1: AI Breakthrough</title>
      <link>https://podforger.com/episodes/456</link>
      <description>Discussion of latest AI developments</description>
      <pubDate>Thu, 08 Nov 2025 09:00:00 GMT</pubDate>
      <enclosure url="https://podforger.com/api/v1/episodes/456/audio" length="15234567" type="audio/mpeg"/>
      <guid isPermaLink="false">episode-456</guid>
      <itunes:duration>1234</itunes:duration>
      <itunes:explicit>no</itunes:explicit>
    </item>
  </channel>
</rss>
```

**Response** (304 Not Modified - when ETag matches):
```http
HTTP/1.1 304 Not Modified
ETag: "abc123def456"
Cache-Control: public, max-age=3600
```

**Response** (404 Not Found):
```json
{
  "detail": "Podcast not found"
}
```

**Response** (422 Unprocessable Entity - incomplete RSS config):
```json
{
  "detail": "RSS configuration incomplete. Missing required fields: itunes_author, itunes_owner_email"
}
```

**Example cURL**:
```bash
curl https://podforger.com/api/v1/public/podcasts/123/feed

# With conditional GET
curl -H "If-None-Match: \"abc123def456\"" \
     https://podforger.com/api/v1/public/podcasts/123/feed
```

---

### 3.2 Get RSS Config Endpoint

#### Endpoint: GET /api/v1/podcasts/{podcast_id}/rss-config

**Purpose**: Retrieve RSS configuration for podcast (authenticated).

**Authentication**: Required (JWT token)

**Authorization**: User must own the podcast OR be admin

**URL Parameters**:
- `podcast_id` (integer, required) - ID of the podcast

**Query Parameters**: None

**Request Headers**:
- `Authorization: Bearer <token>` (required)

**Request Body**: None

**Response** (200 OK):
```json
{
  "id": 1,
  "podcastId": 123,
  "itunesCategory": "Technology",
  "itunesSubcategory": "Tech News",
  "itunesExplicit": "no",
  "itunesAuthor": "John Doe",
  "itunesOwnerName": "Jane Smith",
  "itunesOwnerEmail": "jane@example.com",
  "itunesType": "episodic",
  "itunesCopyright": "© 2025 PodForger",
  "itunesSubtitle": "AI-powered tech news",
  "itunesSummary": "Full summary of the podcast",
  "itunesKeywords": "tech, AI, news",
  "languageCode": "en",
  "managingEditor": "editor@example.com",
  "webMaster": "webmaster@example.com",
  "createdAt": "2025-11-09T12:00:00Z",
  "updatedAt": "2025-11-09T12:00:00Z"
}
```

**Response** (404 Not Found):
```json
{
  "detail": "RSS configuration not found for podcast"
}
```

**Response** (403 Forbidden):
```json
{
  "detail": "Not authorized to access this podcast's RSS config"
}
```

**Example cURL**:
```bash
curl -H "Authorization: Bearer <token>" \
     https://podforger.com/api/v1/podcasts/123/rss-config
```

---

### 3.3 Update RSS Config Endpoint

#### Endpoint: PATCH /api/v1/podcasts/{podcast_id}/rss-config

**Purpose**: Update RSS configuration for podcast (authenticated).

**Authentication**: Required (JWT token)

**Authorization**: User must own the podcast OR be admin

**URL Parameters**:
- `podcast_id` (integer, required) - ID of the podcast

**Query Parameters**: None

**Request Headers**:
- `Authorization: Bearer <token>` (required)
- `Content-Type: application/json` (required)

**Request Body** (partial update, all fields optional):
```json
{
  "itunesCategory": "Technology",
  "itunesSubcategory": "Tech News",
  "itunesExplicit": "no",
  "itunesAuthor": "John Doe Updated",
  "itunesOwnerName": "Jane Smith",
  "itunesOwnerEmail": "jane.new@example.com",
  "itunesType": "episodic",
  "itunesCopyright": "© 2025 PodForger Inc",
  "itunesSubtitle": "Updated subtitle",
  "itunesSummary": "Updated full summary",
  "itunesKeywords": "tech, AI, news, innovation",
  "languageCode": "en",
  "managingEditor": "editor@example.com",
  "webMaster": "webmaster@example.com"
}
```

**Response** (200 OK):
```json
{
  "id": 1,
  "podcastId": 123,
  "itunesCategory": "Technology",
  "itunesSubcategory": "Tech News",
  "itunesExplicit": "no",
  "itunesAuthor": "John Doe Updated",
  "itunesOwnerName": "Jane Smith",
  "itunesOwnerEmail": "jane.new@example.com",
  "itunesType": "episodic",
  "itunesCopyright": "© 2025 PodForger Inc",
  "itunesSubtitle": "Updated subtitle",
  "itunesSummary": "Updated full summary",
  "itunesKeywords": "tech, AI, news, innovation",
  "languageCode": "en",
  "managingEditor": "editor@example.com",
  "webMaster": "webmaster@example.com",
  "createdAt": "2025-11-09T12:00:00Z",
  "updatedAt": "2025-11-09T13:30:00Z"
}
```

**Response** (404 Not Found):
```json
{
  "detail": "RSS configuration not found for podcast"
}
```

**Response** (403 Forbidden):
```json
{
  "detail": "Not authorized to update this podcast's RSS config"
}
```

**Response** (422 Validation Error):
```json
{
  "detail": [
    {
      "loc": ["body", "itunesOwnerEmail"],
      "msg": "value is not a valid email address",
      "type": "value_error.email"
    }
  ]
}
```

**Example cURL**:
```bash
curl -X PATCH \
     -H "Authorization: Bearer <token>" \
     -H "Content-Type: application/json" \
     -d '{"itunesAuthor": "John Doe Updated"}' \
     https://podforger.com/api/v1/podcasts/123/rss-config
```

---

### 3.4 Validate RSS Feed Endpoint

#### Endpoint: POST /api/v1/podcasts/{podcast_id}/rss-config/validate

**Purpose**: Validate RSS feed against RSS 2.0 and Apple Podcasts requirements (authenticated).

**Authentication**: Required (JWT token)

**Authorization**: User must own the podcast OR be admin

**URL Parameters**:
- `podcast_id` (integer, required) - ID of the podcast

**Query Parameters**: None

**Request Headers**:
- `Authorization: Bearer <token>` (required)

**Request Body**: None

**Response** (200 OK - Valid Feed):
```json
{
  "valid": true,
  "errors": [],
  "warnings": [
    "itunes:subtitle is recommended for better podcast app display"
  ],
  "feedUrl": "https://podforger.com/api/v1/public/podcasts/123/feed"
}
```

**Response** (200 OK - Invalid Feed):
```json
{
  "valid": false,
  "errors": [
    "Required field missing: itunes:author",
    "Required field missing: itunes:owner/itunes:email",
    "No episodes found for podcast"
  ],
  "warnings": [
    "itunes:subtitle is recommended for better podcast app display",
    "itunes:keywords helps with discoverability"
  ],
  "feedUrl": "https://podforger.com/api/v1/public/podcasts/123/feed"
}
```

**Response** (404 Not Found):
```json
{
  "detail": "Podcast not found"
}
```

**Response** (403 Forbidden):
```json
{
  "detail": "Not authorized to validate this podcast's RSS feed"
}
```

**Example cURL**:
```bash
curl -X POST \
     -H "Authorization: Bearer <token>" \
     https://podforger.com/api/v1/podcasts/123/rss-config/validate
```

---

### 3.5 API Documentation Update

**File**: `docs/api-design.md`

**Sections to Update**:
- [ ] Add 4 new endpoints to API inventory
- [ ] Document RSS Feed endpoints section
- [ ] Document authentication/authorization requirements
- [ ] Document response schemas
- [ ] Document error codes
- [ ] Add examples for each endpoint

---

## 4. Seed Data Requirements

### Seed Data Required
- [ ] **NO** - No seed data required

RSS configuration is created per-podcast by users via API.

---

## 5. Test Requirements

### 5.1 Test Coverage Target

**Target**: 85%+ test coverage for all new code.

---

### 5.2 Unit Tests

#### Test File: `backend/tests/unit/services/test_rss_feed_generation_service.py`

**Test Cases** (25+ tests):

**1. RSS XML Generation**:
```python
@pytest.mark.asyncio
async def test_generate_rss_feed_with_complete_metadata(db_session):
    """Test RSS feed generation with all iTunes metadata"""
    service = RSSFeedGenerationService(db_session)

    podcast = create_test_podcast(id=1, title='Tech News')
    rss_config = create_test_rss_config(
        podcast_id=1,
        itunes_category='Technology',
        itunes_author='John Doe',
        itunes_owner_email='jane@example.com'
    )
    episodes = [
        create_test_episode(id=1, podcast_id=1, title='Episode 1'),
        create_test_episode(id=2, podcast_id=1, title='Episode 2')
    ]

    xml = await service.generate_rss_feed(podcast_id=1)

    assert '<?xml version="1.0" encoding="UTF-8"?>' in xml
    assert '<rss version="2.0"' in xml
    assert 'xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd"' in xml
    assert '<title>Tech News</title>' in xml
    assert '<itunes:author>John Doe</itunes:author>' in xml
    assert '<itunes:category text="Technology"' in xml
    assert '<item>' in xml  # Has episodes

@pytest.mark.asyncio
async def test_generate_rss_feed_escapes_html_special_characters():
    """Test that special characters are properly escaped in XML"""
    service = RSSFeedGenerationService(db_session)

    podcast = create_test_podcast(title='Tech & Innovation <News>')

    xml = await service.generate_rss_feed(podcast_id=1)

    assert '&amp;' in xml  # & → &amp;
    assert '&lt;' in xml   # < → &lt;
    assert '&gt;' in xml   # > → &gt;
    assert not '<News>' in xml  # Should be escaped

@pytest.mark.asyncio
async def test_generate_rss_feed_includes_all_itunes_fields():
    """Test that all iTunes namespace fields are included"""
    service = RSSFeedGenerationService(db_session)

    rss_config = create_test_rss_config(
        itunes_category='Technology',
        itunes_subcategory='Tech News',
        itunes_explicit='no',
        itunes_author='John Doe',
        itunes_owner_name='Jane Smith',
        itunes_owner_email='jane@example.com',
        itunes_type='episodic',
        itunes_copyright='© 2025',
        itunes_subtitle='Short subtitle',
        itunes_summary='Full summary',
        itunes_keywords='tech, AI'
    )

    xml = await service.generate_rss_feed(podcast_id=1)

    assert '<itunes:category text="Technology">' in xml
    assert '<itunes:category text="Tech News"/>' in xml
    assert '<itunes:explicit>no</itunes:explicit>' in xml
    assert '<itunes:author>John Doe</itunes:author>' in xml
    assert '<itunes:owner>' in xml
    assert '<itunes:name>Jane Smith</itunes:name>' in xml
    assert '<itunes:email>jane@example.com</itunes:email>' in xml
    assert '<itunes:type>episodic</itunes:type>' in xml
    assert '<copyright>© 2025</copyright>' in xml
    assert '<itunes:subtitle>Short subtitle</itunes:subtitle>' in xml
    assert '<itunes:summary>Full summary</itunes:summary>' in xml
    assert '<itunes:keywords>tech, AI</itunes:keywords>' in xml
```

**2. Episode Items**:
```python
@pytest.mark.asyncio
async def test_generate_rss_feed_includes_episode_items():
    """Test that episodes are included as <item> elements"""
    service = RSSFeedGenerationService(db_session)

    episodes = [
        create_test_episode(
            id=1,
            podcast_id=1,
            title='Episode 1',
            description='Description 1',
            publication_date=datetime(2025, 11, 8, 9, 0, 0),
            audio_file_url='https://cdn.com/ep1.mp3',
            audio_file_size=15234567,
            duration_seconds=1234
        )
    ]

    xml = await service.generate_rss_feed(podcast_id=1)

    assert '<item>' in xml
    assert '<title>Episode 1</title>' in xml
    assert '<description>Description 1</description>' in xml
    assert '<pubDate>Thu, 08 Nov 2025 09:00:00 GMT</pubDate>' in xml
    assert '<enclosure url="https://cdn.com/ep1.mp3" length="15234567" type="audio/mpeg"/>' in xml
    assert '<guid isPermaLink="false">episode-1</guid>' in xml
    assert '<itunes:duration>1234</itunes:duration>' in xml

@pytest.mark.asyncio
async def test_generate_rss_feed_sorts_episodes_by_publication_date_desc():
    """Test that episodes are sorted newest first"""
    service = RSSFeedGenerationService(db_session)

    episodes = [
        create_test_episode(id=1, publication_date=datetime(2025, 11, 6)),
        create_test_episode(id=2, publication_date=datetime(2025, 11, 8)),
        create_test_episode(id=3, publication_date=datetime(2025, 11, 7))
    ]

    xml = await service.generate_rss_feed(podcast_id=1)

    # Parse XML and verify order
    # Episode 2 (Nov 8) should come first, then 3 (Nov 7), then 1 (Nov 6)
    assert xml.index('episode-2') < xml.index('episode-3')
    assert xml.index('episode-3') < xml.index('episode-1')
```

**3. Error Handling**:
```python
@pytest.mark.asyncio
async def test_generate_rss_feed_raises_error_if_podcast_not_found():
    """Test error when podcast doesn't exist"""
    service = RSSFeedGenerationService(db_session)

    with pytest.raises(ValueError, match="Podcast not found"):
        await service.generate_rss_feed(podcast_id=99999)

@pytest.mark.asyncio
async def test_generate_rss_feed_raises_error_if_rss_config_missing():
    """Test error when RSS config not set up"""
    service = RSSFeedGenerationService(db_session)

    podcast = create_test_podcast(id=1)  # No RSS config

    with pytest.raises(ValueError, match="RSS configuration not found"):
        await service.generate_rss_feed(podcast_id=1)
```

**4. Feed Validation**:
```python
@pytest.mark.asyncio
async def test_validate_feed_passes_with_complete_config():
    """Test validation passes with all required fields"""
    service = RSSFeedGenerationService(db_session)

    podcast = create_test_podcast_with_complete_rss_config()

    result = await service.validate_feed(podcast_id=1)

    assert result['valid'] is True
    assert len(result['errors']) == 0

@pytest.mark.asyncio
async def test_validate_feed_fails_with_missing_required_fields():
    """Test validation detects missing required fields"""
    service = RSSFeedGenerationService(db_session)

    rss_config = create_test_rss_config(
        itunes_author=None,  # Required
        itunes_owner_email=None  # Required
    )

    result = await service.validate_feed(podcast_id=1)

    assert result['valid'] is False
    assert 'itunes:author' in str(result['errors'])
    assert 'itunes:owner/itunes:email' in str(result['errors'])

@pytest.mark.asyncio
async def test_validate_feed_includes_warnings_for_recommended_fields():
    """Test validation includes warnings for missing recommended fields"""
    service = RSSFeedGenerationService(db_session)

    rss_config = create_test_rss_config(
        itunes_subtitle=None,  # Recommended
        itunes_keywords=None  # Recommended
    )

    result = await service.validate_feed(podcast_id=1)

    assert len(result['warnings']) > 0
    assert any('subtitle' in w.lower() for w in result['warnings'])
```

**5. ETag Generation**:
```python
def test_generate_etag_for_feed():
    """Test ETag generation based on feed content"""
    service = RSSFeedGenerationService(db_session)

    xml = '<rss>...</rss>'

    etag = service.generate_etag(xml)

    assert etag is not None
    assert len(etag) > 0
    assert etag == service.generate_etag(xml)  # Same input = same ETag

def test_generate_etag_changes_when_content_changes():
    """Test ETag changes when feed content changes"""
    service = RSSFeedGenerationService(db_session)

    xml1 = '<rss><title>V1</title></rss>'
    xml2 = '<rss><title>V2</title></rss>'

    etag1 = service.generate_etag(xml1)
    etag2 = service.generate_etag(xml2)

    assert etag1 != etag2
```

---

#### Test File: `backend/tests/unit/api/test_rss_api.py`

**Test Cases** (20+ tests):

**1. Public Feed Endpoint**:
```python
@pytest.mark.asyncio
async def test_get_public_feed_returns_xml(client):
    """Test public feed endpoint returns valid RSS XML"""
    response = await client.get('/api/v1/public/podcasts/1/feed')

    assert response.status_code == 200
    assert response.headers['content-type'] == 'application/rss+xml; charset=utf-8'
    assert '<?xml version="1.0"' in response.text
    assert '<rss version="2.0"' in response.text

@pytest.mark.asyncio
async def test_get_public_feed_includes_etag_header(client):
    """Test public feed includes ETag header"""
    response = await client.get('/api/v1/public/podcasts/1/feed')

    assert 'etag' in response.headers
    assert response.headers['etag'].startswith('"')
    assert response.headers['etag'].endswith('"')

@pytest.mark.asyncio
async def test_get_public_feed_returns_304_when_etag_matches(client):
    """Test conditional GET returns 304 Not Modified"""
    # First request
    response1 = await client.get('/api/v1/public/podcasts/1/feed')
    etag = response1.headers['etag']

    # Second request with If-None-Match
    response2 = await client.get(
        '/api/v1/public/podcasts/1/feed',
        headers={'If-None-Match': etag}
    )

    assert response2.status_code == 304
    assert response2.text == ''

@pytest.mark.asyncio
async def test_get_public_feed_returns_404_if_podcast_not_found(client):
    """Test 404 when podcast doesn't exist"""
    response = await client.get('/api/v1/public/podcasts/99999/feed')

    assert response.status_code == 404
```

**2. Get RSS Config Endpoint**:
```python
@pytest.mark.asyncio
async def test_get_rss_config_requires_authentication(client):
    """Test endpoint requires authentication"""
    response = await client.get('/api/v1/podcasts/1/rss-config')

    assert response.status_code == 401

@pytest.mark.asyncio
async def test_get_rss_config_returns_config(authenticated_client, test_podcast):
    """Test authenticated request returns RSS config"""
    response = await authenticated_client.get(f'/api/v1/podcasts/{test_podcast.id}/rss-config')

    assert response.status_code == 200
    data = response.json()
    assert data['podcastId'] == test_podcast.id
    assert 'itunesCategory' in data
    assert 'itunesAuthor' in data

@pytest.mark.asyncio
async def test_get_rss_config_returns_403_if_not_owner(authenticated_client):
    """Test 403 when user doesn't own podcast"""
    other_users_podcast = create_test_podcast(user_id=999)

    response = await authenticated_client.get(f'/api/v1/podcasts/{other_users_podcast.id}/rss-config')

    assert response.status_code == 403
```

**3. Update RSS Config Endpoint**:
```python
@pytest.mark.asyncio
async def test_update_rss_config_updates_fields(authenticated_client, test_podcast):
    """Test PATCH updates RSS config fields"""
    response = await authenticated_client.patch(
        f'/api/v1/podcasts/{test_podcast.id}/rss-config',
        json={'itunesAuthor': 'New Author Name'}
    )

    assert response.status_code == 200
    data = response.json()
    assert data['itunesAuthor'] == 'New Author Name'
    assert data['updatedAt'] != data['createdAt']

@pytest.mark.asyncio
async def test_update_rss_config_validates_email_format(authenticated_client, test_podcast):
    """Test validation of email fields"""
    response = await authenticated_client.patch(
        f'/api/v1/podcasts/{test_podcast.id}/rss-config',
        json={'itunesOwnerEmail': 'not-an-email'}
    )

    assert response.status_code == 422
    assert 'email' in response.json()['detail'][0]['msg'].lower()
```

**4. Validate Feed Endpoint**:
```python
@pytest.mark.asyncio
async def test_validate_feed_returns_validation_results(authenticated_client, test_podcast):
    """Test validation endpoint returns errors and warnings"""
    response = await authenticated_client.post(f'/api/v1/podcasts/{test_podcast.id}/rss-config/validate')

    assert response.status_code == 200
    data = response.json()
    assert 'valid' in data
    assert 'errors' in data
    assert 'warnings' in data
    assert 'feedUrl' in data
```

---

### 5.3 Integration Tests

**File**: `backend/tests/integration/test_rss_feed_integration.py`

**Test Cases** (8+ tests):

1. `test_create_podcast_rss_config_and_generate_feed_end_to_end`
2. `test_update_rss_config_and_verify_feed_changes`
3. `test_public_feed_serves_all_completed_episodes`
4. `test_feed_validation_detects_incomplete_config`
5. `test_conditional_get_with_etag_avoids_regeneration`
6. `test_feed_xml_parses_with_standard_xml_parser`
7. `test_feed_validates_against_rss_2_0_schema`
8. `test_multiple_concurrent_feed_requests_handle_caching`

---

## 6. Security Considerations

### 6.1 Input Validation

**XML Special Characters**:
- All user input must be XML-escaped before inclusion in RSS feed
- Characters to escape: `<`, `>`, `&`, `"`, `'`
- Use standard XML escaping library (no manual string replacement)

**Implementation**:
```python
import xml.etree.ElementTree as ET

def escape_xml(text: str) -> str:
    """Escape special characters for XML"""
    # Use ET's built-in escaping
    element = ET.Element('temp')
    element.text = text
    return ET.tostring(element, encoding='unicode').replace('<temp>', '').replace('</temp>', '')
```

---

### 6.2 Authorization

**Endpoint Authorization Matrix**:

| Endpoint | Authentication | Authorization |
|----------|----------------|---------------|
| GET /public/podcasts/{id}/feed | None | Public |
| GET /podcasts/{id}/rss-config | Required | Podcast owner OR admin |
| PATCH /podcasts/{id}/rss-config | Required | Podcast owner OR admin |
| POST /podcasts/{id}/rss-config/validate | Required | Podcast owner OR admin |

**Authorization Implementation**:
```python
async def verify_podcast_ownership(
    podcast_id: int,
    current_user: User,
    db: AsyncSession
) -> bool:
    """Verify user owns podcast or is admin"""
    if current_user.is_admin:
        return True

    podcast = await db.get(Podcast, podcast_id)
    return podcast.user_id == current_user.id
```

---

### 6.3 Security Checklist

- [ ] **XML Injection Prevention**: All user input XML-escaped
- [ ] **XSS Prevention**: Feed content sanitized
- [ ] **Authorization**: Authenticated endpoints check ownership
- [ ] **Rate Limiting**: Public feed endpoint rate-limited (future)
- [ ] **SSRF Prevention**: No user-controlled URLs in feed
- [ ] **Cache Poisoning**: ETag based on content hash only
- [ ] **Information Disclosure**: Error messages don't leak sensitive data

---

## 7. Performance Considerations

### 7.1 Performance Requirements

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| Feed Generation Time | < 500ms | Service method timing |
| Feed Response Time | < 1s | API endpoint response time |
| Cache Hit Rate | > 80% | ETag 304 responses / total requests |
| Concurrent Requests | 100+ | Load testing |

---

### 7.2 Caching Strategy

**ETag-Based Conditional GET**:
```python
def generate_etag(feed_xml: str) -> str:
    """Generate ETag from feed content hash"""
    import hashlib
    return hashlib.sha256(feed_xml.encode()).hexdigest()[:16]

async def get_public_feed(podcast_id: int, if_none_match: str = None):
    """Serve feed with ETag caching"""
    xml = await generate_rss_feed(podcast_id)
    etag = f'"{generate_etag(xml)}"'

    if if_none_match == etag:
        return Response(status_code=304, headers={'ETag': etag})

    return Response(
        content=xml,
        media_type='application/rss+xml',
        headers={
            'ETag': etag,
            'Cache-Control': 'public, max-age=3600',
            'Last-Modified': datetime.utcnow().strftime('%a, %d %b %Y %H:%M:%S GMT')
        }
    )
```

**Cache Headers**:
- `ETag`: Content hash for conditional GET
- `Cache-Control: public, max-age=3600`: Allow CDN caching for 1 hour
- `Last-Modified`: Feed last update timestamp

---

### 7.3 Performance Optimization

**Database Query Optimization**:
```python
async def generate_rss_feed(podcast_id: int):
    """Optimized feed generation with single query"""
    # Use joinedload to avoid N+1 queries
    query = (
        select(Podcast)
        .options(
            joinedload(Podcast.rss_config),
            joinedload(Podcast.episodes)
                .joinedload(Episode.audio_file)
        )
        .where(Podcast.id == podcast_id)
    )
    result = await db.execute(query)
    podcast = result.unique().scalar_one_or_none()

    # All data loaded in single query, no N+1
```

---

## 8. Implementation Details

### 8.1 Backend Implementation

**Files to Create**:
- `backend/app/services/rss_feed_generation_service.py` - RSS XML generation
- `backend/app/api/v1/rss_feeds.py` - API endpoints
- `backend/app/schemas/rss_feed.py` - Validation response schemas

---

#### Service: RSSFeedGenerationService

**File**: `backend/app/services/rss_feed_generation_service.py`

```python
from typing import Dict, List, Optional
from datetime import datetime
import hashlib
import xml.etree.ElementTree as ET
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import joinedload
from app.models.podcast import Podcast
from app.models.podcast_rss_config import PodcastRSSConfig
from app.models.episode import Episode

class RSSFeedGenerationService:
    """Service for generating RSS 2.0 podcast feeds"""

    ITUNES_NS = 'http://www.itunes.com/dtds/podcast-1.0.dtd'

    def __init__(self, db: AsyncSession):
        self.db = db

    async def generate_rss_feed(self, podcast_id: int) -> str:
        """
        Generate RSS 2.0 XML feed for podcast.

        Args:
            podcast_id: ID of the podcast

        Returns:
            RSS 2.0 XML as string

        Raises:
            ValueError: If podcast or RSS config not found
        """
        # Load podcast with RSS config and episodes (optimized query)
        query = (
            select(Podcast)
            .options(
                joinedload(Podcast.rss_config),
                joinedload(Podcast.episodes)
            )
            .where(Podcast.id == podcast_id)
        )
        result = await self.db.execute(query)
        podcast = result.unique().scalar_one_or_none()

        if not podcast:
            raise ValueError(f"Podcast {podcast_id} not found")

        if not podcast.rss_config:
            raise ValueError(f"RSS configuration not found for podcast {podcast_id}")

        # Build RSS XML
        rss = ET.Element('rss', version='2.0')
        rss.set(f'xmlns:itunes', self.ITUNES_NS)

        channel = ET.SubElement(rss, 'channel')

        # Required channel elements
        self._add_text_element(channel, 'title', podcast.title)
        self._add_text_element(channel, 'link', f'https://podforger.com/podcasts/{podcast.id}')
        self._add_text_element(channel, 'description', podcast.description)
        self._add_text_element(channel, 'language', podcast.rss_config.language_code)

        # iTunes metadata
        config = podcast.rss_config
        if config.itunes_author:
            self._add_text_element(channel, 'itunes:author', config.itunes_author)
        if config.itunes_category:
            self._add_itunes_category(channel, config.itunes_category, config.itunes_subcategory)
        self._add_text_element(channel, 'itunes:explicit', config.itunes_explicit)
        if config.itunes_owner_name and config.itunes_owner_email:
            self._add_itunes_owner(channel, config.itunes_owner_name, config.itunes_owner_email)
        if config.itunes_type:
            self._add_text_element(channel, 'itunes:type', config.itunes_type)
        if config.itunes_copyright:
            self._add_text_element(channel, 'copyright', config.itunes_copyright)
        if config.itunes_subtitle:
            self._add_text_element(channel, 'itunes:subtitle', config.itunes_subtitle)
        if config.itunes_summary:
            self._add_text_element(channel, 'itunes:summary', config.itunes_summary)
        if config.itunes_keywords:
            self._add_text_element(channel, 'itunes:keywords', config.itunes_keywords)

        # Cover image
        if podcast.cover_image:
            self._add_itunes_image(channel, f'https://podforger.com/api/v1/podcasts/{podcast.id}/cover')

        # Episodes (sorted by publication date, newest first)
        episodes = sorted(
            [e for e in podcast.episodes if e.status == 'completed'],
            key=lambda e: e.publication_date,
            reverse=True
        )
        for episode in episodes:
            self._add_episode_item(channel, episode)

        # Generate XML string
        ET.register_namespace('itunes', self.ITUNES_NS)
        xml_str = ET.tostring(rss, encoding='unicode', method='xml')
        return f'<?xml version="1.0" encoding="UTF-8"?>\n{xml_str}'

    def _add_text_element(self, parent: ET.Element, tag: str, text: str):
        """Add text element with XML escaping"""
        elem = ET.SubElement(parent, tag)
        elem.text = text

    def _add_itunes_category(self, parent: ET.Element, category: str, subcategory: Optional[str] = None):
        """Add iTunes category with optional subcategory"""
        cat_elem = ET.SubElement(parent, 'itunes:category', text=category)
        if subcategory:
            ET.SubElement(cat_elem, 'itunes:category', text=subcategory)

    def _add_itunes_owner(self, parent: ET.Element, name: str, email: str):
        """Add iTunes owner element"""
        owner = ET.SubElement(parent, 'itunes:owner')
        self._add_text_element(owner, 'itunes:name', name)
        self._add_text_element(owner, 'itunes:email', email)

    def _add_itunes_image(self, parent: ET.Element, url: str):
        """Add iTunes image element"""
        ET.SubElement(parent, 'itunes:image', href=url)

    def _add_episode_item(self, parent: ET.Element, episode: Episode):
        """Add episode as RSS item"""
        item = ET.SubElement(parent, 'item')

        self._add_text_element(item, 'title', episode.title)
        self._add_text_element(item, 'link', f'https://podforger.com/episodes/{episode.id}')
        self._add_text_element(item, 'description', episode.description or '')
        self._add_text_element(item, 'pubDate', self._format_rfc2822(episode.publication_date))

        # Enclosure (audio file)
        ET.SubElement(item, 'enclosure',
            url=episode.audio_file_url,
            length=str(episode.audio_file_size),
            type='audio/mpeg'
        )

        # GUID
        guid = ET.SubElement(item, 'guid', isPermaLink='false')
        guid.text = f'episode-{episode.id}'

        # iTunes episode metadata
        if episode.duration_seconds:
            self._add_text_element(item, 'itunes:duration', str(episode.duration_seconds))
        self._add_text_element(item, 'itunes:explicit', episode.explicit or 'no')

    def _format_rfc2822(self, dt: datetime) -> str:
        """Format datetime as RFC 2822 (RSS standard)"""
        return dt.strftime('%a, %d %b %Y %H:%M:%S GMT')

    def generate_etag(self, feed_xml: str) -> str:
        """Generate ETag from feed content hash"""
        return hashlib.sha256(feed_xml.encode()).hexdigest()[:16]

    async def validate_feed(self, podcast_id: int) -> Dict:
        """
        Validate RSS feed against requirements.

        Returns:
            Dict with 'valid', 'errors', 'warnings', 'feedUrl' keys
        """
        errors = []
        warnings = []

        # Load podcast and config
        podcast = await self.db.get(Podcast, podcast_id)
        if not podcast:
            errors.append("Podcast not found")
            return {
                'valid': False,
                'errors': errors,
                'warnings': warnings,
                'feedUrl': None
            }

        config = await self.db.scalar(
            select(PodcastRSSConfig).where(PodcastRSSConfig.podcast_id == podcast_id)
        )
        if not config:
            errors.append("RSS configuration not found")

        # Required fields
        if not config or not config.itunes_author:
            errors.append("Required field missing: itunes:author")
        if not config or not config.itunes_owner_email:
            errors.append("Required field missing: itunes:owner/itunes:email")

        # Recommended fields
        if not config or not config.itunes_subtitle:
            warnings.append("itunes:subtitle is recommended for better podcast app display")
        if not config or not config.itunes_keywords:
            warnings.append("itunes:keywords helps with discoverability")

        # Check for episodes
        episodes_count = await self.db.scalar(
            select(func.count(Episode.id)).where(
                Episode.podcast_id == podcast_id,
                Episode.status == 'completed'
            )
        )
        if episodes_count == 0:
            errors.append("No episodes found for podcast")

        return {
            'valid': len(errors) == 0,
            'errors': errors,
            'warnings': warnings,
            'feedUrl': f'https://podforger.com/api/v1/public/podcasts/{podcast_id}/feed'
        }
```

---

#### API Router

**File**: `backend/app/api/v1/rss_feeds.py`

```python
from fastapi import APIRouter, Depends, HTTPException, Header, Response
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.auth import get_current_user, verify_podcast_ownership
from app.services.rss_feed_generation_service import RSSFeedGenerationService
from app.services.rss_metadata_service import RSSMetadataService
from app.schemas.rss_feed import FeedValidationResponse
from app.schemas.podcast_rss import RSSConfigResponse, RSSConfigUpdate

router = APIRouter(tags=['RSS Feeds'])

@router.get(
    '/public/podcasts/{podcast_id}/feed',
    response_class=Response,
    summary='Get RSS feed for podcast',
    description='Publicly accessible RSS 2.0 feed with iTunes namespace'
)
async def get_public_feed(
    podcast_id: int,
    if_none_match: str = Header(None),
    db: AsyncSession = Depends(get_db)
):
    """Serve RSS feed for podcast (public endpoint)"""
    service = RSSFeedGenerationService(db)

    try:
        xml = await service.generate_rss_feed(podcast_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    etag = f'"{service.generate_etag(xml)}"'

    # Conditional GET
    if if_none_match == etag:
        return Response(
            status_code=304,
            headers={'ETag': etag}
        )

    return Response(
        content=xml,
        media_type='application/rss+xml; charset=utf-8',
        headers={
            'ETag': etag,
            'Cache-Control': 'public, max-age=3600',
            'Last-Modified': datetime.utcnow().strftime('%a, %d %b %Y %H:%M:%S GMT')
        }
    )

@router.get(
    '/podcasts/{podcast_id}/rss-config',
    response_model=RSSConfigResponse,
    summary='Get RSS configuration',
    description='Retrieve RSS metadata for podcast (authenticated)'
)
async def get_rss_config(
    podcast_id: int,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get RSS configuration for podcast"""
    if not await verify_podcast_ownership(podcast_id, current_user, db):
        raise HTTPException(status_code=403, detail="Not authorized")

    service = RSSMetadataService(db)
    config = await service.get_rss_config_by_podcast_id(podcast_id)

    if not config:
        raise HTTPException(status_code=404, detail="RSS configuration not found")

    return config

@router.patch(
    '/podcasts/{podcast_id}/rss-config',
    response_model=RSSConfigResponse,
    summary='Update RSS configuration',
    description='Update RSS metadata for podcast (authenticated)'
)
async def update_rss_config(
    podcast_id: int,
    data: RSSConfigUpdate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update RSS configuration for podcast"""
    if not await verify_podcast_ownership(podcast_id, current_user, db):
        raise HTTPException(status_code=403, detail="Not authorized")

    service = RSSMetadataService(db)

    try:
        config = await service.update_rss_config(podcast_id, data)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    return config

@router.post(
    '/podcasts/{podcast_id}/rss-config/validate',
    response_model=FeedValidationResponse,
    summary='Validate RSS feed',
    description='Validate feed against RSS 2.0 and Apple Podcasts requirements'
)
async def validate_feed(
    podcast_id: int,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Validate RSS feed for podcast"""
    if not await verify_podcast_ownership(podcast_id, current_user, db):
        raise HTTPException(status_code=403, detail="Not authorized")

    service = RSSFeedGenerationService(db)
    result = await service.validate_feed(podcast_id)

    return result
```

---

#### Schemas

**File**: `backend/app/schemas/rss_feed.py`

```python
from typing import List, Optional
from pydantic import BaseModel, Field

class FeedValidationResponse(BaseModel):
    """Response schema for feed validation"""
    valid: bool = Field(..., description="Whether feed is valid")
    errors: List[str] = Field(default_factory=list, description="Validation errors")
    warnings: List[str] = Field(default_factory=list, description="Validation warnings")
    feed_url: Optional[str] = Field(None, alias='feedUrl', description="Public feed URL")

    class Config:
        populate_by_name = True
```

---

### 8.2 TDD Implementation Workflow

Follow strict **RED-GREEN-REFACTOR** cycle (see Part 1 implementation prompt for details).

---

## 9. Rollback Plan

### 9.1 Rollback Steps

**Step 1: Revert Code**
```bash
git revert <commit-sha>
git push origin main
```

**Step 2: Verify Application**
```bash
# Check application health
curl http://localhost:8000/health

# Run smoke tests
pytest tests/smoke/
```

**Note**: No database migration to rollback (Part 2 uses Part 1 schema).

---

### 9.2 Rollback Testing

- [ ] Rollback procedure documented above
- [ ] Rollback tested in staging environment
- [ ] No database changes to revert
- [ ] API endpoints removed cleanly

---

## 10. Acceptance Criteria

All criteria must be met for Part 2 to be considered complete:

### Functional Criteria
- [ ] Public RSS feed endpoint serves valid RSS 2.0 XML
- [ ] RSS XML includes all iTunes namespace fields
- [ ] Episodes sorted by publication date (newest first)
- [ ] RSS config CRUD endpoints work with authentication
- [ ] Feed validation detects missing required fields
- [ ] ETag headers enable conditional GET (304 responses)

### Technical Criteria
- [ ] XML special characters properly escaped
- [ ] Authorization checks enforce podcast ownership
- [ ] Feed generation < 500ms
- [ ] Concurrent requests handled correctly

### Testing Criteria
- [ ] All unit tests pass (service + API)
- [ ] All integration tests pass
- [ ] Test coverage ≥ 85%
- [ ] Manual testing completed

---

## 11. Definition of Done

All items must be checked before Part 2 is considered DONE:

### Code Quality ✅
- [ ] TDD followed (tests written before implementation)
- [ ] All tests pass (100% pass rate)
- [ ] Test coverage ≥ 85% (verified with coverage report)
- [ ] No linting errors (`ruff check` passes)
- [ ] No type errors (`mypy` passes)
- [ ] No security vulnerabilities (`bandit` scan clean)

### Documentation ✅
- [ ] This design document complete
- [ ] API changes documented in `docs/api-design.md`
- [ ] All 4 endpoints documented with examples
- [ ] Code comments added for complex logic
- [ ] Docstrings added for all public functions

### API ✅
- [ ] 4 API endpoints implemented and tested
- [ ] Authentication/authorization working correctly
- [ ] docs/api-design.md updated with new endpoints
- [ ] Request/response schemas match documentation

### Code Review ✅
- [ ] Implementation report generated
- [ ] Code review report generated
- [ ] Code review PASSED (zero CRITICAL, zero HIGH issues)
- [ ] All review issues resolved

### Deployment Ready ✅
- [ ] Feature works locally
- [ ] Feature works in test environment
- [ ] Rollback procedure documented and tested
- [ ] Performance requirements met
- [ ] Security requirements met

---

## Cross-References

### Related Documents
- **Implementation Prompt**: `docs/prompts/F036-Part2-implementation-prompt.md`
- **Review Prompt**: `docs/prompts/F036-Part2-review-prompt.md`
- **Agent Launch**: `docs/prompts/F036-Part2-agent-launch.md`
- **Implementation Report**: `docs/reports/F036-Part2-implementation-report.md` (created after implementation)
- **Code Review Report**: `docs/reports/F036-Part2-code-review-report.md` (created after review)

### Related Features
- **Depends On**: F036-Part1 (Database Schema & Metadata Service)
- **Blocks**: F036-Part3 (Frontend RSS UI)
- **Related**: F004 (Podcast Creation Wizard)

### Pull Request
- **PR Number**: TBD
- **Git Branch**: `feature/F036-part2-rss-generation-api`
- **Git Commits**: TBD

---

**Document End**
