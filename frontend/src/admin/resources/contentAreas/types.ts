/**
 * Content Areas API Types
 *
 * Matches backend ContentAreaResponse schema from backend/app/schemas/content_area.py
 * All fields use snake_case until backend Pydantic models are updated to camelCase aliases
 */

export interface ContentArea {
  id: number;                    // Maps to content_area_id from backend
  name: string;
  slug: string;
  description: string | null;
  iconName: string | null;       // Will be icon_name until backend camelCase update
  displayOrder: number;          // Will be display_order until backend camelCase update
  isActive: boolean;             // Will be is_active until backend camelCase update
  createdAt: string;             // ISO 8601 datetime (will be created_at until backend update)
  updatedAt: string;             // ISO 8601 datetime (will be updated_at until backend update)
}

/**
 * Form data types for Create/Edit operations (for future use)
 */
export interface ContentAreaFormData {
  name: string;
  slug: string;
  description?: string;
  iconName?: string;
  displayOrder: number;
  isActive: boolean;
}
