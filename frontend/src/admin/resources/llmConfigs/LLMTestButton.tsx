import { Button } from '@mui/material';
import { useRecordContext, useNotify } from 'react-admin';
import { useState } from 'react';

/**
 * F070: Authentication is handled via httpOnly session cookies
 */
export const LLMTestButton = () => {
  const record = useRecordContext();
  const notify = useNotify();
  const [testing, setTesting] = useState(false);

  const handleTest = async () => {
    if (!record) return;

    setTesting(true);
    try {
      const response = await fetch(`/api/v1/admin/llm-configs/${record.id}/test`, {
        method: 'POST',
        credentials: 'include', // Send httpOnly session cookie
      });

      if (!response.ok) {
        throw new Error('Test request failed');
      }

      const result = await response.json();

      if (result.success) {
        notify(`Test successful! Response: ${result.response}`, { type: 'success' });
      } else {
        notify(`Test failed: ${result.error}`, { type: 'error' });
      }
    } catch {
      notify('Test failed: Network error', { type: 'error' });
    } finally {
      setTesting(false);
    }
  };

  return (
    <Button onClick={handleTest} disabled={testing} size="small" variant="outlined">
      {testing ? 'Testing...' : 'Test'}
    </Button>
  );
};
