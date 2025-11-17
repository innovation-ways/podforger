#!/usr/bin/env python3
"""
Validation test for Content Areas API camelCase aliases.
Run this script to verify that the Pydantic models correctly support camelCase.
"""

import sys
sys.path.insert(0, '/home/user/podforger/backend')

from app.schemas.content_area import ContentAreaBase, ContentAreaResponse
from datetime import datetime


def test_content_area_base_camelcase():
    """Test ContentAreaBase accepts camelCase input."""
    print("Testing ContentAreaBase camelCase acceptance...")

    # Test with camelCase input
    base_data = {
        "name": "Technology",
        "slug": "technology",
        "description": "Tech news and innovation",
        "iconName": "computer",    # ✅ camelCase
        "displayOrder": 1,         # ✅ camelCase
        "isActive": True           # ✅ camelCase
    }

    content_area_base = ContentAreaBase(**base_data)

    # Verify internal snake_case fields are populated
    assert content_area_base.icon_name == "computer", f"Expected icon_name='computer', got '{content_area_base.icon_name}'"
    assert content_area_base.display_order == 1, f"Expected display_order=1, got {content_area_base.display_order}"
    assert content_area_base.is_active is True, f"Expected is_active=True, got {content_area_base.is_active}"

    print("✅ ContentAreaBase camelCase acceptance works")


def test_content_area_base_snake_case():
    """Test ContentAreaBase still accepts snake_case (backward compatibility)."""
    print("Testing ContentAreaBase snake_case backward compatibility...")

    # Test with snake_case input (backward compatibility)
    base_data = {
        "name": "Science",
        "slug": "science",
        "description": "Science news",
        "icon_name": "flask",      # ✅ snake_case
        "display_order": 2,        # ✅ snake_case
        "is_active": False         # ✅ snake_case
    }

    content_area_base = ContentAreaBase(**base_data)

    assert content_area_base.icon_name == "flask"
    assert content_area_base.display_order == 2
    assert content_area_base.is_active is False

    print("✅ ContentAreaBase snake_case backward compatibility works")


def test_content_area_response_camelcase():
    """Test ContentAreaResponse accepts camelCase input."""
    print("Testing ContentAreaResponse camelCase acceptance...")

    response_data = {
        "contentAreaId": 1,              # ✅ camelCase
        "name": "Technology",
        "slug": "technology",
        "description": "Tech news",
        "iconName": "computer",          # ✅ camelCase
        "displayOrder": 1,               # ✅ camelCase
        "isActive": True,                # ✅ camelCase
        "createdAt": "2025-01-15T10:30:00",    # ✅ camelCase
        "updatedAt": "2025-01-15T10:30:00"     # ✅ camelCase
    }

    response = ContentAreaResponse(**response_data)

    # Verify internal snake_case fields are populated
    assert response.content_area_id == 1, f"Expected content_area_id=1, got {response.content_area_id}"
    assert response.icon_name == "computer", f"Expected icon_name='computer', got '{response.icon_name}'"
    assert response.display_order == 1, f"Expected display_order=1, got {response.display_order}"
    assert response.is_active is True, f"Expected is_active=True, got {response.is_active}"
    assert response.created_at is not None
    assert response.updated_at is not None

    print("✅ ContentAreaResponse camelCase acceptance works")


def test_content_area_response_serialization():
    """Test ContentAreaResponse serializes to camelCase."""
    print("Testing ContentAreaResponse camelCase serialization...")

    response_data = {
        "content_area_id": 1,
        "name": "Technology",
        "slug": "technology",
        "description": "Tech news",
        "icon_name": "computer",
        "display_order": 1,
        "is_active": True,
        "created_at": datetime(2025, 1, 15, 10, 30, 0),
        "updated_at": datetime(2025, 1, 15, 10, 30, 0)
    }

    response = ContentAreaResponse(**response_data)

    # Serialize with aliases (camelCase)
    serialized = response.model_dump(by_alias=True)

    # Verify camelCase fields are present
    assert "contentAreaId" in serialized, "Missing 'contentAreaId' in serialization"
    assert "iconName" in serialized, "Missing 'iconName' in serialization"
    assert "displayOrder" in serialized, "Missing 'displayOrder' in serialization"
    assert "isActive" in serialized, "Missing 'isActive' in serialization"
    assert "createdAt" in serialized, "Missing 'createdAt' in serialization"
    assert "updatedAt" in serialized, "Missing 'updatedAt' in serialization"

    # Verify snake_case fields are NOT present when using aliases
    assert "content_area_id" not in serialized, "snake_case 'content_area_id' should not appear when using by_alias=True"
    assert "icon_name" not in serialized, "snake_case 'icon_name' should not appear when using by_alias=True"
    assert "display_order" not in serialized, "snake_case 'display_order' should not appear when using by_alias=True"
    assert "is_active" not in serialized, "snake_case 'is_active' should not appear when using by_alias=True"
    assert "created_at" not in serialized, "snake_case 'created_at' should not appear when using by_alias=True"
    assert "updated_at" not in serialized, "snake_case 'updated_at' should not appear when using by_alias=True"

    # Verify values are correct
    assert serialized["contentAreaId"] == 1
    assert serialized["iconName"] == "computer"
    assert serialized["displayOrder"] == 1
    assert serialized["isActive"] is True

    print("✅ ContentAreaResponse camelCase serialization works")
    print(f"   Sample serialized output: {serialized}")


def main():
    """Run all tests."""
    print("=" * 70)
    print("Content Areas API - camelCase Alias Validation Tests")
    print("=" * 70)
    print()

    try:
        test_content_area_base_camelcase()
        test_content_area_base_snake_case()
        test_content_area_response_camelcase()
        test_content_area_response_serialization()

        print()
        print("=" * 70)
        print("✅ ALL TESTS PASSED!")
        print("=" * 70)
        print()
        print("Summary:")
        print("✅ ContentAreaBase accepts camelCase input")
        print("✅ ContentAreaBase maintains snake_case backward compatibility")
        print("✅ ContentAreaResponse accepts camelCase input")
        print("✅ ContentAreaResponse serializes to camelCase")
        print("✅ Both models support dual naming (populate_by_name=True)")
        print()
        return 0

    except AssertionError as e:
        print()
        print("=" * 70)
        print(f"❌ TEST FAILED: {e}")
        print("=" * 70)
        return 1
    except Exception as e:
        print()
        print("=" * 70)
        print(f"❌ ERROR: {e}")
        print("=" * 70)
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
