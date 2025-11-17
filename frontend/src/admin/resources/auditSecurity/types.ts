/**
 * TypeScript types for Audit & Security components
 */

import type { components } from '@/src/types/api/auth.generated';

type UserResponse = components['schemas']['UserResponse'];

// Enums
export type ActionType =
  | 'create' | 'update' | 'delete' | 'view' | 'list'
  | 'login' | 'logout' | 'export' | 'import'
  | 'approve' | 'reject' | 'archive' | 'restore' | 'system';

export type ResourceType =
  | 'user' | 'podcast' | 'episode' | 'caster'
  | 'rss_source' | 'content_area'
  | 'task_queue' | 'scheduled_task'
  | 'system';

export type SecurityEventType =
  | 'failed_login'
  | 'unauthorized_access'
  | 'suspicious_activity'
  | 'account_lockout'
  | 'permission_escalation'
  | 'data_exfiltration';

export type SecuritySeverity = 'low' | 'medium' | 'high' | 'critical';

// User info type (from generated auth types)
export type AuditLogUser = Pick<UserResponse, 'id' | 'email' | 'firstName' | 'lastName'>;

// Audit Log interface
export interface AuditLog {
  id: number;
  user: AuditLogUser | null;
  actionType: ActionType;
  resourceType: ResourceType;
  resourceId: number | null;
  details: Record<string, any>;
  ipAddress: string | null;
  userAgent: string | null;
  createdAt: string;
}

// Audit Log list response
export interface AuditLogListResponse {
  data: AuditLog[];
  total: number;
  page: number;
  pageSize: number;
  totalPages: number;
}

// Security Event interface
export interface SecurityEvent {
  id: number;
  eventType: SecurityEventType;
  severity: SecuritySeverity;
  user: AuditLogUser | null;
  ipAddress: string | null;
  userAgent: string | null;
  details: Record<string, any>;
  resolved: boolean;
  resolvedBy: AuditLogUser | null;
  resolvedAt: string | null;
  createdAt: string;
}

// Security Event list response
export interface SecurityEventListResponse {
  data: SecurityEvent[];
  total: number;
  page: number;
  pageSize: number;
  totalPages: number;
}

// Component prop types
export interface SeverityBadgeProps {
  severity: SecuritySeverity;
  size?: 'small' | 'medium';
}

export interface ExportAuditLogsButtonProps {
  filters?: Record<string, any>;
}

export interface SecurityEventResolveButtonProps {
  record: SecurityEvent;
  onSuccess?: () => void;
}
