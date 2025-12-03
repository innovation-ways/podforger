/**
 * React-Admin Data Provider
 *
 * F070: NextAuth.js Migration
 * Uses NextAuth session with FastAPI access token for authentication.
 */

import { DataProvider, fetchUtils } from 'react-admin';
import queryString from 'query-string';

const apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

interface HttpClientOptions {
  headers?: Headers;
  method?: string;
  body?: string;
}

/**
 * Helper function to get NextAuth session via API endpoint
 * Note: We fetch directly from /api/auth/session instead of using getSession()
 * because the Admin app is not wrapped with SessionProvider
 */
async function getNextAuthSession(): Promise<{ accessToken?: string } | null> {
  try {
    const response = await fetch('/api/auth/session');
    if (response.ok) {
      const session = await response.json();
      // Check if session has user data (empty session returns {})
      if (session && session.user) {
        return session;
      }
    }
    return null;
  } catch {
    return null;
  }
}

/**
 * Custom httpClient that uses Bearer token from NextAuth session
 * Gets access token from session.accessToken (F070)
 */
const httpClient = async (url: string, options: HttpClientOptions = {}) => {
  if (!options.headers) {
    options.headers = new Headers({ Accept: 'application/json' });
  }

  // Get access token from NextAuth session via API endpoint
  const session = await getNextAuthSession();
  if (session?.accessToken) {
    options.headers.set('Authorization', `Bearer ${session.accessToken}`);
  }

  return fetchUtils.fetchJson(url, {
    ...options,
    credentials: 'include',
  });
};

// Wrapper for error handling
const httpClientWithErrorHandling = async (url: string, options: HttpClientOptions = {}) => {
  try {
    return await httpClient(url, options);
  } catch (error: unknown) {
    // Log error for debugging
    console.error('API Error:', error);

    // Throw user-friendly error
    const errorObj = error as { body?: { message?: string }; message?: string };
    throw new Error(errorObj.body?.message || errorObj.message || 'An error occurred');
  }
};

// Map resource-specific ID fields
// Note: Backend API now accepts camelCase thanks to Pydantic aliases with populate_by_name=True
const idFieldMap: Record<string, string> = {
  'rss-sources': 'rssId',
  'casters': 'casterId',
  'podcasts': 'podcastId',
  'episodes': 'episodeId',
  'users': 'userId',
  'llm-configs': 'llmConfigId',
  'task-queue': 'taskId',
  'scheduled-tasks': 'scheduleId',
  'content-areas': 'contentAreaId',
};

// Helper function to add 'id' field based on resource type
const addIdField = (resource: string, item: any) => {
  const idField = idFieldMap[resource];
  if (idField && item[idField] !== undefined) {
    return { ...item, id: item[idField] };
  }
  return item;
};

// Sort field mapping for resources that need camelCase to snake_case conversion
const sortFieldMap: Record<string, Record<string, string>> = {
  'audit-logs': {
    id: 'log_id',
    createdAt: 'created_date',
    actionType: 'action_type',
    resourceType: 'resource_type',
    resourceId: 'resource_id',
    // Nested fields fall back to created_date since backend doesn't support them
    'user.id': 'created_date',
    'user.email': 'created_date',
  },
  'security-incidents': {
    id: 'incident_id',
    eventType: 'incident_type',
    createdAt: 'detected_date',
    resolvedAt: 'resolved_date',
  },
};

// Helper function to convert React-Admin sort field to resource-specific field
const convertSortField = (resource: string, field: string) => {
  // Check resource-specific sort field mapping first
  const resourceMapping = sortFieldMap[resource];
  if (resourceMapping && resourceMapping[field]) {
    return resourceMapping[field];
  }

  // Fallback to ID field mapping
  if (field === 'id') {
    return idFieldMap[resource] || 'id';
  }

  // Convert camelCase to snake_case for consistency
  return toSnakeCase(field);
};

// Helper function to convert camelCase to snake_case
const toSnakeCase = (str: string): string => {
  return str.replace(/[A-Z]/g, letter => `_${letter.toLowerCase()}`);
};

// Helper function to convert object keys from camelCase to snake_case
const convertKeysToSnakeCase = (obj: Record<string, any>): Record<string, any> => {
  const result: Record<string, any> = {};
  for (const key in obj) {
    if (Object.prototype.hasOwnProperty.call(obj, key)) {
      const snakeKey = toSnakeCase(key);
      result[snakeKey] = obj[key];
    }
  }
  return result;
};

// Resources that need snake_case conversion for create/update
const snakeCaseResources = ['scheduled-tasks'];

// Resources that need filter keys converted to snake_case
const snakeCaseFilterResources = ['audit-logs', 'security-incidents'];

export const dataProvider: DataProvider = {
  // GET /api/v1/admin/rss-sources?page=1&page_size=20
  getList: (resource, params) => {
    const { page = 1, perPage = 10 } = params.pagination || {};
    const { field = 'id', order = 'ASC' } = params.sort || {};

    // Convert filters to snake_case for specific resources
    const filters = snakeCaseFilterResources.includes(resource)
      ? convertKeysToSnakeCase(params.filter || {})
      : params.filter;

    const query = {
      page: page,
      page_size: perPage,
      sort_by: convertSortField(resource, field),
      sort_order: order.toLowerCase(),
      ...filters,
    };
    const url = `${apiUrl}/admin/${resource}?${queryString.stringify(query)}`;

    return httpClientWithErrorHandling(url).then(({ json }) => ({
      data: (json.data || json.items || json.activities || json).map((item: any) => addIdField(resource, item)),
      total: json.total || json.length,
    }));
  },

  // GET /api/v1/admin/rss-sources/123
  getOne: (resource, params) =>
    httpClientWithErrorHandling(`${apiUrl}/admin/${resource}/${params.id}`).then(({ json }) => ({
      data: addIdField(resource, json),
    })),

  // GET /api/v1/admin/rss-sources?id=1&id=2&id=3
  getMany: (resource, params) => {
    const query = {
      ids: params.ids,
    };
    const url = `${apiUrl}/admin/${resource}?${queryString.stringify(query)}`;
    return httpClientWithErrorHandling(url).then(({ json }) => ({
      data: (Array.isArray(json) ? json : [json]).map((item: any) => addIdField(resource, item))
    }));
  },

  // GET /api/v1/admin/rss-sources?category=Technology
  getManyReference: (resource, params) => {
    const { page = 1, perPage = 10 } = params.pagination || {};
    const { field = 'id', order = 'ASC' } = params.sort || {};

    // Convert filters to snake_case for specific resources
    const filters = snakeCaseFilterResources.includes(resource)
      ? convertKeysToSnakeCase(params.filter || {})
      : params.filter;

    const query = {
      page: page,
      page_size: perPage,
      sort_by: convertSortField(resource, field),
      sort_order: order.toLowerCase(),
      [params.target]: params.id,
      ...filters,
    };
    const url = `${apiUrl}/admin/${resource}?${queryString.stringify(query)}`;

    return httpClientWithErrorHandling(url).then(({ json }) => ({
      data: (json.data || json.items || json.activities || json).map((item: any) => addIdField(resource, item)),
      total: json.total || json.length,
    }));
  },

  // POST /api/v1/admin/rss-sources
  create: (resource, params) => {
    // Convert to snake_case for specific resources
    const data = snakeCaseResources.includes(resource)
      ? convertKeysToSnakeCase(params.data)
      : params.data;

    return httpClientWithErrorHandling(`${apiUrl}/admin/${resource}`, {
      method: 'POST',
      body: JSON.stringify(data),
    }).then(({ json }) => ({
      data: addIdField(resource, json),
    }));
  },

  // PUT /api/v1/admin/rss-sources/123
  update: (resource, params) => {
    // Convert to snake_case for specific resources
    const data = snakeCaseResources.includes(resource)
      ? convertKeysToSnakeCase(params.data)
      : params.data;

    return httpClientWithErrorHandling(`${apiUrl}/admin/${resource}/${params.id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }).then(({ json }) => ({ data: addIdField(resource, json) }));
  },

  // PUT /api/v1/admin/rss-sources?id=1&id=2
  updateMany: (resource, params) => {
    const query = {
      ids: params.ids,
    };
    return httpClientWithErrorHandling(`${apiUrl}/admin/${resource}?${queryString.stringify(query)}`, {
      method: 'PUT',
      body: JSON.stringify(params.data),
    }).then(({ json }) => ({ data: json }));
  },

  // DELETE /api/v1/admin/rss-sources/123
  delete: (resource, params) =>
    httpClientWithErrorHandling(`${apiUrl}/admin/${resource}/${params.id}`, {
      method: 'DELETE',
    }).then(({ json }) => ({ data: json })),

  // DELETE /api/v1/admin/rss-sources?id=1&id=2
  deleteMany: (resource, params) => {
    const query = {
      ids: params.ids,
    };
    return httpClientWithErrorHandling(`${apiUrl}/admin/${resource}?${queryString.stringify(query)}`, {
      method: 'DELETE',
    }).then(({ json }) => ({ data: json }));
  },
};
