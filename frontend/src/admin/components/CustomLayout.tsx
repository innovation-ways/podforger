/**
 * Custom Layout for React-Admin
 * Uses custom AppBar with theme toggle hint
 */

'use client';

import { Layout } from 'react-admin';
import { CustomAppBar } from './CustomAppBar';

export const CustomLayout = (props: any) => <Layout {...props} appBar={CustomAppBar} />;
