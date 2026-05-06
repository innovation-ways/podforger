/**
 * Web Streams Polyfill for Node.js
 *
 * Required by MSW 2.x which uses web streams API.
 * Must run before any MSW imports.
 */
import { ReadableStream, TransformStream, WritableStream } from 'node:stream/web';

// Apply polyfills globally before any other imports
if (typeof globalThis.ReadableStream === 'undefined') {
  Object.assign(globalThis, { ReadableStream });
}
if (typeof globalThis.TransformStream === 'undefined') {
  Object.assign(globalThis, { TransformStream });
}
if (typeof globalThis.WritableStream === 'undefined') {
  Object.assign(globalThis, { WritableStream });
}
