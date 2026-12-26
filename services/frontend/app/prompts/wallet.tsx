import { request } from "../request";

const labels = {
  signup: "Welcome credits", grant: "Admin grant",
  reservation: "Run reservation", settlement: "Unused credits returned",
};
type Wallet = {
  balance: string; reserved: string; more: boolean;
  entries: { time: string; kind: keyof typeof labels; amount: string; reference: string | null }[];
};

function amount(value: string) {
  return value.includes(".") ? value.replace(/0+$/, "").replace(/\.$/, "") : value;
}

export default async function WalletView({ offset }: { offset: number }) {
  const wallet: Wallet = await (await request("/credits?offset=" + offset)).json();
  return <section className="workspace run-defaults">
    <h1>Credits</h1>
    <div className="wallet-summary">
      <div>Available credits<strong>{amount(wallet.balance)}</strong></div>
      <div>Reserved for runs<strong>{amount(wallet.reserved)}</strong></div>
    </div>
    <p>Choose platform credits on an eligible model when you run a prompt. We reserve the estimate and return unused credits when the run ends. Local runs and personal keys use no credits.</p>
    <article>
      <h2>Credit history</h2>
      {!wallet.entries.length && <p>{offset ? "No more entries." : "Your grants and platform runs will appear here."}</p>}
      {wallet.entries.map(entry => (
        <div className="ledger-entry" key={entry.kind + entry.reference}>
          <div>{entry.kind === "settlement" && Number(entry.amount) === 0 ? "Reservation fully used" : labels[entry.kind]}
            <small><time dateTime={entry.time}>{new Date(entry.time).toISOString().slice(0, 16).replace("T", " ")} UTC</time>
              {entry.reference && <> · <span title={entry.reference}>{entry.reference.slice(0, 8)}</span></>}</small>
          </div>
          <strong>{Number(entry.amount) > 0 && "+"}{amount(entry.amount)}</strong>
        </div>
      ))}
      <nav className="row" aria-label="Credit history pages">
        {offset > 0 && <a href={`/prompts?view=credits&offset=${Math.max(0, offset - 20)}`}>Newer</a>}
        {wallet.more && <a href={`/prompts?view=credits&offset=${offset + 20}`}>Older</a>}
      </nav>
    </article>
  </section>;
}
