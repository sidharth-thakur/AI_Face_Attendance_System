/**
 * Dashboard — overview stats, charts, and recent activity.
 */
import { useState, useEffect } from "react";
import api from "../api";
import StatCard from "../components/StatCard";
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  BarElement,
  Title,
  Tooltip,
  Legend,
  ArcElement,
} from "chart.js";
import { Bar, Doughnut } from "react-chartjs-2";

ChartJS.register(
  CategoryScale,
  LinearScale,
  BarElement,
  Title,
  Tooltip,
  Legend,
  ArcElement
);

export default function Dashboard() {
  const [summary, setSummary] = useState(null);
  const [weekly, setWeekly] = useState([]);
  const [recent, setRecent] = useState([]);

  useEffect(() => {
    Promise.all([
      api.get("/attendance/today"),
      api.get("/attendance/weekly"),
      api.get("/attendance/recent"),
    ]).then(([s, w, r]) => {
      setSummary(s.data);
      setWeekly(w.data);
      setRecent(r.data);
    });
  }, []);

  if (!summary) return <p className="text-gray-500 py-10">Loading dashboard...</p>;

  const attendanceData = {
    labels: weekly.map((d) => d.date.slice(5)), // MM-DD
    datasets: [
      {
        label: "Present",
        data: weekly.map((d) => d.present),
        backgroundColor: "#22C55E",
      },
      {
        label: "Total",
        data: weekly.map((d) => d.total),
        backgroundColor: "#93C5FD",
      },
    ],
  };

  const doughnutData = {
    labels: ["Present", "Late", "Absent", "Early Leave"],
    datasets: [
      {
        data: [summary.present, summary.late, summary.absent, summary.early_leave],
        backgroundColor: ["#22C55E", "#F59E0B", "#EF4444", "#8B5CF6"],
      },
    ],
  };

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Dashboard</h1>

      {/* Stat cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
        <StatCard title="Total Students" value={summary.total_students} color="border-blue-500" icon="👥" />
        <StatCard title="Present Today" value={summary.present} color="border-green-500" icon="✅" />
        <StatCard title="Late" value={summary.late} color="border-yellow-500" icon="⏰" />
        <StatCard title="Absent" value={summary.absent} color="border-red-500" icon="❌" />
        <StatCard title="Early Leave" value={summary.early_leave} color="border-purple-500" icon="🚪" />
      </div>

      {/* Gauge-like attendance rate + charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-xl shadow p-6">
          <h2 className="text-lg font-semibold mb-2">Attendance Rate</h2>
          <div className="flex items-center justify-center">
            <div className="w-48">
              <Doughnut
                data={doughnutData}
                options={{ cutout: "65%", plugins: { legend: { position: "bottom" } } }}
              />
            </div>
            <div className="ml-6 text-center">
              <p className="text-5xl font-bold text-blue-600">{summary.attendance_rate}%</p>
              <p className="text-sm text-gray-500 mt-1">Attendance Rate</p>
            </div>
          </div>
        </div>

        <div className="bg-white rounded-xl shadow p-6">
          <h2 className="text-lg font-semibold mb-4">Weekly Attendance</h2>
          <Bar data={attendanceData} />
        </div>
      </div>

      {/* Recent activity */}
      <div className="bg-white rounded-xl shadow p-6">
        <h2 className="text-lg font-semibold mb-4">Recent Check-ins</h2>
        {recent.length === 0 ? (
          <p className="text-gray-500">No activity yet today.</p>
        ) : (
          <div className="space-y-3">
            {recent.map((a, i) => (
              <div key={i} className="flex items-center gap-4 border-b pb-3 last:border-0">
                {a.photo_path && (
                  <img
                    src={`/snapshots/${a.photo_path.split("/").pop()}`}
                    alt=""
                    className="w-10 h-10 rounded-full object-cover"
                  />
                )}
                {!a.photo_path && (
                  <div className="w-10 h-10 rounded-full bg-blue-100 flex items-center justify-center text-sm font-bold text-blue-600">
                    {a.student_name?.charAt(0)}
                  </div>
                )}
                <div className="flex-1">
                  <p className="font-medium">{a.student_name}</p>
                  <p className="text-xs text-gray-400">Roll: {a.roll_number}</p>
                </div>
                <div className="text-right text-sm">
                  <StatusBadge status={a.status} />
                  <p className="text-gray-400 text-xs mt-1">
                    {a.check_in_time ? new Date(a.check_in_time).toLocaleTimeString() : "—"}
                  </p>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

function StatusBadge({ status }) {
  const colors = {
    Present: "bg-green-100 text-green-800",
    Late: "bg-yellow-100 text-yellow-800",
    Absent: "bg-red-100 text-red-800",
    "Early Leave": "bg-purple-100 text-purple-800",
  };
  return (
    <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${colors[status] || "bg-gray-100"}`}>
      {status}
    </span>
  );
}
