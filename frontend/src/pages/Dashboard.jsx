import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api";
import { formatDate } from "../components/TaskRow.jsx";

function ProgressBar({ done, total }) {
  const pct = total ? Math.round((done / total) * 100) : 0;
  return (
    <div className="progress" title={`${pct}%`}>
      <div className="progress-fill" style={{ width: `${pct}%` }} />
    </div>
  );
}

export default function Dashboard() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api.dashboard().then(setData).catch((e) => setError(e.message));
  }, []);

  if (error) return <div className="error">{error}</div>;
  if (!data) return <div className="muted">Loading…</div>;

  const stats = [
    ["To do", data.pending_tasks],
    ["In progress", data.in_progress_tasks],
    ["Done", data.completed_tasks],
    ["Overdue", data.overdue_tasks, data.overdue_tasks > 0],
  ];

  return (
    <>
      <div className="row between">
        <h2>Dashboard</h2>
        <Link to="/new" className="btn primary">+ New goal</Link>
      </div>

      <div className="stats">
        {stats.map(([label, value, warn]) => (
          <div key={label} className={`card stat ${warn ? "warn" : ""}`}>
            <div className="stat-value">{value}</div>
            <div className="muted">{label}</div>
          </div>
        ))}
      </div>

      <h3>Active goals</h3>
      {data.active_goals.length === 0 ? (
        <div className="card muted">
          No goals yet. <Link to="/new" className="link">Describe a goal</Link> and LifeInbox will plan it.
        </div>
      ) : (
        <div className="grid">
          {data.active_goals.map((g) => (
            <Link key={g.id} to={`/goals/${g.id}`} className="card goal">
              <div className="goal-title">{g.title}</div>
              <div className="muted small">
                {g.goal_type}
                {g.deadline ? ` · due ${formatDate(g.deadline)}` : ""}
              </div>
              <ProgressBar done={g.completed_tasks} total={g.total_tasks} />
              <div className="muted small">{g.completed_tasks}/{g.total_tasks} tasks done</div>
            </Link>
          ))}
        </div>
      )}

      {data.overdue.length > 0 && (
        <>
          <h3>Overdue</h3>
          <ul className="card plain-list">
            {data.overdue.map((t) => (
              <li key={t.id}><span>{t.title}</span><span className="muted small">{formatDate(t.deadline)}</span></li>
            ))}
          </ul>
        </>
      )}

      <h3>Next 7 days</h3>
      {data.upcoming_tasks.length === 0 ? (
        <div className="card muted">Nothing scheduled for the coming week.</div>
      ) : (
        <ul className="card plain-list">
          {data.upcoming_tasks.map((t) => (
            <li key={t.id}><span>{t.title}</span><span className="muted small">{formatDate(t.deadline)}</span></li>
          ))}
        </ul>
      )}
    </>
  );
}
