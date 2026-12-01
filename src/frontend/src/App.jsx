import { AppProvider } from './context/AppContext';
import HomePage from './pages/HomePage';
import MemoryPage from './pages/MemoryPage';

function App() {
  return (
    <AppProvider>
      <HomePage />
    </AppProvider>
  );
}

export default App;