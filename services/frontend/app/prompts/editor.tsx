"use client";

import { useActionState, useState, useEffect, useMemo, useRef } from "react";
import {
  ArrowDown,
  ArrowUp,
  Braces,
  Check,
  Copy,
  Eye,
  Globe2,
  History,
  LockKeyhole,
  Plus,
  Save,
  Trash2,
} from "lucide-react";
import { initialParts, lengthOf, messageLimit, MessageField, PreviewText } from "./message-field";
import PromptAccess from "./prompt-access";
import { restore, save } from "./actions";
import type { Options } from "./run-types";
import type { LibraryState, Message, Prompt } from "./types";

const variable = /\{\{\s*([A-Za-z_][A-Za-z_0-9]*)\s*\}\}/g;

function lines(prompt: Prompt) {
  return [
    prompt.title,
    prompt.tags.join(", "),
    ...prompt.messages.map((m) => m.role + " · " + m.content),
  ];
}

export default function Editor({ history, state, collections, options }: {
  history: Prompt[];
  state: LibraryState | null;
  collections: string[];
  options: Options;
}) {
  const editable = state?.owned ?? true;
  const latest = history[0];
  const source = history.at(-1)?.note?.match(/^Forked from ([a-f0-9-]{36}) v(\d+)$/);
  const [title, setTitle] = useState(latest?.title ?? "");
  const [tags, setTags] = useState(latest?.tags.join(", ") ?? "");
  const [note, setNote] = useState("");
  const [shared, setShared] = useState(latest?.public ?? false);
  const [selected, select] = useState(0);
  const snapshot = history[selected];
  const [draft, update] = useState(() => {
    const initial: Message[] = latest?.messages ?? [
      { role: "system", content: "" },
      { role: "user", content: "" },
    ];
    return initial.map((m, id) => ({ id, role: m.role, parts: initialParts(m.content) }));
  });
  const nextId = useRef(draft.length);
  const [values, setValues] = useState<Record<string, string>>({});
  const [error, action, pending] = useActionState(save.bind(null, latest?.id ?? null), "");
  const editing = editable && selected === 0;
  const current = useMemo(() => draft.map(m => ({
    role: m.role, content: m.parts.join(""),
  })), [draft]);
  const messages = editing ? current : snapshot.messages;
  const names = useMemo(() => [
    ...new Set(messages.flatMap((m) => Array.from(m.content.matchAll(variable), (match) => match[1]))),
  ], [messages]);
  const [visibleNames, showNames] = useState(20);
  const count = useMemo(() => lengthOf(current.map(m => m.content).join("\n")), [current]);
  const before = snapshot && lines(snapshot);
  const after = latest && lines(latest);

  function move(index: number, offset: number) {
    const next = [...draft];
    next.splice(index + offset, 0, ...next.splice(index, 1));
    update(next);
  }

  const [dirty, setDirty] = useState(false);
  const [variableError, setVariableError] = useState("");
  const [copyStatus, setCopyStatus] = useState("");
  useEffect(() => {
    if (!dirty || pending) return;
    function warn(event: BeforeUnloadEvent) {
      event.preventDefault();
      event.returnValue = true;
    }
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [dirty, pending]);

  const rendered = useMemo(() => {
    // A template can repeat a variable hundreds of times. Bound expansion before joining.
    let remaining = messageLimit;
    const result = messages.map(m => ({
      ...m,
      content: m.content.replace(variable, (token, name: string) => {
        if (!Object.hasOwn(values, name)) return token;
        if (remaining < 0) return "";
        remaining -= lengthOf(values[name]);
        return remaining < 0 ? "" : values[name];
      }),
    }));
    return remaining < 0 || lengthOf(result.map(m => m.content).join("\n")) > messageLimit
      ? null : result;
  }, [messages, values]);
  async function copy() {
    if (!rendered) return;
    try {
      await navigator.clipboard.writeText(rendered.map((m) => m.role + "\n" + m.content).join("\n\n"));
      setCopyStatus("Copied");
    } catch {
      setCopyStatus("Copy unavailable. Select and copy the preview text.");
    }
    setTimeout(() => setCopyStatus(""), 3000);
  }

  return (
    <section className="workspace">
      <div className="toolbar">
        <h1>{latest ? latest.title : "New prompt"}</h1>
        {latest && (
          <label className="history">
            <History />
            <select
              aria-label="Version history"
              value={selected}
              onChange={(e) => select(Number(e.target.value))}
            >
              {history.map((p, i) => (
                <option key={p.version} value={i}>
                  v{p.version} {i === 0 && "· Current"} {p.note && "· " + p.note}
                </option>
              ))}
            </select>
          </label>
        )}
        {editing && (
          <button form="draft" className="primary" disabled={pending || count > messageLimit}>
            <Save />
            {pending ? "Saving…" : latest ? "Save version" : "Save prompt"}
          </button>
        )}
      </div>
      {source && (
        <p className="fork-source">
          Forked from <a href={`/prompts?id=${source[1]}`}>the original prompt</a> at version {source[2]}.
        </p>
      )}
      {error && <p role="alert">{error}</p>}
      <nav className="jump" aria-label="Prompt sections">
        <a href="#messages">Messages</a>
        <a href="#preview">
          {editable ? "Variables & preview" : "Run prompt"} <ArrowDown />
        </a>
      </nav>
      <div className={editable ? "columns" : "columns reader"}>
        <div id="messages">
          {selected > 0 && (
            <article className="changes">
              <h2>
                Changes from v{snapshot.version} to v{latest.version}
              </h2>
              {Array.from(
                { length: Math.max(before.length, after.length) },
                (_, i) =>
                  before[i] !== after[i] && (
                    <div key={i}>
                      {before[i] !== undefined && <del>− {before[i]}</del>}
                      {after[i] !== undefined && <ins>+ {after[i]}</ins>}
                    </div>
                  ),
              )}
              {JSON.stringify(before) === JSON.stringify(after) && <p>Same title, tags and messages.</p>}
              {editable && (
                <form
                  action={restore.bind(null, latest.id, snapshot.version)}
                  onSubmit={(e) => {
                    if (!confirm("Restore as a new version? Unsaved edits will be lost."))
                      e.preventDefault();
                    else setDirty(false);
                  }}
                >
                  <button className="primary">
                    <History />
                    Restore v{snapshot.version}
                  </button>
                </form>
              )}
            </article>
          )}
          {!editing && (
            <article>
              <h2>{snapshot.title}</h2>
              <p>{snapshot.tags.join(", ")}</p>
              {messages.map((m, i) => (
                <div key={i}>
                  <strong className={m.role}>{m.role}</strong>
                  <PreviewText text={m.content} />
                </div>
              ))}
            </article>
          )}
          <form id="draft" action={action} hidden={!editing} onChange={() => setDirty(true)}>
            <label>
              Prompt title
              <input
                name="title"
                placeholder="e.g. Translation assistant"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                required
                maxLength={200}
                pattern=".*\S.*"
              />
            </label>
            <div className="row">
              <h2>Messages</h2>
              <small>{current.some(m => m.content) ? count.toLocaleString("en-US") : 0} / 12,000</small>
            </div>
            {count > messageLimit && <p role="alert">Shorten the messages to 12,000 characters before saving.</p>}
            {draft.map((message, i) => (
              <fieldset key={message.id} aria-label={`Message ${i + 1}`}>
                <div className="tools">
                  <select
                    className={message.role}
                    name="role"
                    aria-label={`Role ${i + 1}`}
                    value={message.role}
                    onChange={(e) =>
                      update(
                        draft.map((m, j) =>
                          i === j ? { ...m, role: e.target.value as Message["role"] } : m,
                        ),
                      )
                    }
                  >
                    <option value="system">System</option>
                    <option value="user">User</option>
                    <option value="assistant">Assistant</option>
                  </select>
                  <button
                    type="button"
                    disabled={!i}
                    title="Move up"
                    aria-label={`Move message ${i + 1} up`}
                    onClick={() => {
                      move(i, -1);
                      setDirty(true);
                    }}
                  >
                    <ArrowUp />
                  </button>
                  <button
                    type="button"
                    disabled={i === draft.length - 1}
                    title="Move down"
                    aria-label={`Move message ${i + 1} down`}
                    onClick={() => {
                      move(i, 1);
                      setDirty(true);
                    }}
                  >
                    <ArrowDown />
                  </button>
                  <button
                    type="button"
                    disabled={draft.length === 1}
                    title="Remove"
                    aria-label={`Remove message ${i + 1}`}
                    onClick={() => {
                      if (!current[i].content || confirm("Remove this message?")) {
                        update(draft.filter((_, j) => j !== i));
                        setDirty(true);
                      }
                    }}
                  >
                    <Trash2 />
                  </button>
                </div>
                <MessageField index={i} role={message.role} parts={message.parts} total={count}
                  change={parts => {
                    update(draft.with(i, { ...message, parts }));
                    setDirty(true);
                  }}
                />
              </fieldset>
            ))}
            <button
              className="add"
              type="button"
              disabled={draft.length >= 50}
              onClick={() => {
                update([...draft, { id: nextId.current++, role: "user", parts: [""] }]);
                setDirty(true);
              }}
            >
              <Plus />
              Add message
            </button>
            <label>
              Tags
              <input
                name="tags"
                placeholder="Separate tags with commas"
                value={tags}
                onChange={(e) => setTags(e.target.value)}
              />
            </label>
            <label>
              Change note <small>Optional</small>
              <input
                name="note"
                placeholder="What changed?"
                value={note}
                onChange={(e) => setNote(e.target.value)}
                maxLength={500}
              />
            </label>
            <label className="share">
              {shared ? <Globe2 /> : <LockKeyhole />}
              <span>
                {shared ? "Public" : "Private"}
                <small>
                  {shared
                    ? "Signed-in users can read, run and fork every version."
                    : "Only you can access this prompt."}
                </small>
              </span>
              <input
                type="checkbox"
                role="switch"
                aria-label="Make all versions public to signed-in users"
                name="public"
                checked={shared}
                onChange={(e) => setShared(e.target.checked)}
              />
            </label>
          </form>
        </div>
        <div className="preview" id="preview">
          {(editing || names.length > 0) && <article>
            <h2>
              <Braces />
              Variables
            </h2>
            {!names.length && (
              <p>
                Use <code>{"{{name}}"}</code> in a message to try different values here.
              </p>
            )}
            {names.slice(0, visibleNames).map((name) => (
              <label key={name}>
                {name}
                <input
                  placeholder="Enter a value to run"
                  onPaste={e => {
                    const raw = e.clipboardData.getData("text/plain");
                    if (raw.length > messageLimit * 2 || lengthOf(raw) > messageLimit) {
                      e.preventDefault();
                      setVariableError("Variable exceeds the 12,000 character limit. Nothing was pasted.");
                    }
                  }}
                  value={Object.hasOwn(values, name) ? values[name] : ""}
                  onChange={(e) => {
                    setVariableError("");
                    setValues({ ...values, [name]: e.target.value });
                  }}
                />
              </label>
            ))}
            {variableError && <p role="alert">{variableError}</p>}
            {names.length > visibleNames && <button className="secondary"
              onClick={() => showNames(n => n + 20)}>Show more variables ({names.length - visibleNames} left)</button>}
          </article>}
          {snapshot && state && (
            <PromptAccess
              options={options}
              key={snapshot.version}
              prompt={snapshot}
              state={state}
              collections={collections}
              values={Object.fromEntries(names.map((name) => [name, values[name] ?? ""]))}
              dirty={dirty}
            />
          )}
          <article>
            <div className="row">
              <h2>
                <Eye />
                Template preview
              </h2>
              <button
                className="quiet"
                title={copyStatus || "Copy preview"}
                aria-label={copyStatus || "Copy preview"}
                disabled={!rendered?.some((m) => m.content)}
                onClick={copy}
              >
                {copyStatus === "Copied" ? <Check /> : <Copy />}
              </button>
            </div>
            <small role="status">{copyStatus}</small>
            {!rendered ? <p role="alert">Shorten the messages or variable values to preview up to 12,000 characters.</p> : rendered.some((m) => m.content) ? (
              rendered.map(
                (m, i) =>
                  m.content && (
                    <div key={i}>
                      <strong className={m.role}>{m.role}</strong>
                      <PreviewText text={m.content} />
                    </div>
                  ),
              )
            ) : (
              <div className="empty">
                <Eye />
                <strong>Nothing to preview yet</strong>Start typing a message to see it here.
              </div>
            )}
          </article>
          <a className="jump" href="#messages">
            <ArrowUp />
            Back to messages
          </a>
        </div>
      </div>
    </section>
  );
}
