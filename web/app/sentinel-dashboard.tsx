"use client";

import type { ReactNode } from "react";
import { alerts, approvals, transactions } from "./mock-data";

const navItems = [
  ["Overview", "⌂"],
  ["Wallets", "◈"],
  ["Contracts", "⬡"],
  ["Alerts", "⚑"],
  ["Reports", "▤"],
];

function csvCell(value: string): string {
  const safeValue = /^[\s]*[=+\-@\t\r]/.test(value) ? `'${value}` : value;
  return `"${safeValue.replaceAll('"', '""')}"`;
}

function exportMockReport() {
  const rows = [
    ["Timestamp", "Finding", "Classification", "Network", "Reference"],
    ...alerts.map((alert) => [
      alert.time,
      alert.title,
      alert.classification,
      alert.network,
      alert.reference,
    ]),
  ];
  const csv = rows.map((row) => row.map(csvCell).join(",")).join("\r\n");
  const blob = new Blob([csv], { type: "text/csv;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = "sentinel-mock-incident-report.csv";
  document.body.append(link);
  link.click();
  link.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function IconMark({ children }: { children: ReactNode }) {
  return <span aria-hidden="true" className="icon-mark">{children}</span>;
}

export default function Dashboard() {
  const confirmedCount = alerts.filter(
    (alert) => alert.classification === "Confirmed event",
  ).length;
  const suspectedCount = alerts.filter(
    (alert) => alert.classification === "Suspected risk",
  ).length;

  return (
    <main className="app-shell">
      <aside className="sidebar">
        <a className="brand" href="#overview" aria-label="Kryptera Sentinel home">
          <span className="brand-symbol">K</span>
          <span className="brand-copy">
            <strong>KRYPTERA</strong>
            <small>SENTINEL</small>
          </span>
        </a>
        <div className="workspace-label">SECURITY CONSOLE</div>
        <nav className="main-nav" aria-label="Main navigation">
          {navItems.map(([label, icon], index) => (
            <a
              className={`nav-link${index === 0 ? " active" : ""}`}
              href={`#${label.toLowerCase()}`}
              key={label}
            >
              <IconMark>{icon}</IconMark>
              <span>{label}</span>
              {label === "Alerts" && <span className="nav-count">06</span>}
            </a>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="network-chip">
            <span className="status-dot" />
            <span>Base Sepolia</span>
            <span className="network-id">84532</span>
          </div>
          <div className="profile-card">
            <span className="avatar">KL</span>
            <span><strong>Kryptera Labs</strong><small>Workspace</small></span>
            <span className="profile-more">···</span>
          </div>
        </div>
      </aside>

      <section className="main-column" id="overview">
        <header className="topbar">
          <div className="breadcrumbs">
            <span className="mobile-brand">K / SENTINEL</span>
            <span className="desktop-crumb">Kryptera Labs</span>
            <span className="crumb-slash">/</span>
            <strong>Security overview</strong>
          </div>
          <div className="topbar-actions">
            <span className="mock-mode"><span className="status-dot" /> MOCK DATA</span>
            <button className="icon-button" aria-label="Notifications">♧<i /></button>
            <span className="top-avatar">KL</span>
          </div>
        </header>

        <div className="dashboard-content">
          <div className="page-heading">
            <div>
              <div className="eyebrow">KRYPTERA LABS <span>·</span> THREAT INTELLIGENCE</div>
              <h1>Security overview</h1>
              <p>Monitor your on-chain security posture across Base networks.</p>
            </div>
            <button className="button button-secondary" onClick={exportMockReport}>
              <span aria-hidden="true">↓</span> Export incident report
            </button>
          </div>

          <div className="notice-banner" role="status">
            <span className="notice-icon">i</span>
            <span><strong>Preview environment</strong> — all dashboard values are mock data. No wallet or backend is connected.</span>
            <span className="notice-network">BASE SEPOLIA</span>
          </div>

          <section className="metric-grid" aria-label="Security metrics">
            <article className="panel score-panel">
              <div className="panel-heading">
                <span className="panel-label">OVERALL SECURITY SCORE</span>
                <button className="more-button" aria-label="Score details">···</button>
              </div>
              <div className="score-content">
                <div className="score-ring" aria-label="Security score 82 out of 100">
                  <div><strong>82</strong><span>/ 100</span></div>
                </div>
                <div className="score-summary">
                  <span className="risk-pill"><span /> GOOD POSTURE</span>
                  <p>Security posture is stable. Review the outstanding permission risks.</p>
                  <span className="score-change">↑ 4 points <small>vs. last 7 days</small></span>
                </div>
              </div>
              <div className="score-footer"><span>SECURITY SCORE</span><span>UPDATED 4 MIN AGO</span></div>
            </article>

            <article className="panel metric-panel" id="contracts">
              <div className="panel-heading"><span className="panel-label">MONITORED WALLETS</span><span className="metric-icon red">◈</span></div>
              <div className="metric-number">04 <span className="metric-change">+1 this week</span></div>
              <div className="metric-caption">Across 2 networks</div>
              <div className="mini-bars" aria-hidden="true"><i /><i /><i /><i /><i /><i /><i /><i /><i /><i /></div>
            </article>

            <article className="panel metric-panel">
              <div className="panel-heading"><span className="panel-label">SMART CONTRACTS</span><span className="metric-icon">⬡</span></div>
              <div className="metric-number">12 <span className="metric-change neutral">3 verified</span></div>
              <div className="metric-caption">Proxy and ownership monitoring</div>
              <div className="contract-stats"><span><i className="tiny-dot green" /> 9 active</span><span><i className="tiny-dot red-dot" /> 3 need review</span></div>
            </article>

            <article className="panel metric-panel alert-metric">
              <div className="panel-heading"><span className="panel-label">ACTIVE ALERTS</span><span className="metric-icon red">⚑</span></div>
              <div className="metric-number">06 <span className="alert-change">2 high priority</span></div>
              <div className="metric-caption"><b>{confirmedCount} confirmed events</b><span className="bullet">·</span><b className="suspected-text">{suspectedCount} suspected risks</b></div>
              <div className="alert-meter"><i /></div>
            </article>
          </section>

          <section className="content-grid">
            <article className="panel alerts-panel" id="alerts">
              <div className="section-heading">
                <div><h2>Security alerts</h2><p>Signals requiring your attention</p></div>
                <a className="text-link" href="#alerts">View all <span>→</span></a>
              </div>
              <div className="classification-legend">
                <span><i className="legend-dot confirmed" /> Confirmed event</span>
                <span><i className="legend-dot suspected" /> Suspected risk</span>
              </div>
              <div className="alert-list">
                {alerts.slice(0, 4).map((alert) => (
                  <div className="alert-row" key={alert.reference}>
                    <span className={`alert-symbol ${alert.severity}`} aria-hidden="true">{alert.symbol}</span>
                    <div className="alert-copy">
                      <strong>{alert.title}</strong>
                      <span>{alert.wallet} <i>·</i> {alert.time}</span>
                    </div>
                    <span className={`classification ${alert.classification === "Confirmed event" ? "confirmed-label" : "suspected-label"}`}>
                      {alert.classification}
                    </span>
                    <span className={`severity ${alert.severity}`}>{alert.severity}</span>
                  </div>
                ))}
              </div>
              <div className="panel-footer"><span>Showing latest 4 of 6 alerts</span><a href="#alerts">Open alert center →</a></div>
            </article>

            <article className="panel analysis-panel">
              <div className="section-heading">
                <div className="analysis-title"><span className="ai-orb">✳</span><div><h2>AI security analysis</h2><p>Advisory · Human review required</p></div></div>
                <span className="beta-tag">PREVIEW</span>
              </div>
              <div className="analysis-highlight"><span className="highlight-icon">!</span><p><strong>Approval exposure detected</strong><br />One wallet has a broad token allowance to a recently interacted contract.</p></div>
              <div className="analysis-block">
                <span className="analysis-label"><i className="tiny-dot green" /> VERIFIED FACTS</span>
                <p>Unlimited approval event observed on Base Sepolia. Transaction and contract references are shown in the alert evidence.</p>
              </div>
              <div className="analysis-block interpretation">
                <span className="analysis-label"><i className="tiny-dot amber" /> INTERPRETATION</span>
                <p>This may increase exposure if the spender is compromised. The event alone does not establish malicious intent.</p>
              </div>
              <div className="analysis-footer"><span>Mock analysis · Not connected to an AI provider</span><a href="#alerts">Review finding ↗</a></div>
            </article>
          </section>

          <section className="content-grid lower-grid">
            <article className="panel transactions-panel" id="transactions">
              <div className="section-heading">
                <div><h2>Transaction history</h2><p>Recent activity from monitored wallets</p></div>
                <button className="filter-button">Base Sepolia <span>⌄</span></button>
              </div>
              <div className="table-wrap">
                <table>
                  <thead><tr><th>TRANSACTION</th><th>TYPE</th><th>WALLET</th><th>VALUE</th><th>STATUS</th></tr></thead>
                  <tbody>
                    {transactions.map((transaction) => (
                      <tr key={transaction.hash}>
                        <td><span className="tx-hash">{transaction.hash}</span><small>{transaction.time}</small></td>
                        <td><span className={`tx-type ${transaction.kindClass}`}>{transaction.kind}</span></td>
                        <td><span className="wallet-short">{transaction.wallet}</span></td>
                        <td className="tx-value">{transaction.value}</td>
                        <td><span className={`tx-status ${transaction.statusClass}`}><i />{transaction.status}</span></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <div className="panel-footer"><span>Mock chain activity</span><a href="#transactions">View transactions →</a></div>
            </article>

            <article className="panel approvals-panel" id="wallets">
              <div className="section-heading">
                <div><h2>Token approvals</h2><p>Wallet permission monitoring</p></div>
                <a className="text-link" href="#wallets">View all <span>→</span></a>
              </div>
              <div className="approval-summary"><div><strong>08</strong><span>Tracked approvals</span></div><div className="approval-warning"><strong>02</strong><span>Require review</span></div></div>
              <div className="approval-list">
                {approvals.map((approval) => (
                  <div className="approval-row" key={approval.spender}>
                    <span className={`token-avatar ${approval.tokenClass}`}>{approval.tokenSymbol}</span>
                    <div className="approval-copy"><strong>{approval.token} <small>{approval.network}</small></strong><span>Spender <b>{approval.spender}</b></span></div>
                    <span className={`approval-state ${approval.stateClass}`}>{approval.state}</span>
                  </div>
                ))}
              </div>
              <div className="approval-note"><span>!</span> Sentinel monitors approvals; it never revokes them.</div>
            </article>
          </section>

          <section className="bottom-grid">
            <article className="panel reports-panel" id="reports">
              <div className="section-heading"><div><h2>Incident reports</h2><p>Exportable security documentation</p></div><span className="report-icon">▤</span></div>
              <div className="report-preview"><span className="report-file">CSV</span><div><strong>Sentinel mock incident report</strong><small>6 findings · Updated today</small></div><button onClick={exportMockReport} aria-label="Download mock incident report">↓</button></div>
              <button className="button button-secondary full-button" onClick={exportMockReport}>Export mock report <span>↓</span></button>
            </article>

            <article className="panel subscription-panel" id="subscription">
              <div className="section-heading"><div><h2>Subscription</h2><p>Plan and service entitlements</p></div><span className="subscription-badge">MOCK BILLING</span></div>
              <div className="plan-row"><div><span className="plan-label">CURRENT PLAN</span><strong>Professional <i>ACTIVE</i></strong></div><span className="plan-price">$—<small>/ month</small></span></div>
              <div className="plan-features"><span><i className="tiny-dot green" /> Multiple wallets</span><span><i className="tiny-dot green" /> Advanced risk analysis</span><span><i className="tiny-dot green" /> Security reports</span></div>
              <button className="button button-secondary full-button" disabled>Manage plan <span>· Mock only</span></button>
              <p className="billing-note">No payment provider is connected. No real billing occurs.</p>
            </article>
          </section>

          <footer className="dashboard-footer">
            <span>© 2026 Kryptera Labs <i>·</i> Kryptera Sentinel</span>
            <span><i className="status-dot" /> Read-only monitoring <i>·</i> Mock environment</span>
          </footer>
        </div>
      </section>
    </main>
  );
}
