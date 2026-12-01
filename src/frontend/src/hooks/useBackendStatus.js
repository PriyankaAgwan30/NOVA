import { useEffect, useState } from 'react';
import api from '../services/api';

export function useBackendStatus() {
  const [status, setStatus] = useState('checking');
  const [error, setError] = useState(null);
  const [retryCount, setRetryCount] = useState(0);

  useEffect(() => {
    let isMounted = true;

    const checkStatus = async () => {
      try {
        await api.get('/health');
        if (isMounted) {
          setStatus('online');
          setError(null);
        }
      } catch (err) {
        if (isMounted) {
          setStatus('offline');
          setError(err.message || 'Unable to reach backend');
        }
      } finally {
        if (isMounted) {
          setRetryCount((count) => count + 1);
        }
      }
    };

    checkStatus();
    const interval = window.setInterval(checkStatus, 10000);

    return () => {
      isMounted = false;
      window.clearInterval(interval);
    };
  }, []);

  return { status, error, retryCount };
}
