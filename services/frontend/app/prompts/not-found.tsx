export default function NotFound() {
  return (
    <main className="panel">
      <h1>Prompt unavailable</h1>
      <p>The link may be incorrect or the prompt may be private.</p>
      <a className="primary" href="/prompts">
        My prompts
      </a>
    </main>
  );
}
