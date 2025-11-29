/**
 * React-Admin Data Provider
 * Maps React-Admin operations to PodForger API endpoints with JWT authentication
 */

import { DataProvider, fetchUtils } from 'react-admin';
import queryString from 'query-string';

const apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

interface HttpClientOptions {
  headers?: Headers;
  method?: string;
  body?: string;
}

// Custom httpClient to add JWT token to requests
const httpClient = (url: string, options: HttpClientOptions = {}) => {
  if (!options.headers) {
    options.headers = new Headers({ Accept: 'application/json' });
  }
  const token = localStorage.getItem('token');
  if (token) {
    options.headers.set('Authorization', `Bearer ${token}`);
  }
  return fetchUtils.fetchJson(url, options);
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

// Helper function to convert React-Admin 'id' sort field to resource-specific field
const convertSortField = (resource: string, field: string) => {
  if (field === 'id') {
    return idFieldMap[resource] || 'id';
  }
  return field;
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

export const dataProvider: DataProvider = {
  // GET /api/v1/admin/rss-sources?page=1&page_size=20
  getList: (resource, params) => {
    const { page = 1, perPage = 10 } = params.pagination || {};
    const { field = 'id', order = 'ASC' } = params.sort || {};
    const query = {
      page: page,
      page_size: perPage,
      sortField: convertSortField(resource, field),
      sortOrder: order,
      ...params.filter,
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
    const query = {
      page: page,
      page_size: perPage,
      sortField: convertSortField(resource, field),
      sortOrder: order,
      [params.target]: params.id,
      ...params.filter,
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
