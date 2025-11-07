/**
 * TypeScript types for Audit & Security components
 */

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

// User info interface
export interface AuditLogUser {
  id: number;
  email: string;
  first_name: string | null;
  last_name: string | null;
}

// Audit Log interface
export interface AuditLog {
  id: number;
  user: AuditLogUser | null;
  action_type: ActionType;
  resource_type: ResourceType;
  resource_id: number | null;
  details: Record<string, any>;
  ip_address: string | null;
  user_agent: string | null;
  created_at: string;
}

// Audit Log list response
export interface AuditLogListResponse {
  data: AuditLog[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

// Security Event interface
export interface SecurityEvent {
  id: number;
  event_type: SecurityEventType;
  severity: SecuritySeverity;
  user: AuditLogUser | null;
  ip_address: string | null;
  user_agent: string | null;
  details: Record<string, any>;
  resolved: boolean;
  resolved_by: AuditLogUser | null;
  resolved_at: string | null;
  created_at: string;
}

// Security Event list response
export interface SecurityEventListResponse {
  data: SecurityEvent[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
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
