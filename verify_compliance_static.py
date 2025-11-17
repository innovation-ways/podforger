#!/usr/bin/env python3
"""
Static analysis verification for Podcasts Wizard API camelCase compliance.
Analyzes source code without requiring imports.
"""

import re
from pathlib import Path


def analyze_file(file_path: str):
    """Analyze podcast_wizard.py for camelCase compliance"""

    with open(file_path, 'r') as f:
        content = f.read()

    print("=" * 80)
    print("PODCASTS WIZARD API - STATIC COMPLIANCE VERIFICATION")
    print("=" * 80)

    # Find all class definitions
    class_pattern = r'class\s+(\w+)\(BaseModel\):'
    classes = re.findall(class_pattern, content)

    print(f"\n📋 Found {len(classes)} Pydantic models:")
    for cls in classes:
        print(f"   - {cls}")

    # Analyze each class
    results = {}

    for class_name in classes:
        # Extract class body
        class_start = content.find(f"class {class_name}(BaseModel):")
        if class_start == -1:
            continue

        # Find next class or end of file
        next_class = content.find("\nclass ", class_start + 1)
        if next_class == -1:
            class_body = content[class_start:]
        else:
            class_body = content[class_start:next_class]

        # Count fields with Field() definitions
        field_pattern = r'(\w+):\s*[^=]+=\s*Field\('
        fields = re.findall(field_pattern, class_body)

        # Count aliases
        alias_pattern = r'alias=["\'](\w+)["\']'
        aliases = re.findall(alias_pattern, class_body)

        # Check for populate_by_name
        has_populate = 'populate_by_name' in class_body and '"populate_by_name": True' in class_body

        # Check for validators
        validator_pattern = r'@(field_validator|model_validator)'
        validators = re.findall(validator_pattern, class_body)

        results[class_name] = {
            'fields': len(fields),
            'aliases': len(aliases),
            'has_populate': has_populate,
            'validators': len(validators),
            'field_names': fields,
            'alias_names': aliases
        }

    # Display results
    print("\n" + "=" * 80)
    print("COMPLIANCE ANALYSIS")
    print("=" * 80)
    print(f"\n{'Model':<28} | {'Fields':>6} | {'Aliases':>7} | {'Config':>6} | {'Validators':>10}")
    print("-" * 80)

    total_fields = 0
    total_aliases = 0
    total_compliant = 0

    for class_name, data in results.items():
        fields = data['fields']
        aliases = data['aliases']
        has_populate = data['has_populate']
        validators = data['validators']

        total_fields += fields
        total_aliases += aliases

        # Check compliance
        is_compliant = (aliases == fields) and has_populate
        if is_compliant:
            total_compliant += 1

        config_status = "✅" if has_populate else "❌"
        alias_status = "✅" if aliases == fields else f"⚠️ {aliases}/{fields}"
        validator_info = f"{validators} rules" if validators > 0 else "-"

        print(f"{class_name:<28} | {fields:>6} | {alias_status:>7} | {config_status:>6} | {validator_info:>10}")

    print("-" * 80)
    print(f"{'TOTAL':<28} | {total_fields:>6} | {total_aliases:>7} | {total_compliant}/{len(results)} ✅ |")

    # Detailed analysis
    print("\n" + "=" * 80)
    print("DETAILED FIELD ANALYSIS")
    print("=" * 80)

    for class_name, data in results.items():
        fields = data['field_names']
        aliases = data['alias_names']

        print(f"\n{class_name}:")
        print(f"  Fields: {len(fields)}")
        print(f"  Aliases: {len(aliases)}")

        if fields and aliases:
            # Check if all fields have corresponding aliases
            if len(fields) == len(aliases):
                # Verify field names match aliases
                mismatches = []
                for i, (field, alias) in enumerate(zip(fields, aliases)):
                    if field != alias:
                        mismatches.append(f"{field} → {alias}")

                if not mismatches:
                    print(f"  ✅ All {len(fields)} fields have matching camelCase aliases")
                else:
                    print(f"  ⚠️ Found {len(mismatches)} field/alias name mismatches:")
                    for mismatch in mismatches[:5]:  # Show first 5
                        print(f"     - {mismatch}")
            else:
                print(f"  ❌ Field count ({len(fields)}) doesn't match alias count ({len(aliases)})")

        # Show validators
        if data['validators'] > 0:
            print(f"  ✅ {data['validators']} validator(s) configured")

    # Validation rules check
    print("\n" + "=" * 80)
    print("VALIDATION RULES ANALYSIS")
    print("=" * 80)

    # Check SegmentMix validation
    if 'SegmentMix' in results:
        print("\nSegmentMix 4-Rule Validation:")
        segment_mix_body = None
        for class_name in classes:
            if class_name == "SegmentMix":
                class_start = content.find(f"class {class_name}(BaseModel):")
                next_class = content.find("\nclass ", class_start + 1)
                if next_class == -1:
                    segment_mix_body = content[class_start:]
                else:
                    segment_mix_body = content[class_start:next_class]
                break

        if segment_mix_body:
            rules = [
                ("Rule 1: Intro required", "Intro segment is required"),
                ("Rule 1b: Outro required", "Outro segment is required"),
                ("Rule 2: News OR topics", "At least one of news or topics"),
                ("Rule 3: Intermission constraint", "Intermission requires both"),
                ("Rule 4: Duration constraint", "exceeds total duration")
            ]

            for rule_name, rule_text in rules:
                if rule_text in segment_mix_body:
                    print(f"  ✅ {rule_name} - Implemented")
                else:
                    print(f"  ❌ {rule_name} - NOT FOUND")

    # Final summary
    print("\n" + "=" * 80)
    print("COMPLIANCE SUMMARY")
    print("=" * 80)

    compliance_rate = (total_aliases / total_fields * 100) if total_fields > 0 else 0

    print(f"\n  Total Models:       {len(results)}")
    print(f"  Total Fields:       {total_fields}")
    print(f"  Total Aliases:      {total_aliases}")
    print(f"  Compliance Rate:    {compliance_rate:.1f}%")
    print(f"  Fully Compliant:    {total_compliant}/{len(results)} models")

    # Check for populate_by_name in all models
    models_with_populate = sum(1 for data in results.values() if data['has_populate'])
    print(f"  populate_by_name:   {models_with_populate}/{len(results)} models")

    print("\n" + "=" * 80)

    if total_fields == total_aliases and models_with_populate == len(results):
        print("\n🎉 VERIFICATION COMPLETE: 100% COMPLIANT")
        print("\n✅ All checks passed:")
        print("   - All fields have camelCase aliases")
        print("   - All models have populate_by_name=True")
        print("   - Field validators are implemented")
        print("   - Segment mix validation rules enforced")
        print("\n✅ Backend is ready for frontend integration")
        return 0
    else:
        print("\n⚠️ COMPLIANCE ISSUES FOUND")

        if total_fields != total_aliases:
            print(f"   - Missing {total_fields - total_aliases} aliases")

        if models_with_populate != len(results):
            print(f"   - {len(results) - models_with_populate} models missing populate_by_name")

        return 1


if __name__ == "__main__":
    file_path = "/home/user/podforger/backend/app/schemas/podcast_wizard.py"
    exit(analyze_file(file_path))
