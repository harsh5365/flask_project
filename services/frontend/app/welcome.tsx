"use client";

import { useState } from "react";
import {
  ArrowRight,
  Braces,
  Check,
  CornerDownRight,
  LockKeyhole,
  Sparkle,
  Terminal,
} from "lucide-react";
import { ThemeToggle } from "./theme-toggle";
import { Brand } from "./shell-brand";

export default function Welcome({ failed }: { failed: boolean }) {
  const [language, setLanguage] = useState("French");
  return (
    <div className="welcome">
      <header>
        <Brand />
        <ThemeToggle />
      </header>
      <main>
        <section>
          <h1>
            Your prompts,
            <br />
            <em>in one place.</em>
          </h1>
          <p>Build reusable templates, try different inputs and keep every version of your prompts.</p>
          {failed && <p role="alert">We couldn’t sign you in. Please try again.</p>}
          <nav aria-label="Account">
            <a className="primary" href="/auth/login">
              Log in <ArrowRight />
            </a>
            <a className="secondary" href="/auth/login?signup=1">
              Sign up
            </a>
          </nav>
          <small>
            <LockKeyhole />
            Private by default
          </small>
        </section>
        <section className="demo" aria-label="Interactive template example">
          <Sparkle className="star" />
          <Sparkle className="star second" />
          <div className="paper">
            <div className="example-title">
              <i>
                <Terminal />
              </i>
              Translation assistant <small>v3</small>
            </div>
            <label>
              <Braces />
              language
              <select value={language} onChange={(e) => setLanguage(e.target.value)}>
                {["French", "Japanese", "Hindi", "Spanish"].map((l) => (
                  <option key={l}>{l}</option>
                ))}
              </select>
            </label>
            <div className="example-body">
              Translate the following text into <mark>{"{{language}}"}</mark>.
            </div>
          </div>
          <div className="paper result">
            <strong>
              <CornerDownRight />
              Template preview <Check />
            </strong>
            <p aria-live="polite">
              Translate the following text into <b>{language}</b>.
            </p>
          </div>
        </section>
      </main>
    </div>
  );
}
