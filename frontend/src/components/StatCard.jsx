/**
 * A single summary stat card for the Dashboard.
 */
export default function StatCard({ title, value, color, icon }) {
  return (
    <div
      className={`bg-white rounded-xl shadow p-6 border-l-4 ${color} flex items-center gap-4`}
    >
      {icon && <span className="text-3xl">{icon}</span>}
      <div>
        <p className="text-sm text-gray-500">{title}</p>
        <p className="text-3xl font-bold">{value}</p>
      </div>
    </div>
  );
}
