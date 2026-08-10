import { FormEvent, useEffect, useMemo, useState } from "react";

type Scale = "likert5" | "cr10" | "numeric" | "choice";

export interface QuestionDefinition {
  code: string;
  text: string;
  scale: Scale;
  min: number | null;
  max: number | null;
}

interface QuestionnaireDefinition {
  questionnaire_id: string;
  code: string;
  name: string;
  type: string;
  version: string;
  questions: QuestionDefinition[];
}

type PageState = "loading" | "ready" | "invalid" | "submitted" | "conflict" | "consent";
type Answers = Record<string, string>;
type Errors = Record<string, string>;

const GENERIC_INVALID = "link non valido o scaduto";

function tokenFromPath(): string | null {
  const segments = window.location.pathname.split("/").filter(Boolean);
  return segments.length === 1 ? segments[0] : null;
}

export function enforceHttps(): void {
  const localHosts = new Set(["localhost", "127.0.0.1", "::1"]);
  if (window.location.protocol === "http:" && !localHosts.has(window.location.hostname)) {
    window.location.replace(`https://${window.location.host}${window.location.pathname}${window.location.search}`);
  }
}

function validateQuestion(question: QuestionDefinition, value: string | undefined): string | null {
  if (value === undefined || value.trim() === "") return "Risposta richiesta";
  if (question.scale === "choice") return null;
  const numeric = Number(value);
  if (!Number.isFinite(numeric)) return "Inserisci un numero valido";
  if (question.scale === "likert5" && !Number.isInteger(numeric)) {
    return "Scegli un valore intero";
  }
  if (question.min !== null && numeric < question.min) {
    return `Il valore minimo è ${question.min}`;
  }
  if (question.max !== null && numeric > question.max) {
    return `Il valore massimo è ${question.max}`;
  }
  return null;
}

function ScaleInput({
  question,
  value,
  error,
  onChange,
}: {
  question: QuestionDefinition;
  value: string | undefined;
  error?: string;
  onChange: (value: string) => void;
}) {
  const errorId = `${question.code}-error`;
  const describedBy = error ? errorId : undefined;

  if (question.scale === "likert5" || question.scale === "cr10") {
    const fallback = question.scale === "likert5" ? [1, 5] : [0, 10];
    const min = question.min ?? fallback[0];
    const max = question.max ?? fallback[1];
    const values = Array.from({ length: max - min + 1 }, (_, index) => min + index);
    return (
      <fieldset className="scale-field" aria-describedby={describedBy} aria-invalid={Boolean(error)}>
        <legend>{question.text}</legend>
        <div className={`scale-options ${question.scale}`}>
          {values.map((option) => (
            <label key={option} className={value === String(option) ? "selected" : ""}>
              <input
                type="radio"
                name={question.code}
                value={option}
                checked={value === String(option)}
                onChange={(event) => onChange(event.target.value)}
              />
              <span>{option}</span>
            </label>
          ))}
        </div>
        {error && <p id={errorId} className="field-error">{error}</p>}
      </fieldset>
    );
  }

  const inputId = `question-${question.code}`;
  return (
    <div className="text-field">
      <label htmlFor={inputId}>{question.text}</label>
      <input
        id={inputId}
        name={question.code}
        type={question.scale === "numeric" ? "number" : "text"}
        inputMode={question.scale === "numeric" ? "decimal" : "text"}
        min={question.min ?? undefined}
        max={question.max ?? undefined}
        step={question.scale === "numeric" ? "any" : undefined}
        value={value ?? ""}
        autoComplete="off"
        aria-invalid={Boolean(error)}
        aria-describedby={describedBy}
        onChange={(event) => onChange(event.target.value)}
      />
      {error && <p id={errorId} className="field-error">{error}</p>}
    </div>
  );
}

function StatusCard({ title, detail }: { title: string; detail: string }) {
  return (
    <main className="shell centered">
      <section className="status-card" role="status" aria-live="polite">
        <div className="brand-mark" aria-hidden="true">NG</div>
        <h1>{title}</h1>
        <p>{detail}</p>
      </section>
    </main>
  );
}

export function App({ token: tokenOverride }: { token?: string | null }) {
  const token = useMemo(() => tokenOverride ?? tokenFromPath(), [tokenOverride]);
  const [pageState, setPageState] = useState<PageState>(token ? "loading" : "invalid");
  const [form, setForm] = useState<QuestionnaireDefinition | null>(null);
  const [answers, setAnswers] = useState<Answers>({});
  const [errors, setErrors] = useState<Errors>({});
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (!token) return;
    const controller = new AbortController();
    fetch(`/form/${encodeURIComponent(token)}`, {
      method: "GET",
      credentials: "omit",
      referrerPolicy: "no-referrer",
      headers: { Accept: "application/json" },
      signal: controller.signal,
    })
      .then(async (response) => {
        if (!response.ok) throw new Error("invalid");
        return response.json() as Promise<QuestionnaireDefinition>;
      })
      .then((definition) => {
        setForm(definition);
        setPageState("ready");
      })
      .catch((error: Error) => {
        if (error.name !== "AbortError") setPageState("invalid");
      });
    return () => controller.abort();
  }, [token]);

  function updateAnswer(code: string, value: string): void {
    setAnswers((current) => ({ ...current, [code]: value }));
    setErrors((current) => {
      const next = { ...current };
      delete next[code];
      return next;
    });
  }

  async function submit(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    if (!form || !token || submitting) return;
    const validationErrors: Errors = {};
    for (const question of form.questions) {
      const error = validateQuestion(question, answers[question.code]);
      if (error) validationErrors[question.code] = error;
    }
    if (Object.keys(validationErrors).length) {
      setErrors(validationErrors);
      document.querySelector<HTMLElement>("[aria-invalid='true']")?.focus();
      return;
    }

    setSubmitting(true);
    try {
      const response = await fetch(`/form/${encodeURIComponent(token)}`, {
        method: "POST",
        credentials: "omit",
        referrerPolicy: "no-referrer",
        headers: { "Content-Type": "application/json", Accept: "application/json" },
        body: JSON.stringify({
          answers: form.questions.map((question) => ({
            code: question.code,
            value: question.scale === "choice"
              ? answers[question.code]
              : Number(answers[question.code]),
          })),
        }),
      });
      if (response.status === 201) setPageState("submitted");
      else if (response.status === 409) setPageState("conflict");
      else if (response.status === 403) setPageState("consent");
      else if (response.status === 422) {
        setErrors(
          Object.fromEntries(
            form.questions.map((question) => [
              question.code,
              "Controlla questa risposta",
            ]),
          ),
        );
      } else setPageState("invalid");
    } catch {
      setPageState("invalid");
    } finally {
      setSubmitting(false);
    }
  }

  if (pageState === "loading") return <StatusCard title="Caricamento…" detail="Prepariamo il questionario." />;
  if (pageState === "invalid") return <StatusCard title={GENERIC_INVALID} detail="Chiedi allo staff un nuovo link." />;
  if (pageState === "submitted") return <StatusCard title="Grazie" detail="Le risposte sono state inviate." />;
  if (pageState === "conflict") return <StatusCard title="già inviato" detail="Questo questionario risulta già compilato." />;
  if (pageState === "consent") return <StatusCard title="consenso non disponibile" detail="Contatta lo staff se hai bisogno di assistenza." />;
  if (!form) return null;

  return (
    <main className="shell">
      <header className="form-header">
        <div className="brand-mark" aria-hidden="true">NG</div>
        <div>
          <p className="eyebrow">NextGoal</p>
          <h1>{form.name}</h1>
          <p>Rispondi pensando a come ti senti oggi.</p>
        </div>
      </header>
      <form onSubmit={submit} noValidate>
        {form.questions.map((question) => (
          <ScaleInput
            key={question.code}
            question={question}
            value={answers[question.code]}
            error={errors[question.code]}
            onChange={(value) => updateAnswer(question.code, value)}
          />
        ))}
        <button type="submit" disabled={submitting}>
          {submitting ? "Invio…" : "Invia risposte"}
        </button>
      </form>
      <p className="privacy-note">Il questionario non mostra dati personali.</p>
    </main>
  );
}
