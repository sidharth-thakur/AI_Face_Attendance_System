/**
 * LiveFeed — real-time webcam stream with sidebar of recognised students.
 */
import { useState, useEffect, useCallback } from "react";
import api from "../api";
import FeedCanvas from "../components/FeedCanvas";

export default function LiveFeed() {
  const [cameraOn, setCameraOn] = useState(false);
  const [recentDetections, setRecentDetections] = useState([]);

  // Poll recent activity for the sidebar
  const fetchRecent = useCallback(() => {
    api.get("/attendance/recent?limit=15")
      .then((r) => setRecentDetections(r.data))
      .catch(() => {});
  }, []);

  useEffect(() => {
    if (cameraOn) {
      const id = setInterval(fetchRecent, 3000);
      return () => clearInterval(id);
    }
  }, [cameraOn, fetchRecent]);

  const toggleCamera = async () => {
    try {
      if (cameraOn) {
        await api.post("/camera/stop");
        setCameraOn(false);
      } else {
        const res = await api.post("/camera/start");
        if (res.data.status === "error") {
          alert(res.data.message || "Failed to start camera");
          return;
        }
        setCameraOn(true);
      }
    } catch (err) {
      alert("Could not reach backend. Is it running?");
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Live Feed</h1>
        <button
          onClick={toggleCamera}
          className={`px-5 py-2 rounded-lg font-medium text-white transition ${
            cameraOn ? "bg-red-600 hover:bg-red-700" : "bg-green-600 hover:bg-green-700"
          }`}
        >
          {cameraOn ? "Stop Camera" : "Start Camera"}
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-4">
        {/* Main video feed: spans 3 columns */}
        <div className="lg:col-span-3">
          {cameraOn ? (
            <FeedCanvas />
          ) : (
            <div className="bg-gray-200 rounded-xl h-96 flex items-center justify-center text-gray-500">
              Press "Start Camera" to begin live recognition
            </div>
          )}
        </div>

        {/* Sidebar: recognised students */}
        <div className="bg-white rounded-xl shadow p-4 max-h-[600px] overflow-y-auto">
          <h2 className="font-semibold text-sm mb-3">Recognised Students</h2>
          {recentDetections.length === 0 ? (
            <p className="text-xs text-gray-400">No detections yet.</p>
          ) : (
            <div className="space-y-3">
              {recentDetections.map((a, i) => (
                <div key={i} className="border rounded-lg p-2 text-sm">
                  <div className="flex items-center gap-2">
                    {a.photo_path ? (
                      <img
                        src={`/snapshots/${a.photo_path.split("/").pop()}`}
                        alt=""
                        className="w-8 h-8 rounded-full object-cover"
                      />
                    ) : (
                      <div className="w-8 h-8 rounded-full bg-blue-100 flex items-center justify-center text-xs font-bold">
                        {a.student_name?.charAt(0)}
                      </div>
                    )}
                    <div className="flex-1 min-w-0">
                      <p className="font-medium truncate">{a.student_name}</p>
                      <p className="text-xs text-gray-400">
                        {a.check_in_time
                          ? new Date(a.check_in_time).toLocaleTimeString()
                          : "—"}
                      </p>
                    </div>
                    <StatusBadge status={a.status} />
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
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
    <span className={`px-1.5 py-0.5 rounded text-[10px] font-medium ${colors[status] || "bg-gray-100"}`}>
      {status}
    </span>
  );
}
