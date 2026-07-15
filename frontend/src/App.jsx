// src/App.jsx
import { BrowserRouter as Router, Routes, Route } from "react-router-dom";
import Navbar from "./components/Navbar";
import Registration from "./pages/Registration";
import Recognition from "./pages/Recognition";
import Chat from "./pages/Chat";

export default function App() {
  return (
    <Router>
      <Navbar />
      <div className="min-h-screen bg-gray-100 dark:bg-gray-900 text-gray-900 dark:text-gray-100">
      <Routes>
        <Route path="/register" element={<Registration />} />
        <Route path="/recognition" element={<Recognition />} />
        <Route path="/chat" element={<Chat />} />
      </Routes>
      </div>
    </Router>

  );
}
