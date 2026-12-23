import { useState, type FormEvent } from "react";
import { api, type Answer } from "./api";

type Turn = { question: string; reply?: Answer; error?: string };

export function Chat({ patientId }: { patientId: string }) {
  const [turns, setTurns] = useState<Turn[]>([]);
  const [question, setQuestion] = useState("");
  const [busy, setBusy] = useState(false);

  async function ask(event: FormEvent) {
    event.preventDefault();
    const asked = question.trim();
    if (asked.length < 3 || busy) return;
    setBusy(true);
    setQuestion("");
    const turn: Turn = { question: asked };
    setTurns((all) => [...all, turn]);
    try {
      turn.reply = await api<Answer>(`/patients/${patientId}/ask`, { question: asked });
    } catch (e) {
      turn.error = (e as Error).message;
    }
    setTurns((all) => [...all]);
    setBusy(false);
  }

  return (
    <section className="card">
      <h2>Ask about this record</h2>
      <p className="muted">Each question is answered on its own.</p>
      {turns.map((t, i) => (
        <div key={i} className="turn">
          <strong>{t.question}</strong>
          {t.error && <p className="error">{t.error}</p>}
          {t.reply && (
            <>
              <p className="answer">{t.reply.answer}</p>
              {t.reply.sources.length > 0 && (
                <details>
                  <summary>Sources ({t.reply.sources.length})</summary>
                  {t.reply.sources.map((s) => (
                    <p key={s.number} className="answer muted">[{s.number}] {s.content}</p>
                  ))}
                </details>
              )}
              <p className="muted">{t.reply.notice}</p>
            </>
          )}
        </div>
      ))}
      <form className="row" onSubmit={ask}>
        <input
          aria-label="Question"
          placeholder="List all conditions"
          maxLength={500}
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
        />
        <button disabled={busy}>{busy ? "Working..." : "Ask"}</button>
      </form>
    </section>
  );
}
