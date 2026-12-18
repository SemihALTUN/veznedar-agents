import type { Route, Turn } from "../types";
import { Icon } from "./Icons";
import { LogoTile } from "./Logo";

const ROUTES: Record<Route, { label: string; icon: string; tone: string }> = {
  data: { label: "SQL ajanı", icon: "database", tone: "info" },
  contract: { label: "Sözleşme ajanı", icon: "doc", tone: "ok" },
  both: { label: "SQL + Sözleşme", icon: "layers", tone: "info" },
  action: { label: "İşlem ajanı", icon: "bolt", tone: "warn" },
  other_customer: { label: "Güvenlik", icon: "shield", tone: "danger" },
  out_of_scope: { label: "Kapsam dışı", icon: "alert", tone: "muted" },
};

const BANKS: Record<string, string> = {
  akbank: "Akbank", garanti: "Garanti BBVA", isbank: "İş Bankası", ziraat: "Ziraat Bankası", bddk: "BDDK",
};

function formatCell(value: string | number | null): string {
  if (value === null) return "—";
  if (typeof value === "number") return value.toLocaleString("tr-TR", { maximumFractionDigits: 2 });
  return value;
}

interface Props {
  turn: Turn;
  onDecide: (approved: boolean) => void;
}

export default function TurnView({ turn, onDecide }: Props) {
  const route = turn.route ? ROUTES[turn.route] : null;
  const running = turn.status === "running";
  const rows = turn.rows ?? [];

  return (
    <article className="turn">
      <div className="bubble-user">{turn.question}</div>

      <div className="assistant">
        <LogoTile size={32} />
        <div className="assistant-body">
          <div className="trace">
            {route && (
              <span className={`route-chip ${route.tone}`}>
                <Icon name={route.icon} size={13} /> {route.label}
              </span>
            )}
            {turn.steps.map((step, i) => {
              const active = running && i === turn.steps.length - 1;
              return (
                <span key={`${step.node}-${i}`} className={`trace-step ${active ? "active" : "done"}`}>
                  {active ? <span className="pulse" /> : <Icon name="check" size={12} />}
                  {step.label}
                </span>
              );
            })}
            {running && turn.steps.length === 0 && (
              <span className="trace-step active"><span className="pulse" /> Bağlanıyor</span>
            )}
          </div>

          {turn.approval && (
            <div className={`approval ${turn.approval.decision ?? "pending"}`}>
              <div className="approval-head">
                <Icon name={turn.approval.decision === "approved" ? "check" : "alert"} size={16} />
                {turn.approval.decision === "approved" && "Onaylandı"}
                {turn.approval.decision === "rejected" && "Reddedildi"}
                {!turn.approval.decision && "Onayınız gerekiyor"}
              </div>
              <p>{turn.approval.summary}</p>
              {!turn.approval.decision && (
                <div className="approval-actions">
                  <button className="btn-primary" onClick={() => onDecide(true)}>
                    <Icon name="check" size={15} /> Onayla
                  </button>
                  <button className="btn-ghost" onClick={() => onDecide(false)}>
                    Vazgeç
                  </button>
                </div>
              )}
              {!turn.approval.decision && (
                <span className="approval-note">Onay vermeden hesabınızda hiçbir değişiklik yapılmaz.</span>
              )}
            </div>
          )}

          {(turn.answer || turn.error) && (
            <p className={`answer ${running ? "typing" : ""} ${turn.error ? "error" : ""}`}>{turn.error ?? turn.answer}</p>
          )}

          {turn.sources && turn.sources.length > 0 && (
            <div className="sources">
              {turn.sources.map((s) => (
                <span key={s.id} className="source-chip">
                  <b>{s.id}</b> {BANKS[s.bank] ?? s.bank} · {s.document.replace(/-/g, " ")} · s.{s.page}
                  {s.article && ` · Madde ${s.article}`}
                </span>
              ))}
            </div>
          )}

          {turn.sql && (
            <details className="details">
              <summary>
                <Icon name="code" size={14} /> Sorgu ve sonuç
                {rows.length > 0 && <span className="count">{rows.length} satır</span>}
              </summary>
              <pre className="sql">{turn.sql}</pre>
              {rows.length > 0 && (
                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr>{turn.columns?.map((c) => <th key={c}>{c}</th>)}</tr>
                    </thead>
                    <tbody>
                      {rows.slice(0, 8).map((row, i) => (
                        <tr key={i}>{row.map((cell, j) => <td key={j}>{formatCell(cell)}</td>)}</tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </details>
          )}

          {turn.status === "done" && turn.latencyMs !== undefined && (
            <span className="meta"><Icon name="clock" size={13} /> {(turn.latencyMs / 1000).toLocaleString("tr-TR", { maximumFractionDigits: 1 })} sn</span>
          )}
        </div>
      </div>
    </article>
  );
}
