/**
 * Attendance — filterable, paginated attendance records table.
 */
import { useState, useEffect, useCallback } from "react";
import api from "../api";

export default function Attendance() {
  const [records, setRecords] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [filters, setFilters] = useState({
    date_from: "",
    date_to: "",
    class_: "",
    status: "",
  });
  const [loading, setLoading] = useState(false);

  const fetchRecords = useCallback(() => {
    setLoading(true);
    const params = { page };
    if (filters.date_from) params.date_from = filters.date_from;
    if (filters.date_to) params.date_to = filters.date_to;
    if (filters.class_) params.class_ = filters.class_;
    if (filters.status) params.status = filters.status;

    api
      .get("/attendance", { params })
      .then((r) => {
        setRecords(r.data.records);
        setTotal(r.data.total);
      })
      .catch(() => {});
    setLoading(false);
  }, [page, filters]);

  useEffect(() => {
    fetchRecords();
  }, [fetchRecords, page]);

  const totalPages = Math.ceil(total / 50);

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold">Attendance Records</h1>

      {/* Filters */}
      <div className="bg-white rounded-xl shadow p-4 flex flex-wrap gap-3">
        <div className="flex items-center gap-1">
          <label className="text-xs text-gray-500">From</label>
          <input
            type="date"
            className="border rounded-lg px-2 py-1.5 text-sm"
            value={filters.date_from}
            onChange={(e) => setFilters({ ...filters, date_from: e.target.value })}
          />
        </div>
        <div className="flex items-center gap-1">
          <label className="text-xs text-gray-500">To</label>
          <input
            type="date"
            className="border rounded-lg px-2 py-1.5 text-sm"
            value={filters.date_to}
            onChange={(e) => setFilters({ ...filters, date_to: e.target.value })}
          />
        </div>
        <input
          placeholder="Class"
          className="border rounded-lg px-3 py-1.5 text-sm w-28"
          value={filters.class_}
          onChange={(e) => setFilters({ ...filters, class_: e.target.value })}
        />
        <select
          className="border rounded-lg px-3 py-1.5 text-sm"
          value={filters.status}
          onChange={(e) => setFilters({ ...filters, status: e.target.value })}
        >
          <option value="">All Status</option>
          <option value="Present">Present</option>
          <option value="Late">Late</option>
          <option value="Absent">Absent</option>
          <option value="Early Leave">Early Leave</option>
        </select>
        <button
          onClick={() => { setPage(1); fetchRecords(); }}
          className="bg-blue-600 text-white px-4 py-1.5 rounded-lg text-sm hover:bg-blue-700"
        >
          Apply
        </button>
      </div>

      {/* Table */}
      <div className="bg-white rounded-xl shadow overflow-hidden">
        {loading ? (
          <p className="p-6 text-center text-gray-400">Loading...</p>
        ) : (
          <>
            <table className="w-full text-sm">
              <thead className="bg-gray-50 border-b">
                <tr>
                  <th className="text-left px-4 py-3 font-medium text-gray-500">Student</th>
                  <th className="text-left px-4 py-3 font-medium text-gray-500">Roll No.</th>
                  <th className="text-left px-4 py-3 font-medium text-gray-500">Class</th>
                  <th className="text-left px-4 py-3 font-medium text-gray-500">Date</th>
                  <th className="text-left px-4 py-3 font-medium text-gray-500">Check-In</th>
                  <th className="text-left px-4 py-3 font-medium text-gray-500">Check-Out</th>
                  <th className="text-left px-4 py-3 font-medium text-gray-500">Status</th>
                  <th className="text-right px-4 py-3 font-medium text-gray-500">Confidence</th>
                </tr>
              </thead>
              <tbody>
                {records.map((r) => (
                  <tr key={r.id} className="border-b last:border-0 hover:bg-gray-50">
                    <td className="px-4 py-3 font-medium">{r.student_name}</td>
                    <td className="px-4 py-3">{r.roll_number}</td>
                    <td className="px-4 py-3">{r.class}</td>
                    <td className="px-4 py-3">{r.date}</td>
                    <td className="px-4 py-3">{r.check_in_time ? new Date(r.check_in_time).toLocaleTimeString() : "—"}</td>
                    <td className="px-4 py-3">{r.check_out_time ? new Date(r.check_out_time).toLocaleTimeString() : "—"}</td>
                    <td className="px-4 py-3"><StatusBadge status={r.status} /></td>
                    <td className="px-4 py-3 text-right">
                      {r.confidence_score ? `${(r.confidence_score * 100).toFixed(1)}%` : "—"}
                    </td>
                  </tr>
                ))}
                {records.length === 0 && (
                  <tr><td colSpan={8} className="px-4 py-8 text-center text-gray-400">No records found.</td></tr>
                )}
              </tbody>
            </table>

            {/* Pagination */}
            {totalPages > 1 && (
              <div className="flex items-center justify-between px-4 py-3 border-t">
                <p className="text-sm text-gray-500">
                  {total} records | Page {page} of {totalPages}
                </p>
                <div className="flex gap-2">
                  <button
                    disabled={page <= 1}
                    onClick={() => setPage((p) => p - 1)}
                    className="px-3 py-1 rounded border disabled:opacity-40 hover:bg-gray-100 text-sm"
                  >
                    Previous
                  </button>
                  <button
                    disabled={page >= totalPages}
                    onClick={() => setPage((p) => p + 1)}
                    className="px-3 py-1 rounded border disabled:opacity-40 hover:bg-gray-100 text-sm"
                  >
                    Next
                  </button>
                </div>
              </div>
            )}
          </>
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
