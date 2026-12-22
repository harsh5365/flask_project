"use client";

import { useActionState, useState } from "react";
import { restore, save } from "./actions";
import type { Message, Prompt } from "./types";

const variable = /\{\{\s*([A-Za-z_][A-Za-z_0-9]*)\s*\}\}/g;

function lines(prompt: Prompt) {
  return [prompt.title, prompt.tags.join(", "), ...prompt.messages.map(m => m.role + " · " + m.content)];
}

export default function Editor({ history, editable }: { history: Prompt[]; editable: boolean }) {
  const latest = history[0];
  const [title, setTitle] = useState(latest?.title ?? "");
  const [tags, setTags] = useState(latest?.tags.join(", ") ?? "");
  const [note, setNote] = useState("");
  const [shared, setShared] = useState(latest?.public ?? false);
  const [selected, select] = useState(0);
  const snapshot = history[selected];
  const [draft, update] = useState<Message[]>(latest?.messages ?? [
    { role: "system", content: "" }, { role: "user", content: "" },
  ]);
  const [values, setValues] = useState<Record<string, string>>({});
  const [error, action, pending] = useActionState(save.bind(null, latest?.id ?? null), "");
  const editing = editable && selected === 0;
  const messages = editing ? draft : snapshot.messages;
  const names = [...new Set(messages.flatMap(m => Array.from(m.content.matchAll(variable), match => match[1])))];
  const before = snapshot && lines(snapshot);
  const after = latest && lines(latest);

  function move(index: number, offset: number) {
    const next = [...draft];
    next.splice(index + offset, 0, ...next.splice(index, 1));
    update(next);
  }

  return (
    <section>
      <h2>{latest ? latest.title : "New prompt"}</h2>
      {latest && <label>Version history
        <select value={selected} onChange={e => select(Number(e.target.value))}>
          {history.map((p, i) => <option key={p.version} value={i}>
            v{p.version} {i === 0 && "· Current"} {p.note && "· " + p.note}
          </option>)}
        </select>
      </label>}
      {selected > 0 && <article>
        <h3>Changes from v{snapshot.version} to v{latest.version}</h3>
        {Array.from({ length: Math.max(before.length, after.length) }, (_, i) =>
          before[i] !== after[i] && <div key={i}>
            {before[i] !== undefined && <del>− {before[i]}</del>}
            {after[i] !== undefined && <ins>+ {after[i]}</ins>}
          </div>)}
        {JSON.stringify(before) === JSON.stringify(after) && <p>Same title, tags and messages.</p>}
        {editable && <form action={restore.bind(null, latest.id, snapshot.version)}>
          <button>Restore v{snapshot.version} as a new version</button>
        </form>}
      </article>}
      {!editing && <p>{snapshot.title} · {snapshot.tags.join(", ")}</p>}
      <form action={action} hidden={!editing}>
        <label>Title<input name="title" value={title} onChange={e => setTitle(e.target.value)} required maxLength={200} /></label>
        <p>Use double braces for variables, such as <code>{"{{language}}"}</code>.</p>
        {draft.map((message, i) => <fieldset key={i}>
          <legend>Message {i + 1}</legend>
          <div className="tools">
            <select name="role" aria-label={`Role ${i + 1}`} value={message.role}
              onChange={e => update(draft.map((m, j) => i === j ? { ...m, role: e.target.value as Message["role"] } : m))}>
              <option value="system">System</option><option value="user">User</option>
              <option value="assistant">Assistant</option>
            </select>
            <button type="button" disabled={!i} onClick={() => move(i, -1)}>Move up</button>
            <button type="button" disabled={i === draft.length - 1} onClick={() => move(i, 1)}>Move down</button>
            <button type="button" disabled={draft.length === 1}
              onClick={() => update(draft.filter((_, j) => j !== i))}>Remove</button>
          </div>
          <textarea name="content" aria-label={`Content ${i + 1}`} rows={4} required maxLength={12000}
            value={message.content} onChange={e => update(draft.map((m, j) => i === j ? { ...m, content: e.target.value } : m))} />
        </fieldset>)}
        <button type="button" disabled={draft.length >= 50}
          onClick={() => update([...draft, { role: "user", content: "" }])}>+ Add message</button>
        <label>Tags, separated by commas<input name="tags" value={tags} onChange={e => setTags(e.target.value)} /></label>
        <label>Change note (optional)<input name="note" value={note} onChange={e => setNote(e.target.value)} maxLength={500} /></label>
        <label><input type="checkbox" name="public" checked={shared} onChange={e => setShared(e.target.checked)} />
          Share all versions with signed-in users</label>
        {error && <p role="alert">{error}</p>}
        <button disabled={pending}>{pending ? "Saving…" : latest ? "Save new version" : "Create prompt"}</button>
      </form>
      <article>
        <h3>Template preview</h3>
        {names.map(name => <label key={name}>{name}
          <input value={Object.hasOwn(values, name) ? values[name] : ""}
            onChange={e => setValues({ ...values, [name]: e.target.value })} />
        </label>)}
        {messages.map((m, i) => <div key={i}><strong>{m.role}</strong>
          <pre>{m.content.replace(variable, (token, name) => Object.hasOwn(values, name) ? values[name] : token)}</pre>
        </div>)}
      </article>
    </section>
  );
}
