"use client";

import { Fragment, useState } from "react";

export type Job = {
  id: string;
  name: string;
  worker: string;
  state: string;
  updated: number;
  received: number | null;
  started: number | null;
  retries: number;
  runtime: number | null;
};

export function JobHistory({ jobs }: { jobs: Job[] | null }) {
  const [query, setQuery] = useState("");
  const [state, setState] = useState("");
  const [limit, setLimit] = useState(10);
  const [detail, setDetail] = useState("");
  const [hidePeriodic, setHidePeriodic] = useState(false);
  const [sort, setSort] = useState("recent");
  if (!jobs) return <article><h2>Recent jobs</h2><p role="status">Flower is unavailable.</p></article>;
  const matches = jobs.filter(job => (!state || job.state === state) &&
    (!hidePeriodic || !["maintenance.runs", "maintenance.relay", "analytics.refresh"].includes(job.name)) &&
    [job.id, job.name, job.worker].some(field => field.toLowerCase().includes(query.trim().toLowerCase())));
  if (sort === "slow") matches.sort((a, b) => (b.runtime ?? -1) - (a.runtime ?? -1));
  if (sort === "oldest") matches.reverse();
  const states = new Set(jobs.map(job => job.state));
  if (state) states.add(state);
  return (
    <article>
      <div className="row"><h2>Recent jobs</h2><small>Flower · Latest {jobs.length} attempts</small></div>
      <div className="row job-filters">
        <input type="search" aria-label="Search jobs" placeholder="Search by task, worker or ID"
          value={query} onChange={e => { setQuery(e.target.value); setLimit(10); }} />
        <select aria-label="Job state" value={state} onChange={e => { setState(e.target.value); setLimit(10); }}>
          <option value="">All states</option>
          {[...states].sort().map(value => <option key={value}>{value}</option>)}
        </select>
        <select aria-label="Sort jobs" value={sort} onChange={e => setSort(e.target.value)}>
          <option value="recent">Newest first</option>
          <option value="oldest">Oldest first</option>
          <option value="slow">Longest runtime</option>
        </select>
        <label><input type="checkbox" checked={hidePeriodic} onChange={e => setHidePeriodic(e.target.checked)} />Hide scheduled tasks</label>
      </div>
      {matches.length === 0 ? <p>{jobs.length ? "No matching jobs." : "Waiting for task events."}</p> : (
        <div className="admin-table" tabIndex={0} role="region" aria-label="Recent jobs">
          <table>
            <thead><tr><th>Updated (UTC)</th><th>Task</th><th>Worker</th><th>State</th><th>Runtime</th><th>Attempt</th></tr></thead>
            <tbody>{matches.slice(0, limit).map(job => (
              <Fragment key={job.id}>
              <tr>
                <td><time dateTime={new Date(job.updated).toISOString()}>{new Date(job.updated).toISOString().slice(0, 19).replace("T", " ")}</time></td>
                <th scope="row">{job.name}</th><td>{job.worker}</td>
                <td><span className={job.state === "SUCCESS" ? "enabled" : job.state === "FAILURE" ? "job-error" : "disabled"}>{job.state}</span></td>
                <td>{job.runtime == null ? "—" : job.runtime < 1 ? Math.round(job.runtime * 1000) + " ms" : job.runtime.toFixed(2) + " s"}</td>
                <td><button aria-expanded={detail === job.id} aria-label={"Details for " + job.id}
                  onClick={() => setDetail(detail === job.id ? "" : job.id)}>{job.id.slice(0, 8)} {detail === job.id ? "−" : "+"}</button></td>
              </tr>
              {detail === job.id && <tr><td colSpan={6}>
                <div className="job-details">
                  <code>{job.id}</code>
                  <span>Received (UTC) · {job.received ? new Date(job.received).toISOString() : "—"}</span>
                  <span>Started (UTC) · {job.started ? new Date(job.started).toISOString() : "—"}</span>
                  <span>Celery retries · {job.retries}</span>
                </div>
              </td></tr>}
              </Fragment>
            ))}</tbody>
          </table>
          {matches.length > limit && <button onClick={() => setLimit(limit + 20)}>Show more jobs</button>}
        </div>
      )}
    </article>
  );
}
