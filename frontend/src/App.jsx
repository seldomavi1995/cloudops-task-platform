import React, { useCallback, useEffect, useState } from "react";
import { api } from "./api.js";

const STATUS_LABELS = {
  todo: "To Do",
  in_progress: "In Progress",
  resolved: "Resolved",
};

const NEXT_STATUS = {
  todo: "in_progress",
  in_progress: "resolved",
  resolved: "todo",
};

export default function App() {
  const [tasks, setTasks] = useState([]);
  const [summary, setSummary] = useState({
    by_status: { todo: 0, in_progress: 0, resolved: 0 },
    by_priority: { low: 0, medium: 0, high: 0, critical: 0 },
  });
  const [health, setHealth] = useState({ status: "checking", database: "-", redis: "-" });
  const [cached, setCached] = useState(false);
  const [filterStatus, setFilterStatus] = useState("");
  const [error, setError] = useState("");
  const [form, setForm] = useState({
    title: "",
    description: "",
    priority: "medium",
    service: "platform",
  });

  const loadData = useCallback(async () => {
    try {
      setError("");
      const [tasksRes, summaryRes, readyRes] = await Promise.all([
        api.listTasks(filterStatus ? { status: filterStatus } : {}),
        api.getSummary(),
        api.getReadiness().catch(() => ({ status: "degraded", database: "error", redis: "error" })),
      ]);
      setTasks(tasksRes.items || []);
      setCached(Boolean(tasksRes.cached));
      setSummary(summaryRes);
      setHealth(readyRes);
    } catch (err) {
      setError(err.message || "Failed to reach backend API");
    }
  }, [filterStatus]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  async function handleCreate(e) {
    e.preventDefault();
    if (!form.title.trim()) return;
    try {
      await api.createTask(form);
      setForm({ title: "", description: "", priority: "medium", service: "platform" });
      await loadData();
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleAdvance(task) {
    try {
      await api.updateTask(task.id, { status: NEXT_STATUS[task.status] });
      await loadData();
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleDelete(id) {
    try {
      await api.deleteTask(id);
      await loadData();
    } catch (err) {
      setError(err.message);
    }
  }

  const isHealthy = health.status === "ready";

  return (
    <div className="page">
      <header className="header">
        <div>
          <p className="eyebrow">Production DevOps Reference Architecture</p>
          <h1>CloudOps Task &amp; Incident Board</h1>
        </div>
        <div className="status-pills">
          <span className={`pill ${isHealthy ? "ok" : "warn"}`}>
            API: {health.status}
          </span>
          <span className={`pill ${health.database === "ok" ? "ok" : "warn"}`}>
            Postgres: {health.database}
          </span>
          <span className={`pill ${health.redis === "ok" ? "ok" : "warn"}`}>
            Redis: {health.redis}
          </span>
          <span className="pill neutral">{cached ? "Source: Cache Hit" : "Source: Live DB"}</span>
        </div>
      </header>

      <section className="metrics-grid">
        <div className="metric-card">
          <span>To Do</span>
          <strong>{summary.by_status.todo}</strong>
        </div>
        <div className="metric-card">
          <span>In Progress</span>
          <strong>{summary.by_status.in_progress}</strong>
        </div>
        <div className="metric-card">
          <span>Resolved</span>
          <strong>{summary.by_status.resolved}</strong>
        </div>
        <div className="metric-card accent">
          <span>Critical Incidents</span>
          <strong>{summary.by_priority.critical}</strong>
        </div>
      </section>

      <section className="panel">
        <h2>Log Operational Task / Incident</h2>
        <form className="task-form" onSubmit={handleCreate}>
          <input
            type="text"
            placeholder="e.g., Rotate EKS node IAM policy"
            value={form.title}
            onChange={(e) => setForm({ ...form, title: e.target.value })}
            required
            minLength={2}
          />
          <input
            type="text"
            placeholder="Service (e.g., eks-cluster, rds)"
            value={form.service}
            onChange={(e) => setForm({ ...form, service: e.target.value })}
          />
          <select
            value={form.priority}
            onChange={(e) => setForm({ ...form, priority: e.target.value })}
          >
            <option value="low">Low</option>
            <option value="medium">Medium</option>
            <option value="high">High</option>
            <option value="critical">Critical</option>
          </select>
          <button type="submit">Create Task</button>
          <textarea
            placeholder="Runbook notes or impact summary (optional)"
            value={form.description}
            onChange={(e) => setForm({ ...form, description: e.target.value })}
            rows={2}
          />
        </form>
      </section>

      <section className="panel">
        <div className="panel-head">
          <h2>Active Queue ({tasks.length})</h2>
          <div className="filters">
            {["", "todo", "in_progress", "resolved"].map((st) => (
              <button
                key={st || "all"}
                type="button"
                className={filterStatus === st ? "active" : ""}
                onClick={() => setFilterStatus(st)}
              >
                {st ? STATUS_LABELS[st] : "All"}
              </button>
            ))}
            <button type="button" onClick={loadData}>
              Refresh
            </button>
          </div>
        </div>

        {error && <div className="error-banner">{error}</div>}

        <div className="task-list">
          {tasks.length === 0 ? (
            <p className="empty">No tasks match the current filter.</p>
          ) : (
            tasks.map((task) => (
              <article key={task.id} className="task-card">
                <div className="task-body">
                  <div className="task-meta">
                    <span className={`badge priority-${task.priority}`}>{task.priority}</span>
                    <span className="badge service">{task.service}</span>
                    <span className={`badge status-${task.status}`}>
                      {STATUS_LABELS[task.status]}
                    </span>
                  </div>
                  <h3>{task.title}</h3>
                  {task.description && <p>{task.description}</p>}
                </div>
                <div className="task-actions">
                  <button type="button" onClick={() => handleAdvance(task)}>
                    Move to {STATUS_LABELS[NEXT_STATUS[task.status]]}
                  </button>
                  <button
                    type="button"
                    className="danger"
                    onClick={() => handleDelete(task.id)}
                  >
                    Delete
                  </button>
                </div>
              </article>
            ))
          )}
        </div>
      </section>

      <footer className="footer">
        <span>3-Tier Stack: React · FastAPI · PostgreSQL · Redis</span>
        <span>Observability: Prometheus /metrics · Grafana Dashboards</span>
      </footer>
    </div>
  );
}
