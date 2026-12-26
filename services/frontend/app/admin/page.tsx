import { CreditPolicy, Grant, ModelToggle, type Policy } from "./credit-controls";
import { Activity, ChartColumn, ExternalLink, LayoutDashboard, ListChecks, Server, Users, Wallet } from "lucide-react";
import { redirect } from "next/navigation";
import { request, workspaceRole } from "../request";
import { Queues } from "./queues";
import { Header } from "../shell";

const sections = [
  { view: "overview", label: "Overview", icon: LayoutDashboard },
  { view: "users", label: "Users", icon: Users },
  { view: "credits", label: "Credits", icon: Wallet },
  { view: "models", label: "Models", icon: Server },
  { view: "queues", label: "Queues", icon: ListChecks },
  { view: "logs", label: "Activity logs", icon: Activity },
];
const grafana = process.env.GRAFANA_URL || "http://127.0.0.1:3001";
const pageSize = 25;

type Directory = {
  total: number;
  users: { id: string; username: string; email: string | null; enabled: boolean }[];
};
type EventRow = {
  occurred_at: string;
  event_type: string;
  actor: string | null;
  category: string | null;
};

async function directory(offset: number, limit: number): Promise<Directory | null> {
  const response = await request(`/admin/users?offset=${offset}&limit=${limit}`);
  return response.ok ? response.json() : null;
}

async function models(): Promise<Record<string, boolean>> {
  return (await request("/admin/models")).json();
}

async function Logs({ limit }: { limit: number }) {
  const events: EventRow[] = await (await request(`/admin/logs?limit=${limit}`)).json();
  return (
    <article>
      <div className="row">
        <h2>Recent activity</h2>
        {limit === 5 ? <a href="/admin?view=logs">View logs</a> : <small>Latest {limit} events</small>}
      </div>
      {events.length === 0 ? <p>No events recorded yet.</p> : (
        <div className="admin-table" tabIndex={0} role="region" aria-label="Recent activity">
          <table aria-label="Application events">
            <thead><tr><th>Time (UTC)</th><th>Event</th><th>Category</th><th>Actor ID</th></tr></thead>
            <tbody>{events.map((event, index) => (
              <tr key={index}>
                <td><time dateTime={event.occurred_at}>
                  {new Date(event.occurred_at).toISOString().slice(0, 19).replace("T", " ")}
                </time></td>
                <td>{event.event_type}</td><td>{event.category || "—"}</td><td>{event.actor || "—"}</td>
              </tr>
            ))}</tbody>
          </table>
        </div>
      )}
    </article>
  );
}

async function Overview() {
  const [accounts, settings, response] = await Promise.all([
    directory(0, 0), models(), request("/admin/analytics"),
  ]);
  const counts: Record<string, number> = await response.json();
  const activity = Object.entries(counts).sort((a, b) => b[1] - a[1]);
  const total = activity.reduce((sum, [, count]) => sum + count, 0);
  return (
    <>
      <div className="admin-metrics">
        <a href="/admin?view=users"><span><Users /> Total users</span>
          <strong>{accounts?.total.toLocaleString("en-US") ?? "Unavailable"}</strong></a>
        <a href="/admin?view=logs"><span><Activity /> Recorded events</span>
          <strong>{total.toLocaleString("en-US")}</strong></a>
        <a href="/admin?view=models"><span><Server /> Enabled models</span>
          <strong>{Object.values(settings).filter(Boolean).length}</strong></a>
      </div>
      <article>
        <div className="row"><h2>Events by type</h2><small>All time</small></div>
        {activity.length === 0 && <p>No events recorded yet.</p>}
        {activity.map(([type, count]) => (
          <div className="admin-bar" key={type}>
            <span>{type}</span>
            <div aria-hidden="true"><div style={{ width: (100 * count / total) + "%" }} /></div>
            <b>{count.toLocaleString("en-US")}</b>
          </div>
        ))}
      </article>
      <Logs limit={5} />
    </>
  );
}

function Status({ enabled }: { enabled: boolean }) {
  return <span className={enabled ? "enabled" : "disabled"}>{enabled ? "Enabled" : "Disabled"}</span>;
}

async function UserList({ page }: { page: number }) {
  const offset = (page - 1) * pageSize;
  const data = await directory(offset, pageSize);
  if (!data) return <p role="alert">User directory unavailable. Try refreshing the page.</p>;
  return (
    <article>
      <h2>All users ({data.total})</h2>
      {data.users.length === 0 ? <p>No users on this page.</p> : (
        <div className="admin-table" tabIndex={0} role="region" aria-label="User directory">
          <table aria-label="Users">
            <thead><tr><th>Username</th><th>Email</th><th>Status</th><th>User ID</th><th>Credits</th></tr></thead>
            <tbody>{data.users.map(user => (
              <tr key={user.id}>
                <th scope="row">{user.username}</th><td>{user.email || "—"}</td>
                <td><Status enabled={user.enabled} /></td><td>{user.id}</td><td><Grant id={user.id} name={user.username} /></td>
              </tr>
            ))}</tbody>
          </table>
        </div>
      )}
      <nav className="row" aria-label="User pages">
        {page > 1 && <a href={`/admin?view=users&page=${page - 1}`}>Previous</a>}
        <small>Page {page}</small>
        {offset + pageSize < data.total && <a href={`/admin?view=users&page=${page + 1}`}>Next</a>}
      </nav>
    </article>
  );
}

async function ModelList() {
  const policy: Policy = await (await request("/admin/credits")).json();
  const supported = Object.values(policy.models).flat();
  const rows = Object.entries<boolean>({ ...Object.fromEntries(supported.map(m => [m, false])), ...await models() }).sort(([a], [b]) => a.localeCompare(b));
  return (
    <article>
      <h2>Platform model settings</h2>
      <p>Platform credits require a priced model in the current catalog, a platform key and an active <a href="/admin?view=credits">credit policy</a>.</p>
      {rows.length === 0 ? <p>No platform model settings configured.</p> : (
        <div className="admin-table" tabIndex={0} role="region" aria-label="Platform models"><table aria-label="Platform model settings">
          <thead><tr><th>Model</th><th>Status</th><th>Action</th></tr></thead>
          <tbody>{rows.map(([name, enabled]) => (
            <tr key={name}><th scope="row">{name}</th><td><Status enabled={enabled} /></td><td>{supported.includes(name) ? <ModelToggle model={name} enabled={enabled} /> : "Unpriced"}</td></tr>
          ))}</tbody>
        </table></div>
      )}
    </article>
  );
}

export default async function Admin({ searchParams }: PageProps<"/admin">) {
  const role = await workspaceRole();
  if (!role) redirect("/");
  if (role !== "admin") redirect("/prompts");
  const { view, page } = await searchParams;
  const current = sections.find(section => section.view === view) ?? sections[0];
  const number = Number(page);
  const validPage = Number.isInteger(number) && number > 0 && (number - 1) * pageSize <= 2147483647;
  return (
    <>
      <Header />
      <div className="studio admin">
        <aside>
          <h2>Admin panel</h2>
          <nav aria-label="Administration">
            {sections.map(({ view, label, icon: Icon }) => (
              <a key={view} href={view === "overview" ? "/admin" : "/admin?view=" + view}
                aria-current={current.view === view ? "page" : undefined}><Icon />{label}</a>
            ))}
            <a href={grafana} target="_blank" rel="noopener noreferrer"><ChartColumn />Grafana<ExternalLink /></a>
          </nav>
        </aside>
        <main className="workspace">
          <h1>{current.label}</h1>
          {current.view === "overview" && <Overview />}
          {current.view === "users" && <UserList page={validPage ? number : 1} />}
          {current.view === "credits" && <CreditPolicy policy={await (await request("/admin/credits")).json()} />}
          {current.view === "models" && <ModelList />}
          {current.view === "queues" && <Queues />}
          {current.view === "logs" && <Logs limit={100} />}
        </main>
      </div>
    </>
  );
}
