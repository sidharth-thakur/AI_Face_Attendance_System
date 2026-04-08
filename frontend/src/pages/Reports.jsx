/**
 * Reports — date range filter with CSV and PDF download.
 */
import { useState } from "react";

const API = "/api/reports";

export default function Reports() {
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [class_, setClass] = useState("");
  const [status, setStatus] = useState("");

  const params = new URLSearchParams();
  if (dateFrom) params.set("date_from", dateFrom);
  if (dateTo) params.set("date_to", dateTo);
  if (class_) params.set("class_", class_);
  if (status) params.set("status", status);

  const qs = params.toString();

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Reports</h1>

      <div className="bg-white rounded-xl shadow p-6">
        <h2 className="text-lg font-semibold mb-4">Generate Report</h2>
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
          <div>
            <label className="text-xs text-gray-500 block mb-1">From Date</label>
            <input
              type="date"
              className="border w-full rounded-lg px-3 py-2"
              value={dateFrom}
              onChange={(e) => setDateFrom(e.target.value)}
            />
          </div>
          <div>
            <label className="text-xs text-gray-500 block mb-1">To Date</label>
            <input
              type="date"
              className="border w-full rounded-lg px-3 py-2"
              value={dateTo}
              onChange={(e) => setDateTo(e.target.value)}
            />
          </div>
          <div>
            <label className="text-xs text-gray-500 block mb-1">Class</label>
            <input
              className="border w-full rounded-lg px-3 py-2"
              placeholder="e.g. 10-A"
              value={class_}
              onChange={(e) => setClass(e.target.value)}
            />
          </div>
          <div>
            <label className="text-xs text-gray-500 block mb-1">Status</label>
            <select
              className="border w-full rounded-lg px-3 py-2"
              value={status}
              onChange={(e) => setStatus(e.target.value)}
            >
              <option value="">All</option>
              <option value="Present">Present</option>
              <option value="Late">Late</option>
              <option value="Absent">Absent</option>
              <option value="Early Leave">Early Leave</option>
            </select>
          </div>
        </div>

        <div className="flex gap-3">
          <a
            href={`${API}/csv${qs ? `?${qs}` : ""}`}
            className="bg-green-600 text-white px-5 py-2 rounded-lg hover:bg-green-700 text-sm"
            download
          >
            Download CSV
          </a>
          <a
            href={`${API}/pdf${qs ? `?${qs}` : ""}`}
            className="bg-red-600 text-white px-5 py-2 rounded-lg hover:bg-red-700 text-sm"
            download
          >
            Download PDF
          </a>
        </div>
      </div>

      {/* Summary info card */}
      <div className="bg-blue-50 border border-blue-200 rounded-xl p-4 text-sm text-blue-700">
        <p>
          <strong>Tip:</strong> Leave filters blank to download all records. Reports include
          student name, roll number, class, check-in/out times, and attendance status.
        </p>
      </div>
    </div>
  );
}
