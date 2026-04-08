import { Link, useLocation } from "react-router-dom";

const NAV_ITEMS = [
  { label: "Dashboard", path: "/" },
  { label: "Live Feed", path: "/live" },
  { label: "Students", path: "/students" },
  { label: "Attendance", path: "/attendance" },
  { label: "Reports", path: "/reports" },
];

export default function Navbar() {
  const location = useLocation();

  return (
    <nav className="bg-blue-700 text-white shadow-lg">
      <div className="max-w-7xl mx-auto px-4 flex items-center gap-6 h-16">
        <Link to="/" className="font-bold text-lg whitespace-nowrap">
          Face Attendance AI
        </Link>
        <div className="flex gap-1 overflow-x-auto">
          {NAV_ITEMS.map((item) => (
            <Link
              key={item.path}
              to={item.path}
              className={`px-3 py-2 rounded-md text-sm font-medium transition ${
                location.pathname === item.path
                  ? "bg-blue-900/50"
                  : "hover:bg-blue-600"
              }`}
            >
              {item.label}
            </Link>
          ))}
        </div>
      </div>
    </nav>
  );
}
