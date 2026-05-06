#!/usr/bin/env python3
"""
Standalone TTS Service Testing Script

This script tests the TTS service independently without requiring a full
episode generation workflow. It directly interacts with the TTS API to:

1. Submit test TTS jobs
2. Poll for job completion
3. Verify audio file generation
4. Test retry functionality
5. List and filter jobs

Usage:
    python scripts/test_tts_service.py --test submit
    python scripts/test_tts_service.py --test poll --job-id 123
    python scripts/test_tts_service.py --test list --status pending
    python scripts/test_tts_service.py --test retry --job-id 456
    python scripts/test_tts_service.py --test end-to-end

Requirements:
    - TTS API service running on http://localhost:5000
    - TTS worker service running
    - Database accessible
    - Voice sample files in /voices directory
"""

import argparse
import asyncio
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

import httpx


# ============================================================================
# Configuration
# ============================================================================

TTS_API_BASE_URL = "http://localhost:5000/api/v1/tts"
DEFAULT_TIMEOUT = 60.0
POLL_INTERVAL = 5.0  # seconds


# ============================================================================
# Test Data
# ============================================================================

TEST_SCRIPTS = {
    "short": "Hello, this is a short test of the text-to-speech system.",
    "medium": """
        Welcome to this test podcast episode. Today we're testing the
        asynchronous TTS job architecture. This system allows for non-blocking
        audio generation with robust error handling and retry capabilities.
    """,
    "long": """
        Good morning listeners! Today we're diving deep into the world of
        asynchronous task processing. In modern distributed systems, it's
        crucial to design for failure and ensure that long-running operations
        don't block critical resources. Our TTS service implements a
        database-backed job queue with row-level locking to prevent race
        conditions. Each job can be retried up to three times if it fails,
        and all metrics are tracked for observability. Let's explore how
        this architecture enables scalable podcast generation!
    """,
}

TEST_VOICES = [
    "voice_alex.wav",
    "voice_sam.wav",
]


# ============================================================================
# TTS API Client Functions
# ============================================================================


async def submit_tts_job(
    script_text: str,
    voice_files: list[str],
    num_speakers: int = 2,
    language_code: str = "en",
    segment_id: Optional[int] = None,
) -> dict:
    """
    Submit a TTS job to the API.

    Args:
        script_text: Text to synthesize
        voice_files: List of voice file names
        num_speakers: Number of speakers (1-4)
        language_code: Language code (ISO 639-1)
        segment_id: Optional segment ID (defaults to timestamp)

    Returns:
        dict: Response with job_id, status, message
    """
    if segment_id is None:
        segment_id = int(datetime.now().timestamp())

    payload = {
        "segment_id": segment_id,
        "script_text": script_text,
        "voice_files": voice_files,
        "num_speakers": num_speakers,
        "language_code": language_code,
    }

    async with httpx.AsyncClient(timeout=DEFAULT_TIMEOUT) as client:
        response = await client.post(f"{TTS_API_BASE_URL}/jobs", json=payload)
        response.raise_for_status()
        return response.json()


async def get_job_status(job_id: int) -> dict:
    """
    Get TTS job status.

    Args:
        job_id: Job ID to query

    Returns:
        dict: Job status details
    """
    async with httpx.AsyncClient(timeout=DEFAULT_TIMEOUT) as client:
        response = await client.get(f"{TTS_API_BASE_URL}/jobs/{job_id}")
        response.raise_for_status()
        return response.json()


async def list_jobs(
    status: Optional[str] = None,
    segment_id: Optional[int] = None,
    page: int = 1,
    page_size: int = 20,
) -> dict:
    """
    List TTS jobs with optional filtering.

    Args:
        status: Filter by status (pending, processing, completed, failed)
        segment_id: Filter by segment ID
        page: Page number (1-indexed)
        page_size: Jobs per page (1-100)

    Returns:
        dict: Jobs list with pagination metadata
    """
    params = {"page": page, "page_size": page_size}
    if status:
        params["status_filter"] = status
    if segment_id:
        params["segment_id"] = segment_id

    async with httpx.AsyncClient(timeout=DEFAULT_TIMEOUT) as client:
        response = await client.get(f"{TTS_API_BASE_URL}/jobs", params=params)
        response.raise_for_status()
        return response.json()


async def retry_job(job_id: int) -> dict:
    """
    Retry a failed TTS job.

    Args:
        job_id: Job ID to retry

    Returns:
        dict: Retry response
    """
    async with httpx.AsyncClient(timeout=DEFAULT_TIMEOUT) as client:
        response = await client.post(f"{TTS_API_BASE_URL}/jobs/{job_id}/retry")
        response.raise_for_status()
        return response.json()


async def wait_for_completion(
    job_id: int,
    timeout: float = 300.0,
    poll_interval: float = POLL_INTERVAL,
) -> dict:
    """
    Wait for job to complete by polling.

    Args:
        job_id: Job ID to wait for
        timeout: Maximum wait time in seconds
        poll_interval: Polling interval in seconds

    Returns:
        dict: Final job status

    Raises:
        TimeoutError: If job doesn't complete within timeout
        Exception: If job fails
    """
    start_time = asyncio.get_event_loop().time()

    while True:
        elapsed = asyncio.get_event_loop().time() - start_time
        if elapsed > timeout:
            raise TimeoutError(f"Job {job_id} did not complete within {timeout}s")

        job_status = await get_job_status(job_id)
        status = job_status["status"]

        print(f"  Status: {status} (elapsed: {elapsed:.1f}s)")

        if status == "completed":
            return job_status
        elif status == "failed":
            error_msg = job_status.get("error_message", "Unknown error")
            raise Exception(f"Job {job_id} failed: {error_msg}")

        await asyncio.sleep(poll_interval)


# ============================================================================
# Test Functions
# ============================================================================


async def test_submit():
    """Test submitting a TTS job"""
    print("\n=== Test: Submit TTS Job ===")

    print("Submitting job with medium-length script...")
    response = await submit_tts_job(
        script_text=TEST_SCRIPTS["medium"],
        voice_files=TEST_VOICES,
        num_speakers=len(TEST_VOICES),
    )

    print(f"✓ Job submitted successfully!")
    print(f"  Job ID: {response['job_id']}")
    print(f"  Status: {response['status']}")
    print(f"  Message: {response['message']}")

    return response["job_id"]


async def test_poll(job_id: int):
    """Test polling job status"""
    print(f"\n=== Test: Poll Job Status (Job ID: {job_id}) ===")

    status = await get_job_status(job_id)

    print(f"✓ Job status retrieved successfully!")
    print(f"  Job ID: {status['job_id']}")
    print(f"  Segment ID: {status['segment_id']}")
    print(f"  Status: {status['status']}")
    print(f"  Retry Count: {status['retry_count']}/{status['max_retries']}")

    if status["status"] == "completed":
        print(f"  Audio Path: {status['audio_file_path']}")
        print(f"  Duration: {status['audio_duration_seconds']}s")
        print(f"  File Size: {status['audio_file_size_bytes']} bytes")
        print(f"  Processing Time: {status['processing_time_seconds']}s")
    elif status["status"] == "failed":
        print(f"  Error: {status['error_message']}")

    return status


async def test_list(status: Optional[str] = None):
    """Test listing jobs"""
    print(f"\n=== Test: List Jobs (Status Filter: {status or 'All'}) ===")

    response = await list_jobs(status=status, page_size=10)

    print(f"✓ Jobs retrieved successfully!")
    print(f"  Total: {response['total']}")
    print(f"  Page: {response['page']}/{response['total_pages']}")
    print(f"  Showing: {len(response['jobs'])} jobs")

    if response['jobs']:
        print("\n  Recent Jobs:")
        for job in response['jobs'][:5]:  # Show first 5
            print(f"    - Job {job['job_id']}: {job['status']} (Segment {job['segment_id']})")

    return response


async def test_retry(job_id: int):
    """Test retrying a failed job"""
    print(f"\n=== Test: Retry Failed Job (Job ID: {job_id}) ===")

    # First check if job is in failed state
    status = await get_job_status(job_id)
    print(f"Current status: {status['status']}")

    if status['status'] != 'failed':
        print(f"⚠ Job is not in failed state (status: {status['status']})")
        print("Cannot retry job that isn't failed")
        return None

    print("Retrying job...")
    response = await retry_job(job_id)

    print(f"✓ Job retry initiated!")
    print(f"  Job ID: {response['job_id']}")
    print(f"  New Status: {response['status']}")
    print(f"  Message: {response['message']}")

    return response


async def test_end_to_end():
    """Test complete end-to-end workflow"""
    print("\n=== Test: End-to-End Workflow ===")

    # Step 1: Submit job
    print("\nStep 1: Submitting job...")
    submit_response = await submit_tts_job(
        script_text=TEST_SCRIPTS["short"],
        voice_files=[TEST_VOICES[0]],  # Single speaker
        num_speakers=1,
    )
    job_id = submit_response["job_id"]
    print(f"✓ Job submitted: {job_id}")

    # Step 2: Wait for completion
    print("\nStep 2: Waiting for completion...")
    try:
        final_status = await wait_for_completion(job_id, timeout=180.0)
        print(f"✓ Job completed!")
        print(f"  Audio Path: {final_status['audio_file_path']}")
        print(f"  Duration: {final_status['audio_duration_seconds']}s")
        print(f"  Processing Time: {final_status['processing_time_seconds']}s")

        # Step 3: Verify audio file exists (if accessible)
        audio_path = Path(final_status['audio_file_path'])
        if audio_path.exists():
            print(f"✓ Audio file exists: {audio_path}")
            print(f"  File size: {audio_path.stat().st_size} bytes")
        else:
            print(f"⚠ Audio file not accessible at: {audio_path}")

    except TimeoutError as e:
        print(f"✗ Test failed: {e}")
        return False
    except Exception as e:
        print(f"✗ Test failed: {e}")
        return False

    print("\n✓ End-to-end test completed successfully!")
    return True


# ============================================================================
# Main CLI
# ============================================================================


async def main():
    parser = argparse.ArgumentParser(
        description="Standalone TTS Service Testing Script",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    parser.add_argument(
        "--test",
        choices=["submit", "poll", "list", "retry", "end-to-end"],
        required=True,
        help="Test to run",
    )
    parser.add_argument("--job-id", type=int, help="Job ID (for poll/retry tests)")
    parser.add_argument(
        "--status",
        choices=["pending", "processing", "completed", "failed"],
        help="Status filter (for list test)",
    )
    parser.add_argument(
        "--api-url",
        default=TTS_API_BASE_URL,
        help=f"TTS API base URL (default: {TTS_API_BASE_URL})",
    )

    args = parser.parse_args()

    # Update global API URL if provided
    global TTS_API_BASE_URL
    if args.api_url:
        TTS_API_BASE_URL = args.api_url

    try:
        if args.test == "submit":
            job_id = await test_submit()
            print(f"\nTo poll this job: python scripts/test_tts_service.py --test poll --job-id {job_id}")

        elif args.test == "poll":
            if not args.job_id:
                print("Error: --job-id required for poll test")
                sys.exit(1)
            await test_poll(args.job_id)

        elif args.test == "list":
            await test_list(status=args.status)

        elif args.test == "retry":
            if not args.job_id:
                print("Error: --job-id required for retry test")
                sys.exit(1)
            await test_retry(args.job_id)

        elif args.test == "end-to-end":
            success = await test_end_to_end()
            sys.exit(0 if success else 1)

    except httpx.HTTPStatusError as e:
        print(f"\n✗ HTTP Error: {e.response.status_code}")
        print(f"  Response: {e.response.text}")
        sys.exit(1)
    except httpx.ConnectError as e:
        print(f"\n✗ Connection Error: Cannot connect to TTS API at {TTS_API_BASE_URL}")
        print("  Make sure TTS service is running (docker-compose up)")
        sys.exit(1)
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
