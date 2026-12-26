import { useLayoutEffect, useRef, useState } from "react";
import { FileText, X } from "lucide-react";
import type { Message } from "./types";

export const messageLimit = 12000;
const compact = (text: string) => text.length >= 1000 || text.split("\n", 21).length > 20;
export const lengthOf = (text: string) => Array.from(text).length;

// Even positions are typing areas. Odd positions are collapsed text between them.
export function initialParts(text: string) {
  return compact(text) ? ["", text, ""] : [text];
}

export function MessageField({ index, role, parts, total, change }: {
  index: number;
  role: Message["role"];
  parts: string[];
  total: number;
  change: (next: string[]) => void;
}) {
  const [error, warn] = useState("");
  const fields = useRef<(HTMLTextAreaElement | null)[]>([]);
  const focus = useRef<{ at: number; start: number; end: number } | null>(null);

  useLayoutEffect(() => {
    if (!focus.current) return;
    const { at, start, end } = focus.current;
    const area = fields.current[at];
    area?.focus();
    area?.setSelectionRange(start, end);
    focus.current = null;
  }, [parts]);

  function unfold(i: number, remove: boolean) {
    const start = parts[i - 1].length;
    const text = remove ? "" : parts[i];
    focus.current = { at: i - 1, start, end: start + text.length };
    warn("");
    change(parts.toSpliced(i - 1, 3, parts[i - 1] + text + parts[i + 1]));
  }

  return <>
    {parts.length > 1 && <input type="hidden" name="content" value={parts.join("")} />}
    {parts.map((text, i) => i % 2 ? (
      <div className="paste-card" key={i}>
        <FileText />
        <span>Text block <small>{lengthOf(text).toLocaleString("en-US")} characters</small></span>
        <button type="button" onClick={() => unfold(i, false)}>Edit</button>
        <button type="button" className="quiet" aria-label="Remove text block"
          onClick={() => { if (confirm("Remove this text block?")) unfold(i, true); }}><X /></button>
      </div>
    ) : (
      <textarea key={i} ref={el => { fields.current[i] = el; }}
        aria-label={i ? `Continue message ${index + 1} after block ${i / 2}` : `Content ${index + 1}`}
        rows={parts.length === 1 ? 3 : Math.min(3, text.split("\n").length)}
        name={parts.length === 1 ? "content" : undefined}
        required={parts.length === 1}
        placeholder={parts.length > 1 ? (i ? "Continue typing…" : "Add instructions…") : {
          system: "Describe the assistant’s role and instructions…",
          user: "Write a request, e.g. Translate {{text}} into {{language}}",
          assistant: "Add an example response…",
        }[role]}
        value={text}
        onChange={event => {
          warn("");
          change(parts.with(i, event.currentTarget.value));
        }}
        onPaste={event => {
          const raw = event.clipboardData.getData("text/plain");
          const { selectionStart: start, selectionEnd: end } = event.currentTarget;
          const remaining = messageLimit - total + lengthOf(text.slice(start, end));
          const pasted = raw.length > messageLimit * 2 ? raw : raw.replace(/\r\n?/g, "\n");
          if (pasted.length > messageLimit * 2 || lengthOf(pasted) > remaining) {
            event.preventDefault();
            warn(`Paste exceeds the prompt limit. You can insert ${Math.max(0, remaining).toLocaleString("en-US")} more characters here.`);
          } else if (compact(pasted)) {
            event.preventDefault();
            warn("");
            focus.current = { at: i + 2, start: 0, end: 0 };
            change(parts.toSpliced(i, 1, text.slice(0, start), pasted, text.slice(end)));
          }
        }}
      />
    ))}
    {error && <p role="alert">{error}</p>}
  </>;
}

export function PreviewText({ text }: { text: string }) {
  const [open, toggle] = useState(false);
  if (!compact(text)) return <pre>{text}</pre>;
  return <div className="compact-preview">
    <button type="button" aria-expanded={open} onClick={() => toggle(!open)}>
      <FileText /> {open ? "Hide text" : "Show full text"} · {lengthOf(text).toLocaleString("en-US")} characters
    </button>
    {open && <pre>{text}</pre>}
  </div>;
}
