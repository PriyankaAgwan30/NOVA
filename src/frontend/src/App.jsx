import { AppProvider } from './context/AppContext';
import { ThemeProvider } from './context/ThemeContext';
import HomePage from './pages/HomePage';
import './styles/theme.css';

function App() {
  return (
    <ThemeProvider>
      <AppProvider>
        <HomePage />
      </AppProvider>
    </ThemeProvider>
  );
}

export default App;
