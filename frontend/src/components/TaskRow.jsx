import { api } from "../api";

export const STATUS_LABELS = {
  pending: "To do",
  in_progress: "In progress",
  completed: "Done",
};

export function formatDate(d) {
  if (!d) return "";
  return new Date(`${d}T00:00:00`).toLocaleDateString(undefined, {
    day: "numeric",
    month: "short",
  });
}

function hostOf(u) {
  try {
    return new URL(u).hostname;
  } catch {
    return u;
  }
}

export default function TaskRow({ task, onChange, onDelete, showGoalLink }) {
  const setStatus = async (status) => {
    const updated = await api.updateTask(task.id, { status });
    onChange(updated);
  };

  const remove = async () => {
    await api.deleteTask(task.id);
    onDelete(task.id);
  };

  const done = task.status === "completed";
  const range =
    task.scheduled_start && task.scheduled_end
      ? task.scheduled_start === task.scheduled_end
        ? formatDate(task.scheduled_start)
        : `${formatDate(task.scheduled_start)} – ${formatDate(task.scheduled_end)}`
      : task.deadline
      ? `Due ${formatDate(task.deadline)}`
      : "";

  return (
    <li className={`task ${done ? "done" : ""}`}>
      <input
        type="checkbox"
        checked={done}
        onChange={(e) => setStatus(e.target.checked ? "completed" : "pending")}
        aria-label="Mark complete"
      />
      <div className="task-main">
        <div className="task-title">
          {task.title}
          {task.source === "ai" && <span className="badge">AI</span>}
        </div>
        {task.description && <div className="muted small">{task.description}</div>}
        <div className="muted small">
          {range}
          {task.estimated_minutes ? ` · ${task.estimated_minutes} min` : ""}
        </div>
        {task.resource_urls?.length > 0 && (
          <div className="small">
            {task.resource_urls.map((u) => (
              <a key={u} href={u} target="_blank" rel="noreferrer noopener" className="link">
                {hostOf(u)}
              </a>
            ))}
          </div>
        )}
      </div>
      <select value={task.status} onChange={(e) => setStatus(e.target.value)}>
        {Object.entries(STATUS_LABELS).map(([v, l]) => (
          <option key={v} value={v}>{l}</option>
        ))}
      </select>
      <button className="btn ghost danger" onClick={remove} aria-label="Delete task">✕</button>
    </li>
  );
}
