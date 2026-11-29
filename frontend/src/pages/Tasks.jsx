import { useEffect, useState } from "react";
import { api } from "../api";
import TaskRow from "../components/TaskRow.jsx";

const FILTERS = [
  ["", "All"],
  ["pending", "To do"],
  ["in_progress", "In progress"],
  ["completed", "Done"],
];

export default function Tasks() {
  const [tasks, setTasks] = useState(null);
  const [filter, setFilter] = useState("");
  const [error, setError] = useState("");
  const [form, setForm] = useState({ title: "", deadline: "", estimated_minutes: "" });

  useEffect(() => {
    setTasks(null);
    api.tasks({ status: filter }).then(setTasks).catch((e) => setError(e.message));
  }, [filter]);

  const add = async (e) => {
    e.preventDefault();
    setError("");
    try {
      const created = await api.createTask({
        title: form.title.trim(),
        deadline: form.deadline || null,
        estimated_minutes: form.estimated_minutes ? Number(form.estimated_minutes) : null,
      });
      setForm({ title: "", deadline: "", estimated_minutes: "" });
      if (!filter || filter === created.status) setTasks((t) => [created, ...(t || [])]);
    } catch (err) {
      setError(err.message);
    }
  };

  const replace = (updated) =>
    setTasks((list) =>
      list
        .map((t) => (t.id === updated.id ? updated : t))
        .filter((t) => !filter || t.status === filter)
    );
  const remove = (id) => setTasks((list) => list.filter((t) => t.id !== id));

  return (
    <>
      <h2>Tasks</h2>

      <form className="card row wrap" onSubmit={add}>
        <input
          className="grow"
          placeholder="Add a task…"
          required
          value={form.title}
          onChange={(e) => setForm({ ...form, title: e.target.value })}
        />
        <input type="date" value={form.deadline} onChange={(e) => setForm({ ...form, deadline: e.target.value })} />
        <input
          type="number"
          min="1"
          placeholder="Minutes"
          className="narrow"
          value={form.estimated_minutes}
          onChange={(e) => setForm({ ...form, estimated_minutes: e.target.value })}
        />
        <button className="btn primary">Add</button>
      </form>

      {error && <div className="error">{error}</div>}

      <div className="tabs">
        {FILTERS.map(([v, l]) => (
          <button key={v} className={`tab ${filter === v ? "active" : ""}`} onClick={() => setFilter(v)}>
            {l}
          </button>
        ))}
      </div>

      {tasks === null ? (
        <div className="muted">Loading…</div>
      ) : tasks.length === 0 ? (
        <div className="card muted">No tasks here.</div>
      ) : (
        <ul className="card task-list">
          {tasks.map((t) => (
            <TaskRow key={t.id} task={t} onChange={replace} onDelete={remove} />
          ))}
        </ul>
      )}
    </>
  );
}
