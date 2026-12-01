import { createContext, useMemo, useState } from 'react';

export const AppContext = createContext(null);

export function AppProvider({ children }) {
  const [backendStatus, setBackendStatus] = useState('checking');

  const value = useMemo(() => ({ backendStatus, setBackendStatus }), [backendStatus]);

  return <AppContext.Provider value={value}>{children}</AppContext.Provider>;
}
