// src/components/Navbar.jsx
import { NavLink } from "react-router-dom";
import ThemeToggle from "./ThemeToggle";

export default function Navbar() {
  const navItems = [
    { name: "Registration", path: "/register" },
    { name: "Live Recognition", path: "/recognition" },
    { name: "Chat", path: "/chat" },
  ];

  return (
    <nav className="bg-gray-900 dark:bg-gray-800 text-white px-6 py-3 shadow-md">
      <div className="max-w-7xl mx-auto flex items-center justify-between">
        {/* Logo / App Name */}
        <div className="text-xl font-bold tracking-wide text-blue">
          Face recognition with RAG chatbot
        </div>

        {/* Navigation Links */}
        <div className="flex space-x-6">
          {navItems.map((item) => (
            <NavLink
              key={item.name}
              to={item.path}
              className={({ isActive }) =>
                `px-3 py-2 rounded-md text-sm font-medium ${
                  isActive
                    ? "bg-blue-600 text-white"
                    : "text-gray-300 hover:bg-gray-700 hover:text-white"
                }`
              }
            >
              {item.name}
            </NavLink>
          ))}
          <ThemeToggle/>
        </div>
      </div>
    </nav>
  );
}
