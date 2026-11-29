import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api } from "../api";
import TaskRow, { formatDate } from "../components/TaskRow.jsx";

export default function GoalDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [goal, setGoal] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api.goal(id).then(setGoal).catch((e) => setError(e.message));
  }, [id]);

  if (error) return <div className="error">{error}</div>;
  if (!goal) return <div className="muted">Loading…</div>;

  const recount = (tasks) => ({
    ...goal,
    tasks,
    total_tasks: tasks.length,
    completed_tasks: tasks.filter((t) => t.status === "completed").length,
  });
  const replace = (u) => setGoal(recount(goal.tasks.map((t) => (t.id === u.id ? u : t))));
  const remove = (tid) => setGoal(recount(goal.tasks.filter((t) => t.id !== tid)));

  const removeGoal = async () => {
    if (!window.confirm("Delete this goal and all of its tasks?")) return;
    await api.deleteGoal(goal.id);
    navigate("/");
  };

  const pct = goal.total_tasks ? Math.round((goal.completed_tasks / goal.total_tasks) * 100) : 0;
  const summary = goal.plans[0]?.summary;

  return (
    <>
      <Link to="/" className="link small">← Dashboard</Link>
      <div className="row between">
        <h2>{goal.title}</h2>
        <button className="btn ghost danger" onClick={removeGoal}>Delete goal</button>
      </div>
      <div className="muted">
        {goal.goal_type}
        {goal.deadline ? ` · deadline ${formatDate(goal.deadline)}` : ""}
      </div>
      {summary && summary !== goal.title && <p>{summary}</p>}

      <div className="progress big"><div className="progress-fill" style={{ width: `${pct}%` }} /></div>
      <div className="muted small">{goal.completed_tasks}/{goal.total_tasks} tasks done ({pct}%)</div>

      <ul className="card task-list">
        {goal.tasks.map((t) => (
          <TaskRow key={t.id} task={t} onChange={replace} onDelete={remove} />
        ))}
      </ul>
    </>
  );
}
