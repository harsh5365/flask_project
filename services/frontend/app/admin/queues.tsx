import { recentJobs } from "./flower";
import { JobHistory } from "./job-history";
import { request } from "../request";
import { Consumption, RefreshQueues, Retry } from "./queue-controls";

type Snapshot = {
  queues: {
    name: string;
    worker: string | null;
    paused: boolean;
    waiting: number;
    running: number;
    succeeded: number;
    failed: number;
  }[];
  failures: {
    id: string;
    task: string;
    occurred_at: string;
    error: string;
    retryable: boolean;
  }[];
};

export async function Queues() {
  const [response, jobs] = await Promise.all([request("/admin/queues"), recentJobs()]);
  if (!response.ok) return (
    <><article className="row"><p role="alert">Queue monitor unavailable.</p><RefreshQueues /></article><JobHistory jobs={jobs} /></>
  );
  const { queues, failures }: Snapshot = await response.json();
  const minute = Date.now() - 60_000;
  const completed = jobs?.filter(j => j.updated >= minute && ["SUCCESS", "FAILURE"].includes(j.state));
  const runtimes = completed?.flatMap(j => j.runtime == null ? [] : [j.runtime]) ?? [];
  const partial = jobs?.length === 200 && jobs[199].updated >= minute;
  const metrics = [
    ["Waiting", queues.reduce((sum, q) => sum + q.waiting, 0)],
    ["Running", queues.reduce((sum, q) => sum + q.running, 0)],
    ["Finished · last minute", completed ? (partial ? completed.length + "+" : completed.length) : "—"],
    [partial ? "Avg. runtime · sample" : "Avg. runtime · last minute", runtimes.length ? Math.round(1000 * runtimes.reduce((a, b) => a + b) / runtimes.length) + " ms" : "—"],
  ];
  return (
    <>
      <section className="admin-metrics queue-metrics" aria-label="Queue overview">
        {metrics.map(([label, value]) => <article key={label}><span>{label}</span><strong>{value}</strong></article>)}
      </section>
      <article>
        <div className="row"><h2>Worker status</h2><RefreshQueues /></div>
        <small>Pausing stops new deliveries. Running jobs can finish. Workers resume all queues on restart.</small>
        <div className="admin-table" tabIndex={0} role="region" aria-label="Queue status">
          <table>
            <thead><tr><th>Queue</th><th>Worker</th><th>Status</th><th>Waiting</th><th>Running</th>
              <th>Succeeded</th><th>Failed</th><th>Control</th></tr></thead>
            <tbody>{queues.map(q => (
              <tr key={q.name}>
                <th scope="row">{q.name}</th>
                <td>{q.worker ?? "—"}</td>
                <td><span className={q.worker && !q.paused ? "enabled" : "disabled"}>
                  {!q.worker ? "No response" : q.paused ? "Paused" : "Active"}
                </span></td>
                <td>{q.waiting}</td><td>{q.running}</td><td>{q.succeeded}</td><td>{q.failed}</td>
                <td>{q.worker ? <Consumption key={String(q.paused)} queue={q.name} paused={q.paused} /> : "—"}</td>
              </tr>
            ))}</tbody>
          </table>
        </div>
      </article>
      <JobHistory jobs={jobs} />
      <article>
        <h2>Recent failures</h2>
        {failures.length === 0 ? <p>No task failures recorded.</p> : (
          <>
            <small>Latest 50 attempts. Only unresolved indexing and analytics jobs can be retried within 24 hours.</small>
            <div className="admin-table" tabIndex={0} role="region" aria-label="Recent failures">
              <table>
                <thead><tr><th>Time (UTC)</th><th>Task</th><th>Error</th><th>Attempt</th><th>Action</th></tr></thead>
                <tbody>{failures.map(f => (
                  <tr key={f.id}>
                    <td><time dateTime={f.occurred_at}>{new Date(f.occurred_at).toISOString().slice(0, 19).replace("T", " ")}</time></td>
                    <th scope="row">{f.task}</th><td>{f.error}</td><td title={f.id}>{f.id.slice(0, 8)}</td>
                    <td><Retry id={f.id} eligible={f.retryable} /></td>
                  </tr>
                ))}</tbody>
              </table>
            </div>
          </>
        )}
      </article>
    </>
  );
}
