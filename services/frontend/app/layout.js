import "./styles.css";

export const metadata = { title: "My tasks" };

export default function Layout({ children }) {
  return <html lang="en"><body>{children}</body></html>;
}
