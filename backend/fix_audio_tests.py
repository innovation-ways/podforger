#!/usr/bin/env python3
"""
Script to fix all broken tests in test_audio_api.py by adding client fixture parameter
and removing manual AsyncClient creation.
"""

import re

def fix_test_file():
    file_path = 'tests/integration/api/test_audio_api.py'

    with open(file_path, 'r') as f:
        content = f.read()

    # Fix test_concatenate_episode_invalid_crossfade
    content = re.sub(
        r'(async def test_concatenate_episode_invalid_crossfade\(\s*self, session,)',
        r'\1 client: AsyncClient,',
        content
    )
    content = re.sub(
        r'async with AsyncClient\(\s*transport=ASGITransport\(app=app\),\s*base_url="http://test"\s*\) as client:\s*# Crossfade',
        r'# Crossfade',
        content
    )

    # Fix test_get_episode_audio_status_not_found
    content = re.sub(
        r'(async def test_get_episode_audio_status_not_found\(self), session\)',
        r'\1, client: AsyncClient, session)',
        content
    )
    content = re.sub(
        r'"""Test status for non-existent episode\."""\s*async with AsyncClient\(\s*transport=ASGITransport\(app=app\),\s*base_url="http://test"\s*\) as client:\s*response = await client\.get',
        r'"""Test status for non-existent episode."""\n        response = await client.get',
        content
    )

    # Fix test_stream_audio_file_success
    content = re.sub(
        r'(async def test_stream_audio_file_success\(self), session,',
        r'\1, client: AsyncClient, session,',
        content
    )
    content = re.sub(
        r'mock_service_class\.return_value = mock_service\s*async with AsyncClient\(\s*transport=ASGITransport\(app=app\),\s*base_url="http://test"\s*\) as client:\s*response = await client\.get',
        r'mock_service_class.return_value = mock_service\n\n                response = await client.get',
        content
    )

    # Fix test_stream_audio_file_with_range_header
    content = re.sub(
        r'(async def test_stream_audio_file_with_range_header\(self), session,',
        r'\1, client: AsyncClient, session,',
        content
    )
    content = re.sub(
        r'mock_service_class\.return_value = mock_service\s*async with AsyncClient\(\s*transport=ASGITransport\(app=app\),\s*base_url="http://test"\s*\) as client:\s*response = await client\.get\(\s*"/api/v1/audio/stream/podcast_1/episode_1\.mp3",\s*headers=\{"Range": "bytes=0-1000"\}\s*\)',
        r'mock_service_class.return_value = mock_service\n\n                response = await client.get(\n                        "/api/v1/audio/stream/podcast_1/episode_1.mp3",\n                        headers={"Range": "bytes=0-1000"}\n                    )',
        content
    )

    # Fix test_stream_audio_file_nested_path
    content = re.sub(
        r'(async def test_stream_audio_file_nested_path\(self), session,',
        r'\1, client: AsyncClient, session,',
        content
    )
    content = re.sub(
        r'mock_service_class\.return_value = mock_service\s*async with AsyncClient\(\s*transport=ASGITransport\(app=app\),\s*base_url="http://test"\s*\) as client:\s*response = await client\.get\(\s*"/api/v1/audio/stream/podcast_5/episode_9/Episode_9\.mp3"\s*\)',
        r'mock_service_class.return_value = mock_service\n\n                response = await client.get(\n                        "/api/v1/audio/stream/podcast_5/episode_9/Episode_9.mp3"\n                    )',
        content
    )

    # Fix test_segment_generation_job_id_unique
    content = re.sub(
        r'(async def test_segment_generation_job_id_unique\(\s*self), session,',
        r'\1, client: AsyncClient, session,',
        content
    )
    content = re.sub(
        r'job_ids = set\(\)\s*async with AsyncClient\(\s*transport=ASGITransport\(app=app\),\s*base_url="http://test"\s*\) as client:\s*with patch',
        r'job_ids = set()\n\n        with patch',
        content
    )

    # Fix test_episode_with_error_segment
    content = re.sub(
        r'(async def test_episode_with_error_segment\(\s*self), session,',
        r'\1, client: AsyncClient, session,',
        content
    )

    with open(file_path, 'w') as f:
        f.write(content)

    print("✅ Fixed all broken tests in test_audio_api.py")

if __name__ == '__main__':
    fix_test_file()
