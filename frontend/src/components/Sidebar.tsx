import { Icon } from "./Icons";
import { LogoTile } from "./Logo";

const AGENTS = [
  { icon: "route", name: "Supervisor", text: "Soruyu doğru ajana yönlendirir" },
  { icon: "doc", name: "Sözleşme ajanı", text: "BankRAG ile kaynaklı cevap" },
  { icon: "database", name: "SQL ajanı", text: "Kendi verinizi sorgular" },
  { icon: "bolt", name: "İşlem ajanı", text: "Onayınızla işlem yapar" },
];

const SAFETY = [
  { icon: "lock", text: "Row Level Security" },
  { icon: "eye", text: "Salt okunur rol" },
  { icon: "check", text: "Onaylı işlemler" },
  { icon: "receipt", text: "Denetim kaydı" },
];

export default function Sidebar({ onNewChat, canReset }: { onNewChat: () => void; canReset: boolean }) {
  return (
    <aside className="sidebar">
      <div className="brand">
        <LogoTile size={40} />
        <div className="brand-text">
          <strong>Veznedar</strong>
          <span>Agents · bankacılık asistanı</span>
        </div>
      </div>

      <button className="new-chat" onClick={onNewChat} disabled={!canReset}>
        <Icon name="plus" size={16} /> Yeni sohbet
      </button>

      <section className="side-section">
        <h3>Ajanlar</h3>
        <ul className="agent-list">
          {AGENTS.map((a) => (
            <li key={a.name}>
              <span className="agent-icon"><Icon name={a.icon} size={16} /></span>
              <span className="agent-text">
                <strong>{a.name}</strong>
                <span>{a.text}</span>
              </span>
            </li>
          ))}
        </ul>
      </section>

      <section className="side-section">
        <h3>Güvenlik</h3>
        <ul className="safety-grid">
          {SAFETY.map((s) => (
            <li key={s.text}>
              <Icon name={s.icon} size={15} />
              <span>{s.text}</span>
            </li>
          ))}
        </ul>
      </section>

      <div className="customer-card">
        <span className="customer-avatar"><Icon name="user" size={16} /></span>
        <span className="customer-text">
          <strong>Ayşe Yılmaz</strong>
          <span>Demo müşteri · sahte veri</span>
        </span>
      </div>

      <p className="side-foot">Qwen3 8B · LangGraph · PostgreSQL</p>
    </aside>
  );
}
