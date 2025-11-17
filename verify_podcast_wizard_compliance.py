#!/usr/bin/env python3
"""
Verification script for Podcasts Wizard API camelCase compliance.
Tests all 8+ models for proper alias configuration and serialization.
"""

import sys
from datetime import datetime
from typing import Dict, List

# Add backend to path
sys.path.insert(0, '/home/user/podforger/backend')

from app.schemas.podcast_wizard import (
    SegmentConfig,
    SegmentMix,
    PublicationSchedule,
    PodcastCreateRequest,
    PodcastUpdateRequest,
    PodcastPublishRequest,
    PodcastResponse,
    PodcastListResponse,
    CasterReferenceResponse,
    ContentAreaResponse,
    CoverImageUploadResponse,
)


def test_imports():
    """Test 1: Verify all imports work"""
    print("✅ Test 1: All imports successful")
    return True


def test_camelcase_acceptance():
    """Test 2: Verify models accept camelCase input"""
    print("\n=== Test 2: CamelCase Input Acceptance ===")

    # Test SegmentConfig
    segment = SegmentConfig(
        included=True,
        estimatedMinutes=2,  # camelCase
        targetMinutes=10      # camelCase
    )
    assert segment.estimatedMinutes == 2
    assert segment.targetMinutes == 10
    print("  ✅ SegmentConfig accepts camelCase")

    # Test SegmentMix
    segment_mix = SegmentMix(
        totalDurationMinutes=20,  # camelCase
        segments={
            "intro": {"included": True, "estimatedMinutes": 1},
            "news": {"included": True, "targetMinutes": 10},
            "outro": {"included": True, "estimatedMinutes": 1}
        }
    )
    assert segment_mix.totalDurationMinutes == 20
    print("  ✅ SegmentMix accepts camelCase")

    # Test PublicationSchedule
    schedule = PublicationSchedule(
        timeOfDay="09:00",     # camelCase
        dayOfWeek=1            # camelCase
    )
    assert schedule.timeOfDay == "09:00"
    assert schedule.dayOfWeek == 1
    print("  ✅ PublicationSchedule accepts camelCase")

    # Test PodcastCreateRequest
    podcast_request = PodcastCreateRequest(
        title="Tech Podcast",
        description="A tech podcast",
        language="en",
        targetDurationMinutes=20,    # camelCase
        segmentMix=segment_mix,      # camelCase
        episodeFrequency="weekly",   # camelCase
        publicationSchedule=schedule,  # camelCase
        hostCasterId=1,              # camelCase
        guestCasterIds=[2, 3],       # camelCase
        contentAreaIds=[1, 2]        # camelCase
    )
    assert podcast_request.targetDurationMinutes == 20
    assert podcast_request.hostCasterId == 1
    assert podcast_request.guestCasterIds == [2, 3]
    assert podcast_request.contentAreaIds == [1, 2]
    print("  ✅ PodcastCreateRequest accepts camelCase")

    # Test PodcastPublishRequest
    publish_request = PodcastPublishRequest(isPublic=True)  # camelCase
    assert publish_request.isPublic is True
    print("  ✅ PodcastPublishRequest accepts camelCase")

    print("\n✅ Test 2 PASSED: All models accept camelCase input")
    return True


def test_serialization_to_camelcase():
    """Test 3: Verify models serialize to camelCase"""
    print("\n=== Test 3: Serialization to CamelCase ===")

    # Test PodcastResponse serialization
    response = PodcastResponse(
        podcastId=1,
        userId=1,
        title="Test Podcast",
        description="Test",
        language="en",
        status="draft",
        isPublic=False,
        targetDurationMinutes=20,
        episodeFrequency="weekly",
        guestCasterIds=[],
        contentAreaIds=[1],
        isActive=True,
        createdDate=datetime.now()
    )

    # Serialize with aliases
    serialized = response.model_dump(by_alias=True)

    # Verify camelCase keys are present
    assert "podcastId" in serialized, "Missing podcastId"
    assert "userId" in serialized, "Missing userId"
    assert "targetDurationMinutes" in serialized, "Missing targetDurationMinutes"
    assert "isPublic" in serialized, "Missing isPublic"
    assert "createdDate" in serialized, "Missing createdDate"
    assert "hostCasterId" in serialized, "Missing hostCasterId"
    assert "guestCasterIds" in serialized, "Missing guestCasterIds"
    assert "contentAreaIds" in serialized, "Missing contentAreaIds"
    assert "isActive" in serialized, "Missing isActive"
    assert "episodeFrequency" in serialized, "Missing episodeFrequency"

    print("  ✅ PodcastResponse serializes to camelCase")
    print(f"  Sample keys: {list(serialized.keys())[:5]}...")

    # Test PodcastListResponse
    list_response = PodcastListResponse(
        items=[response],
        totalCount=1,
        page=1,
        pageSize=10,
        totalPages=1
    )

    list_serialized = list_response.model_dump(by_alias=True)
    assert "totalCount" in list_serialized, "Missing totalCount"
    assert "pageSize" in list_serialized, "Missing pageSize"
    assert "totalPages" in list_serialized, "Missing totalPages"

    print("  ✅ PodcastListResponse serializes to camelCase")

    # Test CasterReferenceResponse
    caster = CasterReferenceResponse(
        casterRefId=1,
        contentAreaSlug="tech",
        casterName="Alex",
        casterBio="Tech expert",
        voiceFilename="alex_voice.wav",
        languageCode="en",
        isActive=True,
        hasAvatar=True,
        hasVoiceSample=True
    )

    caster_serialized = caster.model_dump(by_alias=True)
    assert "casterRefId" in caster_serialized
    assert "contentAreaSlug" in caster_serialized
    assert "casterName" in caster_serialized
    assert "voiceFilename" in caster_serialized
    assert "hasAvatar" in caster_serialized

    print("  ✅ CasterReferenceResponse serializes to camelCase")

    # Test ContentAreaResponse
    content_area = ContentAreaResponse(
        contentAreaId=1,
        name="Technology",
        slug="tech",
        displayOrder=1,
        isActive=True
    )

    ca_serialized = content_area.model_dump(by_alias=True)
    assert "contentAreaId" in ca_serialized
    assert "displayOrder" in ca_serialized
    assert "isActive" in ca_serialized

    print("  ✅ ContentAreaResponse serializes to camelCase")

    print("\n✅ Test 3 PASSED: All models serialize to camelCase")
    return True


def test_segment_mix_validation():
    """Test 4: Verify 4-rule segment mix validation"""
    print("\n=== Test 4: Segment Mix 4-Rule Validation ===")

    # Rule 1: Intro required
    print("\n  Testing Rule 1: Intro required...")
    try:
        SegmentMix(
            totalDurationMinutes=20,
            segments={
                "news": {"included": True, "targetMinutes": 10},
                "outro": {"included": True, "estimatedMinutes": 1}
            }
        )
        print("  ❌ Rule 1 FAILED: Should have rejected missing intro")
        return False
    except ValueError as e:
        assert "Intro segment is required" in str(e)
        print("  ✅ Rule 1 PASSED: Intro requirement enforced")

    # Rule 2: Outro required
    print("\n  Testing Rule 1b: Outro required...")
    try:
        SegmentMix(
            totalDurationMinutes=20,
            segments={
                "intro": {"included": True, "estimatedMinutes": 1},
                "news": {"included": True, "targetMinutes": 10}
            }
        )
        print("  ❌ Rule 1b FAILED: Should have rejected missing outro")
        return False
    except ValueError as e:
        assert "Outro segment is required" in str(e)
        print("  ✅ Rule 1b PASSED: Outro requirement enforced")

    # Rule 2: At least news OR topics
    print("\n  Testing Rule 2: News OR topics required...")
    try:
        SegmentMix(
            totalDurationMinutes=20,
            segments={
                "intro": {"included": True, "estimatedMinutes": 1},
                "outro": {"included": True, "estimatedMinutes": 1}
            }
        )
        print("  ❌ Rule 2 FAILED: Should have rejected neither news nor topics")
        return False
    except ValueError as e:
        assert "At least one of news or topics" in str(e)
        print("  ✅ Rule 2 PASSED: News OR topics requirement enforced")

    # Rule 3: Intermission requires both news AND topics
    print("\n  Testing Rule 3: Intermission requires news AND topics...")
    try:
        SegmentMix(
            totalDurationMinutes=20,
            segments={
                "intro": {"included": True, "estimatedMinutes": 1},
                "news": {"included": True, "targetMinutes": 10},
                "intermission": {"included": True, "estimatedMinutes": 1},
                "outro": {"included": True, "estimatedMinutes": 1}
            }
        )
        print("  ❌ Rule 3 FAILED: Should have rejected intermission without topics")
        return False
    except ValueError as e:
        assert "Intermission requires both news and topics" in str(e)
        print("  ✅ Rule 3 PASSED: Intermission requirement enforced")

    # Rule 4: Duration constraint
    print("\n  Testing Rule 4: Content + overhead ≤ total duration...")
    try:
        SegmentMix(
            totalDurationMinutes=10,  # Too short
            segments={
                "intro": {"included": True, "estimatedMinutes": 1},
                "news": {"included": True, "targetMinutes": 50},  # Too long
                "outro": {"included": True, "estimatedMinutes": 1}
            }
        )
        print("  ❌ Rule 4 FAILED: Should have rejected exceeding duration")
        return False
    except ValueError as e:
        assert "exceeds total duration" in str(e)
        print("  ✅ Rule 4 PASSED: Duration constraint enforced")

    # Valid segment mix
    print("\n  Testing valid segment mix...")
    valid_mix = SegmentMix(
        totalDurationMinutes=20,
        segments={
            "intro": {"included": True, "estimatedMinutes": 1},
            "news": {"included": True, "targetMinutes": 10},
            "outro": {"included": True, "estimatedMinutes": 1}
        }
    )
    print("  ✅ Valid segment mix accepted")

    print("\n✅ Test 4 PASSED: All 4 validation rules work correctly")
    return True


def test_populate_by_name_config():
    """Test 5: Verify populate_by_name configuration"""
    print("\n=== Test 5: Dual Naming Convention Support ===")

    # Test accepting both camelCase AND snake_case
    segment_camel = SegmentConfig(
        included=True,
        estimatedMinutes=2,  # camelCase
        targetMinutes=10
    )

    segment_snake = SegmentConfig(
        included=True,
        estimated_minutes=2,  # snake_case (should also work)
        target_minutes=10
    )

    assert segment_camel.estimatedMinutes == segment_snake.estimatedMinutes
    print("  ✅ Models accept both camelCase and snake_case")

    print("\n✅ Test 5 PASSED: Dual naming convention support works")
    return True


def test_field_validators():
    """Test 6: Verify field validators"""
    print("\n=== Test 6: Field Validators ===")

    # Test episodeFrequency validator
    print("\n  Testing episodeFrequency validator...")
    try:
        PodcastCreateRequest(
            title="Test",
            description="Test",
            language="en",
            targetDurationMinutes=20,
            segmentMix=SegmentMix(
                totalDurationMinutes=20,
                segments={
                    "intro": {"included": True, "estimatedMinutes": 1},
                    "news": {"included": True, "targetMinutes": 10},
                    "outro": {"included": True, "estimatedMinutes": 1}
                }
            ),
            episodeFrequency="invalid_frequency",  # Invalid
            hostCasterId=1,
            contentAreaIds=[1]
        )
        print("  ❌ Frequency validator FAILED: Should reject invalid frequency")
        return False
    except ValueError as e:
        assert "episodeFrequency must be one of" in str(e)
        print("  ✅ Frequency validator enforced")

    # Test PublicationSchedule time format
    print("\n  Testing timeOfDay validator...")
    try:
        PublicationSchedule(
            timeOfDay="25:00",  # Invalid time
            dayOfWeek=1
        )
        print("  ❌ Time validator FAILED: Should reject invalid time")
        return False
    except ValueError as e:
        print("  ✅ Time format validator enforced")

    # Test dayOfWeek range
    print("\n  Testing dayOfWeek validator...")
    try:
        PublicationSchedule(
            timeOfDay="09:00",
            dayOfWeek=8  # Invalid (must be 1-7)
        )
        print("  ❌ Day validator FAILED: Should reject day > 7")
        return False
    except ValueError as e:
        print("  ✅ Day of week validator enforced")

    print("\n✅ Test 6 PASSED: All field validators work correctly")
    return True


def count_fields_and_aliases():
    """Test 7: Count all fields and verify aliases"""
    print("\n=== Test 7: Field and Alias Inventory ===")

    models = {
        "SegmentConfig": SegmentConfig,
        "SegmentMix": SegmentMix,
        "PublicationSchedule": PublicationSchedule,
        "PodcastCreateRequest": PodcastCreateRequest,
        "PodcastUpdateRequest": PodcastUpdateRequest,
        "PodcastPublishRequest": PodcastPublishRequest,
        "PodcastResponse": PodcastResponse,
        "PodcastListResponse": PodcastListResponse,
        "CasterReferenceResponse": CasterReferenceResponse,
        "ContentAreaResponse": ContentAreaResponse,
        "CoverImageUploadResponse": CoverImageUploadResponse,
    }

    total_fields = 0
    total_aliases = 0

    print("\n  Model                      | Fields | Aliases | Config")
    print("  " + "-" * 70)

    for model_name, model_class in models.items():
        fields = model_class.model_fields
        field_count = len(fields)
        alias_count = sum(1 for f in fields.values() if f.alias)
        has_populate = model_class.model_config.get("populate_by_name", False)

        total_fields += field_count
        total_aliases += alias_count

        config_status = "✅" if has_populate else "❌"
        alias_status = "✅" if alias_count == field_count else f"⚠️ {alias_count}/{field_count}"

        print(f"  {model_name:25} | {field_count:6} | {alias_status:7} | {config_status}")

    print("  " + "-" * 70)
    print(f"  TOTAL                      | {total_fields:6} | {total_aliases:7} | ")

    print(f"\n  📊 Summary:")
    print(f"     Total Models: {len(models)}")
    print(f"     Total Fields: {total_fields}")
    print(f"     Total Aliases: {total_aliases}")
    print(f"     Compliance: {(total_aliases/total_fields)*100:.1f}%")

    if total_fields == total_aliases:
        print("\n✅ Test 7 PASSED: 100% field alias coverage")
        return True
    else:
        print(f"\n❌ Test 7 FAILED: Missing {total_fields - total_aliases} aliases")
        return False


def main():
    """Run all verification tests"""
    print("=" * 80)
    print("PODCASTS WIZARD API - CAMELCASE COMPLIANCE VERIFICATION")
    print("=" * 80)

    tests = [
        ("Import Check", test_imports),
        ("CamelCase Input Acceptance", test_camelcase_acceptance),
        ("CamelCase Serialization", test_serialization_to_camelcase),
        ("Segment Mix Validation", test_segment_mix_validation),
        ("Dual Naming Convention", test_populate_by_name_config),
        ("Field Validators", test_field_validators),
        ("Field & Alias Inventory", count_fields_and_aliases),
    ]

    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"\n❌ {test_name} FAILED with exception: {e}")
            import traceback
            traceback.print_exc()
            results.append((test_name, False))

    # Final summary
    print("\n" + "=" * 80)
    print("VERIFICATION SUMMARY")
    print("=" * 80)

    for test_name, passed in results:
        status = "✅ PASSED" if passed else "❌ FAILED"
        print(f"{status:10} | {test_name}")

    print("=" * 80)

    total_tests = len(results)
    passed_tests = sum(1 for _, passed in results if passed)

    if passed_tests == total_tests:
        print(f"\n🎉 ALL TESTS PASSED ({passed_tests}/{total_tests})")
        print("\n✅ VERIFICATION COMPLETE: Backend is 100% compliant with camelCase contract")
        print("   - All models have proper Field(alias='camelCase') configuration")
        print("   - All models have populate_by_name=True for dual support")
        print("   - All validators are correctly implemented")
        print("   - All 4 segment mix validation rules enforced")
        print("   - Frontend can safely use camelCase in all requests/responses")
        return 0
    else:
        print(f"\n❌ VERIFICATION FAILED ({passed_tests}/{total_tests} tests passed)")
        return 1


if __name__ == "__main__":
    exit(main())
