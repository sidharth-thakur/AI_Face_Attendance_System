/**
 * MJPEG video canvas — displays the live webcam stream from the backend.
 */
import { useState } from "react";

export default function FeedCanvas() {
  const [error, setError] = useState(false);
  const [loaded, setLoaded] = useState(false);

  return (
    <div className="relative bg-black rounded-xl overflow-hidden shadow">
      {!loaded && !error && (
        <div className="flex items-center justify-center h-96 text-white">
          Loading video feed...
        </div>
      )}
      {error && (
        <div className="flex flex-col items-center justify-center h-96 text-white gap-3">
          <p className="text-lg font-semibold">Camera feed unavailable</p>
          <p className="text-sm text-gray-400">
            Start the camera from the button below, or check that the backend
            has access to a webcam.
          </p>
        </div>
      )}
      <img
        src="/stream"
        alt="Live webcam feed"
        className={`w-full ${loaded ? "block rounded-xl" : "hidden"}`}
        onLoad={() => setLoaded(true)}
        onError={() => setError(true)}
      />
    </div>
  );
}
