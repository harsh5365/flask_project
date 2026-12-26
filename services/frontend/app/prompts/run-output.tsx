import { useState } from "react";
import type { Run } from "./run-types";

export default function RunOutput({ run }: { run: Run }) {
  const [show, setShow] = useState(false);
  const { output } = run;
  if (!output) return null;

  const opening = /^\s*<think>/.exec(output);
  const end = output.indexOf("</think>");
  // Some saved Ollama responses have only a closing marker.
  const legacy = run.settings.provider === "ollama" && end >= 0 && !output.includes("<think>");
  if (!opening && !legacy) return <pre>{output}</pre>;

  const thought = output.slice(opening?.[0].length ?? 0, end < 0 ? undefined : end);
  const answer = end < 0 ? "" : output.slice(end + "</think>".length);
  const thinking = end < 0 && !run.finished_at;
  return <>
    {legacy && !thought.trim() && <small>No thinking text was saved before the closing tag.</small>}
    {(thought.trim() || thinking) && <div className="run-thinking">
      <button type="button" aria-expanded={show} onClick={() => setShow(!show)}>
        {show ? "Hide thinking" : "Show thinking"}{thinking && "…"}
      </button>
      {show && <>
        {legacy && <small>Opening tag missing. Showing the saved text before &lt;/think&gt;.</small>}
        <pre>{thought}</pre>
      </>}
    </div>}
    {answer.trim() ? <pre>{answer}</pre> : run.status === "completed" && (
      <p>No final answer received. Check the output token limit.</p>
    )}
  </>;
}
