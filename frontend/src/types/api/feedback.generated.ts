/**
 * F080: Feedback System Types
 * Generated from OpenAPI schema in DD-F080-Feedback-System.md
 */

export type FeedbackStatus = 'new' | 'in_review' | 'responded' | 'resolved' | 'archived' | 'spam';

export type FeedbackType = 'feedback' | 'newsletter' | 'waitlist' | 'contact' | 'issue';

export interface FeedbackCreate {
  feedbackType: string;
  email?: string;
  subject?: string;
  message: string;
  productInterest?: string;
  sourcePage?: string;
}

export interface FeedbackSubmitResponse {
  feedbackId: number;
  message: string;
}

export interface FeedbackRead {
  feedbackId: number;
  feedbackType: string;
  email: string;
  subject: string | null;
  message: string;
  productInterest: string | null;
  status: FeedbackStatus;
  createdDate: string;
}

export interface FeedbackDetailResponse extends FeedbackRead {
  adminNotes: string | null;
  userId: number | null;
  ipAddress: string;
  userAgent: string | null;
  sourcePage: string | null;
  updatedDate: string;
}

export interface FeedbackUpdate {
  status?: FeedbackStatus;
  adminNotes?: string;
}

export interface FeedbackListResponse {
  submissions: FeedbackRead[];
  total: number;
  offset: number;
  limit: number;
}

export interface AdminFeedbackListResponse {
  submissions: FeedbackDetailResponse[];
  total: number;
  offset: number;
  limit: number;
  stats: {
    byType: Record<string, number>;
    byStatus: Record<FeedbackStatus, number>;
  };
}

export interface FeedbackQueryParams {
  feedbackType?: string;
  status?: FeedbackStatus;
  email?: string;
  dateFrom?: string;
  dateTo?: string;
  limit?: number;
  offset?: number;
}
