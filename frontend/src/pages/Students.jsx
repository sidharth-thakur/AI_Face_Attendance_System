/**
 * Students — register, list, edit, and delete students.
 */
import { useState, useEffect, useCallback } from "react";
import api from "../api";

export default function Students() {
  const [students, setStudents] = useState([]);
  const [showForm, setShowForm] = useState(false);
  const [editId, setEditId] = useState(null);
  const [search, setSearch] = useState("");
  const [filterClass, setFilterClass] = useState("");
  const [filterSection, setFilterSection] = useState("");
  const [loading, setLoading] = useState(false);
  const [form, setForm] = useState({
    name: "",
    roll_number: "",
    class: "",
    section: "",
    email: "",
    photos: [],
  });

  const fetchStudents = useCallback(() => {
    let params = {};
    if (filterClass) params.class_ = filterClass;
    if (filterSection) params.section = filterSection;
    if (search) params.search = search;
    api.get("/students", { params }).then((r) => setStudents(r.data));
  }, [filterClass, filterSection, search]);

  useEffect(() => {
    fetchStudents();
  }, [fetchStudents]);

  const handlePhotoChange = (e) => {
    setForm((f) => ({ ...f, photos: Array.from(e.target.files) }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      const fd = new FormData();
      fd.append("name", form.name);
      fd.append("roll_number", form.roll_number);
      fd.append("class", form.class);
      if (form.section) fd.append("section", form.section);
      if (form.email) fd.append("email", form.email);
      for (const p of form.photos) fd.append("photos", p);

      if (editId) {
        // For now, edit only updates non-photo fields
        await api.put(`/students/${editId}`, {
          name: form.name,
          class: form.class,
          section: form.section,
          email: form.email,
        });
      } else {
        await api.post("/students", fd, {
          headers: { "Content-Type": "multipart/form-data" },
        });
      }

      resetForm();
      fetchStudents();
    } catch (err) {
      alert(err.response?.data?.detail || "Failed to save student");
    }
    setLoading(false);
  };

  const handleEdit = (s) => {
    setEditId(s.id);
    setShowForm(true);
    setForm({
      name: s.name,
      roll_number: s.roll_number,
      class: s.class,
      section: s.section || "",
      email: s.email || "",
      photos: [],
    });
  };

  const handleDelete = async (id) => {
    if (!confirm("Delete this student? This cannot be undone.")) return;
    await api.delete(`/students/${id}`);
    fetchStudents();
  };

  const resetForm = () => {
    setShowForm(false);
    setEditId(null);
    setForm({ name: "", roll_number: "", class: "", section: "", email: "", photos: [] });
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Students</h1>
          <p className="text-gray-500 text-sm">Manage student registrations</p>
        </div>
        <button
          onClick={() => { resetForm(); setShowForm(true); }}
          className="bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700"
        >
          + Register Student
        </button>
      </div>

      {/* Filters */}
      <div className="bg-white rounded-xl shadow p-4 flex flex-wrap gap-3">
        <input
          placeholder="Search name or roll..."
          className="border rounded-lg px-3 py-2 text-sm flex-1 min-w-[200px]"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        <input
          placeholder="Class"
          className="border rounded-lg px-3 py-2 text-sm w-32"
          value={filterClass}
          onChange={(e) => setFilterClass(e.target.value)}
        />
        <input
          placeholder="Section"
          className="border rounded-lg px-3 py-2 text-sm w-32"
          value={filterSection}
          onChange={(e) => setFilterSection(e.target.value)}
        />
      </div>

      {/* Registration / Edit Form */}
      {showForm && (
        <div className="bg-white rounded-xl shadow p-6">
          <h2 className="text-lg font-semibold mb-4">
            {editId ? "Edit Student" : "Register New Student"}
          </h2>
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div>
                <label className="text-sm font-medium">Name *</label>
                <input
                  required
                  className="border w-full rounded-lg px-3 py-2 mt-1"
                  value={form.name}
                  onChange={(e) => setForm({ ...form, name: e.target.value })}
                />
              </div>
              <div>
                <label className="text-sm font-medium">Roll Number *</label>
                <input
                  required
                  className="border w-full rounded-lg px-3 py-2 mt-1"
                  value={form.roll_number}
                  disabled={!!editId}
                  onChange={(e) => setForm({ ...form, roll_number: e.target.value })}
                />
              </div>
              <div>
                <label className="text-sm font-medium">Class *</label>
                <input
                  required
                  className="border w-full rounded-lg px-3 py-2 mt-1"
                  value={form.class}
                  onChange={(e) => setForm({ ...form, class: e.target.value })}
                />
              </div>
              <div>
                <label className="text-sm font-medium">Section</label>
                <input
                  className="border w-full rounded-lg px-3 py-2 mt-1"
                  value={form.section}
                  onChange={(e) => setForm({ ...form, section: e.target.value })}
                />
              </div>
              <div>
                <label className="text-sm font-medium">Email</label>
                <input
                  type="email"
                  className="border w-full rounded-lg px-3 py-2 mt-1"
                  value={form.email}
                  onChange={(e) => setForm({ ...form, email: e.target.value })}
                />
              </div>
              {!editId && (
                <div>
                  <label className="text-sm font-medium">Photos (min 5) *</label>
                  <input
                    type="file"
                    multiple
                    accept="image/*"
                    required
                    className="border w-full rounded-lg px-3 py-2 mt-1 text-sm"
                    onChange={handlePhotoChange}
                  />
                  <p className="text-xs text-gray-400 mt-1">
                    {form.photos.length} photos selected
                  </p>
                </div>
              )}
            </div>
            <div className="flex gap-3">
              <button
                type="submit"
                disabled={loading}
                className="bg-blue-600 text-white px-6 py-2 rounded-lg hover:bg-blue-700 disabled:opacity-50"
              >
                {loading ? "Saving..." : editId ? "Update" : "Register"}
              </button>
              <button
                type="button"
                onClick={resetForm}
                className="px-4 py-2 rounded-lg border hover:bg-gray-100"
              >
                Cancel
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Student table */}
      <div className="bg-white rounded-xl shadow overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-gray-50 border-b">
            <tr>
              <th className="text-left px-4 py-3 font-medium text-gray-500">Photo</th>
              <th className="text-left px-4 py-3 font-medium text-gray-500">Name</th>
              <th className="text-left px-4 py-3 font-medium text-gray-500">Roll No.</th>
              <th className="text-left px-4 py-3 font-medium text-gray-500">Class</th>
              <th className="text-left px-4 py-3 font-medium text-gray-500">Section</th>
              <th className="text-left px-4 py-3 font-medium text-gray-500">Email</th>
              <th className="text-right px-4 py-3 font-medium text-gray-500">Actions</th>
            </tr>
          </thead>
          <tbody>
            {students.map((s) => (
              <tr key={s.id} className="border-b last:border-0 hover:bg-gray-50">
                <td className="px-4 py-3">
                  {s.photo_path ? (
                    <img
                      src={`/snapshots/${s.photo_path.split("/").pop()}`}
                      alt=""
                      className="w-8 h-8 rounded-full object-cover"
                    />
                  ) : (
                    <div className="w-8 h-8 rounded-full bg-blue-100 flex items-center justify-center text-xs font-bold text-blue-600">
                      {s.name.charAt(0)}
                    </div>
                  )}
                </td>
                <td className="px-4 py-3 font-medium">{s.name}</td>
                <td className="px-4 py-3">{s.roll_number}</td>
                <td className="px-4 py-3">{s.class}</td>
                <td className="px-4 py-3">{s.section || "—"}</td>
                <td className="px-4 py-3">{s.email || "—"}</td>
                <td className="px-4 py-3 text-right space-x-2">
                  <button
                    onClick={() => handleEdit(s)}
                    className="text-blue-600 hover:underline text-xs"
                  >
                    Edit
                  </button>
                  <button
                    onClick={() => handleDelete(s.id)}
                    className="text-red-600 hover:underline text-xs"
                  >
                    Delete
                  </button>
                </td>
              </tr>
            ))}
            {students.length === 0 && (
              <tr>
                <td colSpan={7} className="px-4 py-8 text-center text-gray-400">
                  No students found.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
