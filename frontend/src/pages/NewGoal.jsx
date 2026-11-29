import { useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api";
import { formatDate } from "../components/TaskRow.jsx";

const EXAMPLES = [
  "I want to prepare for an AI Engineer interview in the next 7 days.",
  "Remind me to renew my passport by December 20.",
  "Plan my side project launch for this weekend.",
];

function DeadlineConfirm({ interrupt, onSubmit, busy }) {
  const [date, setDate] = useState("");
  const proposed = interrupt.proposed_deadline;

  return (
    <div className="card">
      <h3>Confirm your deadline</h3>
      <p>{interrupt.question}</p>
      <div className="row wrap">
        {proposed && (
          <button className="btn primary" disabled={busy} onClick={() => onSubmit({ confirmed: true })}>
            Yes, that's right
          </button>
        )}
        <input type="date" value={date} onChange={(e) => setDate(e.target.value)} />
        <button
          className="btn"
          disabled={busy || !date}
          onClick={() => onSubmit({ confirmed: false, deadline: date })}
        >
          Use this date instead
        </button>
        <button className="btn ghost danger" disabled={busy} onClick={() => onSubmit({ confirmed: false })}>
          Cancel
        </button>
      </div>
    </div>
  );
}

function PlanReview({ interrupt, onSubmit, busy }) {
  const original = interrupt.plan;
  const [tasks, setTasks] = useState(original.tasks);
  const [feedback, setFeedback] = useState("");

  const edited = JSON.stringify(tasks) !== JSON.stringify(original.tasks);
  const unscheduled = interrupt.scheduling_status !== "scheduled";

  const update = (i, patch) =>
    setTasks((list) => list.map((t, idx) => (idx === i ? { ...t, ...patch } : t)));

  const remove = (i) =>
    setTasks((list) => {
      const gone = list[i].task_id;
      return list
        .filter((_, idx) => idx !== i)
        .map((t) => ({ ...t, depends_on: t.depends_on.filter((d) => d !== gone) }));
    });

  const add = () =>
    setTasks((list) => [
      ...list,
      {
        task_id: `user_${Date.now()}`,
        title: "New task",
        description: "",
        estimated_minutes: 30,
        depends_on: [],
        resource_urls: [],
        scheduled_start: null,
        scheduled_end: null,
      },
    ]);

  const total = tasks.reduce((sum, t) => sum + (Number(t.estimated_minutes) || 0), 0);

  return (
    <div className="card">
      <h3>Review your plan</h3>
      <p><strong>{original.goal}</strong></p>
      {original.summary && original.summary !== original.goal && <p className="muted">{original.summary}</p>}
      {original.deadline && <p className="muted small">Deadline: {formatDate(original.deadline)}</p>}

      {unscheduled && interrupt.scheduling_message && (
        <div className="warning">{interrupt.scheduling_message}</div>
      )}

      <ul className="plan-list">
        {tasks.map((t, i) => (
          <li key={t.task_id} className="plan-task">
            <div className="row">
              <input
                className="grow"
                value={t.title}
                onChange={(e) => update(i, { title: e.target.value })}
                aria-label="Task title"
              />
              <input
                type="number"
                min="1"
                className="narrow"
                value={t.estimated_minutes}
                onChange={(e) => update(i, { estimated_minutes: Number(e.target.value) })}
                aria-label="Estimated minutes"
              />
              <span className="muted small">min</span>
              <button className="btn ghost danger" onClick={() => remove(i)} aria-label="Remove task">✕</button>
            </div>
            {t.description && <div className="muted small">{t.description}</div>}
            <div className="muted small">
              {t.scheduled_start
                ? t.scheduled_start === t.scheduled_end
                  ? formatDate(t.scheduled_start)
                  : `${formatDate(t.scheduled_start)} – ${formatDate(t.scheduled_end)}`
                : "Unscheduled"}
              {t.depends_on.length > 0 && ` · after ${t.depends_on.join(", ")}`}
            </div>
          </li>
        ))}
      </ul>

      <div className="row between">
        <button className="btn ghost" onClick={add} disabled={busy}>+ Add task</button>
        <span className="muted small">Total: {Math.round(total / 60 * 10) / 10} h</span>
      </div>

      <hr />

      <textarea
        rows={2}
        placeholder="Not quite right? Tell LifeInbox what to change, then regenerate…"
        value={feedback}
        onChange={(e) => setFeedback(e.target.value)}
      />

      <div className="row wrap">
        {edited ? (
          <button
            className="btn primary"
            disabled={busy || tasks.length === 0}
            onClick={() => onSubmit({ decision: "edit", plan: { ...original, tasks } })}
          >
            Save edits &amp; reschedule
          </button>
        ) : (
          <button className="btn primary" disabled={busy} onClick={() => onSubmit({ decision: "approve" })}>
            Approve &amp; save plan
          </button>
        )}
        <button
          className="btn"
          disabled={busy}
          onClick={() => onSubmit({ decision: "regenerate", feedback: feedback.trim() || null })}
        >
          Regenerate
        </button>
      </div>
      {edited && <div className="muted small">Reschedule your edits first, then approve.</div>}
    </div>
  );
}

function Result({ run, onReset }) {
  const r = run.result;

  return (
    <div className="card">
      {r?.type === "plan" && (
        <>
          <h3>Plan saved 🎉</h3>
          <p>Your tasks are on your calendar.</p>
          <Link className="btn primary" to={`/goals/${r.goal_id}`}>View goal</Link>
        </>
      )}
      {r?.type === "task" && (
        <>
          <h3>Task added</h3>
          <p>{r.task.title}{r.task.deadline ? ` — due ${formatDate(r.task.deadline)}` : ""}</p>
          <Link className="btn primary" to="/tasks">View tasks</Link>
        </>
      )}
      {r?.type === "research" && (
        <>
          <h3>Research results</h3>
          <ul className="plain-list">
            {r.results.map((x) => (
              <li key={x.url}>
                <a className="link" href={x.url} target="_blank" rel="noreferrer noopener">{x.title || x.url}</a>
              </li>
            ))}
          </ul>
        </>
      )}
      {run.status === "ended" && (
        <>
          <h3>Nothing created</h3>
          <p>{run.message}</p>
        </>
      )}
      <button className="btn ghost" onClick={onReset} style={{ marginTop: 12 }}>Start another</button>
    </div>
  );
}

export default function NewGoal() {
  const [message, setMessage] = useState("");
  const [run, setRun] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const call = async (fn) => {
    setBusy(true);
    setError("");
    try {
      setRun(await fn());
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  };

  const start = (e) => {
    e.preventDefault();
    call(() => api.startRun(message.trim()));
  };
  const resume = (value) => call(() => api.resumeRun(run.run_id, value));
  const reset = () => { setRun(null); setMessage(""); setError(""); };

  const waiting = run && (run.status === "awaiting_deadline" || run.status === "awaiting_plan_review");

  return (
    <>
      <h2>New goal</h2>

      {!run && (
        <form className="card" onSubmit={start}>
          <textarea
            rows={3}
            required
            minLength={3}
            maxLength={2000}
            placeholder="What do you want to achieve, and by when?"
            value={message}
            onChange={(e) => setMessage(e.target.value)}
            disabled={busy}
          />
          <div className="examples">
            {EXAMPLES.map((ex) => (
              <button type="button" key={ex} className="chip" onClick={() => setMessage(ex)}>{ex}</button>
            ))}
          </div>
          <button className="btn primary" disabled={busy || message.trim().length < 3}>
            {busy ? "Thinking…" : "Create plan"}
          </button>
        </form>
      )}

      {busy && <div className="card muted">LifeInbox is working on it — this can take up to a minute…</div>}
      {error && <div className="error">{error}</div>}

      {run && waiting && !busy && run.interrupt?.type === "deadline_confirmation" && (
        <DeadlineConfirm key={run.interrupt.question} interrupt={run.interrupt} onSubmit={resume} busy={busy} />
      )}
      {run && waiting && !busy && run.interrupt?.type === "plan_review" && (
        <PlanReview
          key={JSON.stringify(run.interrupt.plan)}
          interrupt={run.interrupt}
          onSubmit={resume}
          busy={busy}
        />
      )}
      {run && !waiting && !busy && <Result run={run} onReset={reset} />}
    </>
  );
}
