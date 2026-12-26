"use client";

import { useState } from "react";

export type Job = {
  id: string;
  name: string;
  worker: string;
  state: string;
  updated: number;
  runtime: number | null;
};

export function JobHistory({ jobs }: { jobs: Job[] | null }) {
  const [query, setQuery] = useState("");
  const [state, setState] = useState("");
  const [limit, setLimit] = useState(10);
  if (!jobs) return <article><h2>Recent jobs</h2><p role="status">Flower is unavailable.</p></article>;
  const matches = jobs.filter(job => (!state || job.state === state) &&
    [job.id, job.name, job.worker].some(field => field.toLowerCase().includes(query.trim().toLowerCase())));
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
      </div>
      {matches.length === 0 ? <p>{jobs.length ? "No matching jobs." : "Waiting for task events."}</p> : (
        <div className="admin-table" tabIndex={0} role="region" aria-label="Recent jobs">
          <table>
            <thead><tr><th>Updated (UTC)</th><th>Task</th><th>Worker</th><th>State</th><th>Runtime</th><th>Attempt</th></tr></thead>
            <tbody>{matches.slice(0, limit).map(job => (
              <tr key={job.id}>
                <td><time dateTime={new Date(job.updated).toISOString()}>{new Date(job.updated).toISOString().slice(0, 19).replace("T", " ")}</time></td>
                <th scope="row">{job.name}</th><td>{job.worker}</td>
                <td><span className={job.state === "SUCCESS" ? "enabled" : job.state === "FAILURE" ? "job-error" : "disabled"}>{job.state}</span></td>
                <td>{job.runtime == null ? "—" : job.runtime < 1 ? Math.round(job.runtime * 1000) + " ms" : job.runtime.toFixed(2) + " s"}</td>
                <td title={job.id}>{job.id.slice(0, 8)}</td>
              </tr>
            ))}</tbody>
          </table>
          {matches.length > limit && <button onClick={() => setLimit(limit + 20)}>Show more jobs</button>}
        </div>
      )}
    </article>
  );
}
