import React, { useEffect, useState } from 'react';

const BARRIER_LABELS = {
  not_aware: 'Not Aware of Scheme',
  distrust: 'Institutional Distrust',
  low_perceived_benefit: 'Low Perceived Benefit',
  documents_missing: 'Documents Missing / Unready',
  low_digital_literacy: 'Low Digital Literacy (Portal Confidence)',
  application_dropout: 'Application Dropout (Started, Incomplete)',
  other_or_unclassified: 'Other / Unclassified',
};

const formatBarrierName = (key) => BARRIER_LABELS[key] || key || 'Unknown';

const formatINR = (val) => {
  const num = Number(val);
  if (val == null || Number.isNaN(num)) return '₹0';
  return '₹' + num.toLocaleString('en-IN', { maximumFractionDigits: 0 });
};

const formatPct = (val) => {
  if (val == null || Number.isNaN(Number(val))) return 'N/A';
  return `${Number(val).toFixed(1)}%`;
};

const formatRatePct = (rate) => {
  if (rate == null || Number.isNaN(Number(rate))) return 'N/A';
  return `${(Number(rate) * 100).toFixed(1)}%`;
};

export const buildPdfPayload = ({ riskReport, isStatewide, selectedDistrictName, simulationMeta }) => {
  const districtAnalysis = Array.isArray(riskReport?.district_analysis)
    ? riskReport.district_analysis
    : [];
  const resolvedDistrict = isStatewide
    ? null
    : (districtAnalysis[0]?.district_name || selectedDistrictName || null);

  return {
    risk_report: riskReport,
    is_statewide: Boolean(isStatewide),
    district_name: resolvedDistrict,
    scheme_name: simulationMeta?.scheme_name || null,
    seed: simulationMeta?.seed ?? null,
    simulation_steps: simulationMeta?.simulation_steps ?? null,
  };
};

export const buildFallbackPdfFilename = (isStatewide, districtName) => {
  if (isStatewide) return 'Maharashtra_Policy_Simulator_Statewide_Report.pdf';
  const safe = String(districtName || 'District').trim().replace(/[^A-Za-z0-9]+/g, '_').replace(/^_+|_+$/g, '') || 'District';
  return `Maharashtra_Policy_Simulator_${safe}_Report.pdf`;
};

export const parseDownloadFilename = (contentDisposition, fallbackFilename) => {
  if (!contentDisposition) return fallbackFilename;
  const match = /filename="?([^";]+)"?/i.exec(contentDisposition);
  return match && match[1] ? match[1] : fallbackFilename;
};

export default function RiskReport({
  riskReport,
  isStatewide = false,
  selectedDistrictName = null,
  simulationMeta = null,
}) {
  const [downloadingPdf, setDownloadingPdf] = useState(false);
  const [pdfError, setPdfError] = useState(null);

  useEffect(() => {
    setPdfError(null);
  }, [riskReport]);

  if (!riskReport || typeof riskReport !== 'object') {
    return null;
  }

  const summary = riskReport.summary || {};
  const funnel = Array.isArray(riskReport.funnel) ? riskReport.funnel : [];
  const barriers = riskReport.barriers || {};
  const prevalence = barriers.prevalence || {};
  const primaryBottlenecks = barriers.primary_bottlenecks || {};
  const districtAnalysis = Array.isArray(riskReport.district_analysis)
    ? riskReport.district_analysis
    : [];
  const demographic = riskReport.demographic_analysis || {};
  const byGender = demographic.by_gender || {};
  const byIncome = demographic.by_income_band || {};
  const incomeBands = byIncome.bands || {};
  const ruralUrban = demographic.rural_urban || {};
  const recommendations = Array.isArray(riskReport.recommendations)
    ? riskReport.recommendations
    : [];
  const limitations = Array.isArray(riskReport.limitations)
    ? riskReport.limitations
    : [];
  const methodology = riskReport.methodology || {};
  const narrative = riskReport.narrative || null;

  const resolvedDistrictForScope = districtAnalysis[0]?.district_name || selectedDistrictName || 'Selected District';
  const scopeLabel = isStatewide
    ? 'Statewide Pre-Launch Risk Report (36 Districts)'
    : `District Pre-Launch Risk Report (${resolvedDistrictForScope})`;

  const handleDownloadPdf = async () => {
    if (downloadingPdf) return;
    setDownloadingPdf(true);
    setPdfError(null);

    try {
      const payload = buildPdfPayload({
        riskReport,
        isStatewide,
        selectedDistrictName,
        simulationMeta,
      });

      const response = await fetch('/api/report/pdf', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });

      if (!response.ok) {
        let detail = `PDF generation failed (${response.status})`;
        try {
          const errBody = await response.json();
          if (errBody?.detail) detail = errBody.detail;
        } catch {
          // ignore non-JSON error body
        }
        throw new Error(detail);
      }

      const blob = await response.blob();
      const fallbackName = buildFallbackPdfFilename(isStatewide, payload.district_name);
      const filename = parseDownloadFilename(
        response.headers.get('Content-Disposition'),
        fallbackName
      );

      const url = window.URL.createObjectURL(blob);
      try {
        const link = document.createElement('a');
        link.href = url;
        link.download = filename;
        document.body.appendChild(link);
        link.click();
        link.remove();
      } finally {
        window.setTimeout(() => {
          window.URL.revokeObjectURL(url);
        }, 1000);
      }
    } catch (err) {
      setPdfError(err?.message || 'Unable to download PDF report.');
    } finally {
      setDownloadingPdf(false);
    }
  };

  return (
    <section className="section ps-risk-report" aria-label="Pre-Launch Risk Report">
      <div className="ps-rr-header">
        <div>
          <h2 className="section-title" style={{ margin: 0 }}>Pre-Launch Risk Report</h2>
          <p className="section-subtitle" style={{ marginTop: '4px' }}>
            Diagnostic breakdown of simulated eligible non-beneficiaries, funnel drop-offs, and implementation bottlenecks.
          </p>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px', flexWrap: 'wrap' }}>
          <span className="ps-chip ps-chip-support">{scopeLabel}</span>
          <button
            type="button"
            className="ps-btn-primary"
            onClick={handleDownloadPdf}
            disabled={downloadingPdf}
            aria-busy={downloadingPdf}
          >
            {downloadingPdf ? 'Generating PDF...' : 'Download PDF Report'}
          </button>
        </div>
      </div>

      {pdfError && (
        <div className="ps-rr-disclaimer" role="alert" style={{ borderLeftColor: '#b91c1c', color: '#991b1b' }}>
          <strong>PDF Download Error:</strong> {pdfError}
        </div>
      )}

      {methodology.disclaimer && (
        <div className="ps-rr-disclaimer" role="note">
          {methodology.disclaimer}
        </div>
      )}

      {/* A. EXECUTIVE SUMMARY */}
      <div className="ps-rr-block">
        <h3 className="ps-rr-subheading">A. Executive Summary</h3>
        <div className="kpi-grid">
          <div className="kpi-card">
            <div className="kpi-label">Total Personas</div>
            <div className="kpi-value">{summary.total_personas ?? 0}</div>
            <div className="kpi-desc">Complete simulated cohort evaluated.</div>
          </div>
          <div className="kpi-card">
            <div className="kpi-label">Eligible Students</div>
            <div className="kpi-value">{summary.eligible_count ?? 0}</div>
            <div className="kpi-desc">Satisfying deterministic DTE statutory criteria.</div>
          </div>
          <div className="kpi-card">
            <div className="kpi-label">Eligible Beneficiaries</div>
            <div className="kpi-value">{summary.eligible_beneficiaries_count ?? 0}</div>
            <div className="kpi-desc">Eligible personas reaching benefit receipt.</div>
          </div>
          <div className="kpi-card">
            <div className="kpi-label">Eligible Non-Beneficiaries</div>
            <div className="kpi-value" style={{ color: 'var(--accent-terracotta)' }}>
              {summary.eligible_non_beneficiaries_count ?? 0}
            </div>
            <div className="kpi-desc">Eligible personas not receiving benefits.</div>
          </div>
          <div className="kpi-card">
            <div className="kpi-label">Eligible Uptake Rate</div>
            <div className="kpi-value">{formatPct(summary.eligible_uptake_percentage)}</div>
            <div className="kpi-desc">Share of eligible personas receiving benefits.</div>
          </div>
          <div className="kpi-card">
            <div className="kpi-label">Uptake Gap</div>
            <div className="kpi-value" style={{ color: 'var(--accent-terracotta)' }}>
              {formatPct(summary.uptake_gap_percentage)}
            </div>
            <div className="kpi-desc">Share of eligible personas left unreached.</div>
          </div>
          <div className="kpi-card">
            <div className="kpi-label">Estimated Fee Relief</div>
            <div className="kpi-value">{formatINR(summary.total_estimated_fee_relief_inr)}</div>
            <div className="kpi-desc">Total statutory entitlement across cohort.</div>
          </div>
          <div className="kpi-card">
            <div className="kpi-label">Realized vs Unrealized Relief</div>
            <div className="kpi-value" style={{ fontSize: '18px' }}>
              {formatINR(summary.realized_fee_relief_inr)}
            </div>
            <div className="kpi-desc">
              Unrealized: <strong>{formatINR(summary.unrealized_fee_relief_inr)}</strong>
            </div>
          </div>
        </div>
      </div>

      {/* B. APPLICATION FUNNEL */}
      <div className="ps-rr-block">
        <h3 className="ps-rr-subheading">B. Eligibility-to-Benefit Funnel</h3>
        {methodology.funnel_note && (
          <p className="ps-rr-note">{methodology.funnel_note}</p>
        )}
        {funnel.length === 0 ? (
          <p className="text-muted">No funnel data available for this run.</p>
        ) : (
          <div className="ps-rr-funnel-list">
            {funnel.map((stage, idx) => {
              const pct = Math.max(0, Math.min(100, Number(stage.percentage_of_eligible) || 0));
              const dropOff = Number(stage.drop_off_from_previous ?? 0);
              const dropLabel = idx === 0
                ? 'Baseline'
                : dropOff < 0
                  ? `${dropOff} (gain vs prior stage)`
                  : `-${dropOff} vs prior`;

              return (
                <div key={stage.stage || idx} className="ps-rr-funnel-row">
                  <div className="ps-rr-funnel-meta">
                    <span className="ps-rr-funnel-label">{stage.label || stage.stage}</span>
                    <span className="ps-rr-funnel-stats">
                      <strong>{stage.count ?? 0}</strong> ({formatPct(stage.percentage_of_eligible)}) ·{' '}
                      <span className={dropOff < 0 ? 'ps-rr-gain' : 'ps-rr-drop'}>{dropLabel}</span>
                    </span>
                  </div>
                  <div className="ps-rr-bar-track">
                    <div className="ps-rr-bar-fill" style={{ width: `${pct}%` }} />
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* C. BARRIER ANALYSIS */}
      <div className="ps-rr-block">
        <h3 className="ps-rr-subheading">C. Barrier Analysis (Eligible Non-Beneficiaries Only)</h3>
        {barriers.note && <p className="ps-rr-note">{barriers.note}</p>}
        <div className="ps-rr-two-col">
          <div className="ps-rr-subcard">
            <h4 className="ps-rr-card-title">All Problems Students Face</h4>
            <p className="ps-rr-mini-desc">
              A student can face multiple problems, so they may appear in more than one category. Percentages can exceed 100%.
            </p>
            <div className="table-wrapper">
              <table className="persona-table">
                <thead>
                  <tr>
                    <th>Barrier</th>
                    <th>Count</th>
                    <th>% of Non-Beneficiaries</th>
                    <th>% of Eligible</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(prevalence).map(([key, stats]) => (
                    <tr key={key}>
                      <td>{formatBarrierName(key)}</td>
                      <td>{stats?.count ?? 0}</td>
                      <td>{formatPct(stats?.percentage_of_eligible_non_beneficiaries)}</td>
                      <td>{formatPct(stats?.percentage_of_eligible)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="ps-rr-subcard">
            <h4 className="ps-rr-card-title">Main Problem Assigned to Each Student</h4>
            <p className="ps-rr-mini-desc">
              Each eligible student who did not receive benefits is counted under one main problem using the simulator&apos;s priority rules. This is a reporting classification, not proof of cause.
            </p>
            <div className="table-wrapper">
              <table className="persona-table">
                <thead>
                  <tr>
                    <th>Primary Bottleneck</th>
                    <th>Count</th>
                    <th>% of Non-Beneficiaries</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(primaryBottlenecks).map(([key, stats]) => (
                    <tr key={key}>
                      <td>{formatBarrierName(key)}</td>
                      <td>{stats?.count ?? 0}</td>
                      <td>{formatPct(stats?.percentage_of_eligible_non_beneficiaries)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>

      {/* D. DISTRICT ANALYSIS */}
      <div className="ps-rr-block">
        <h3 className="ps-rr-subheading">D. District-Wise Risk Comparison</h3>
        {districtAnalysis.length === 0 ? (
          <p className="text-muted">No district risk breakdown available.</p>
        ) : (
          <div className="table-wrapper ps-rr-scroll-table">
            <table className="persona-table">
              <thead>
                <tr>
                  <th>District</th>
                  <th>Total</th>
                  <th>Eligible</th>
                  <th>Beneficiaries</th>
                  <th>Non-Beneficiaries</th>
                  <th>Uptake Rate</th>
                  <th>Uptake Gap</th>
                  <th>Top Primary Barrier</th>
                </tr>
              </thead>
              <tbody>
                {districtAnalysis.map((d) => {
                  const isHighlighted = selectedDistrictName &&
                    d.district_name?.toLowerCase() === selectedDistrictName.toLowerCase();
                  const hasMeaningful = d.has_meaningful_uptake_rate !== false && d.uptake_rate != null;

                  return (
                    <tr key={d.district_name} className={isHighlighted ? 'ps-rr-row-highlight' : ''}>
                      <td><strong>{d.district_name}</strong></td>
                      <td>{d.total_personas ?? 0}</td>
                      <td>{d.eligible_count ?? 0}</td>
                      <td>{d.beneficiaries_count ?? 0}</td>
                      <td>{d.eligible_non_beneficiaries_count ?? 0}</td>
                      <td>{hasMeaningful ? formatRatePct(d.uptake_rate) : 'N/A (No eligible)'}</td>
                      <td>{hasMeaningful ? formatRatePct(d.uptake_gap_rate) : 'N/A'}</td>
                      <td>{d.most_frequent_primary_barrier ? formatBarrierName(d.most_frequent_primary_barrier) : 'None'}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* E. DEMOGRAPHIC ANALYSIS */}
      <div className="ps-rr-block">
        <h3 className="ps-rr-subheading">E. Demographic & Socio-Economic Breakdown</h3>
        <div className="ps-rr-two-col">
          <div className="ps-rr-subcard">
            <h4 className="ps-rr-card-title">By Gender</h4>
            {Object.keys(byGender).length === 0 ? (
              <p className="text-muted">No gender breakdown available.</p>
            ) : (
              <div className="table-wrapper">
                <table className="persona-table">
                  <thead>
                    <tr>
                      <th>Gender</th>
                      <th>Eligible</th>
                      <th>Beneficiaries</th>
                      <th>Non-Beneficiaries</th>
                      <th>Uptake Rate</th>
                    </tr>
                  </thead>
                  <tbody>
                    {Object.entries(byGender).map(([g, stats]) => (
                      <tr key={g}>
                        <td>{g}</td>
                        <td>{stats?.eligible_count ?? 0}</td>
                        <td>{stats?.beneficiaries_count ?? 0}</td>
                        <td>{stats?.eligible_non_beneficiaries_count ?? 0}</td>
                        <td>{stats?.uptake_rate != null ? formatRatePct(stats.uptake_rate) : 'N/A'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          <div className="ps-rr-subcard">
            <h4 className="ps-rr-card-title">By Statutory Income Band</h4>
            {byIncome.policy_basis && <p className="ps-rr-mini-desc">{byIncome.policy_basis}</p>}
            {Object.keys(incomeBands).length === 0 ? (
              <p className="text-muted">No income-band breakdown available.</p>
            ) : (
              <div className="table-wrapper">
                <table className="persona-table">
                  <thead>
                    <tr>
                      <th>Income Band</th>
                      <th>Eligible</th>
                      <th>Beneficiaries</th>
                      <th>Uptake Rate</th>
                    </tr>
                  </thead>
                  <tbody>
                    {Object.entries(incomeBands).map(([band, stats]) => (
                      <tr key={band}>
                        <td>{band}</td>
                        <td>{stats?.eligible_count ?? 0}</td>
                        <td>{stats?.beneficiaries_count ?? 0}</td>
                        <td>{stats?.uptake_rate != null ? formatRatePct(stats.uptake_rate) : 'N/A'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>

        <div className="ps-rr-unavailable-box">
          <strong>Rural / Urban Analysis: {ruralUrban.status || 'UNAVAILABLE'}</strong>
          <p style={{ margin: '4px 0 0', fontSize: '12px' }}>
            {ruralUrban.reason || 'Individual rural/urban residence is unavailable in the current persona model.'}
          </p>
        </div>
      </div>

      {/* F. GOVERNMENT RECOMMENDATIONS */}
      <div className="ps-rr-block">
        <h3 className="ps-rr-subheading">F. Suggested Policy Interventions (Simulated Patterns)</h3>
        {recommendations.length === 0 ? (
          <p className="text-muted">No barrier-specific interventions triggered for this cohort.</p>
        ) : (
          <div className="ps-rr-rec-grid">
            {recommendations.map((rec, idx) => (
              <div key={rec.barrier || idx} className="ps-rr-subcard">
                <div style={{ display: 'flex', justifyContent: 'space-between', gap: '8px', alignItems: 'baseline' }}>
                  <h4 className="ps-rr-card-title" style={{ margin: 0 }}>{rec.title}</h4>
                  <span className="ps-chip ps-chip-support" style={{ fontSize: '11px' }}>
                    {rec.affected_eligible_non_beneficiaries ?? 0} affected ({formatPct(rec.percentage_of_eligible_non_beneficiaries)})
                  </span>
                </div>
                <p style={{ fontSize: '13px', margin: '8px 0 6px' }}>{rec.suggested_intervention}</p>
                {rec.epistemic_label && (
                  <p className="ps-rr-mini-desc" style={{ margin: 0 }}>{rec.epistemic_label}</p>
                )}
              </div>
            ))}
          </div>
        )}
      </div>

      {/* G. AI INTERPRETATION (rendered ONLY when narrative exists) */}
      {narrative && (
        <div className="ps-rr-block ps-rr-narrative-box">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '8px' }}>
            <h3 className="ps-rr-subheading" style={{ margin: 0 }}>
              G. {narrative.is_ai_generated ? 'AI Interpretation (Simulated Results)' : 'Deterministic Summary Interpretation'}
            </h3>
            <span className="ps-chip ps-chip-support" style={{ fontSize: '11px' }}>
              {narrative.provider}
            </span>
          </div>
          {narrative.epistemic_label && (
            <p className="ps-rr-mini-desc" style={{ marginTop: '6px' }}>{narrative.epistemic_label}</p>
          )}
          <p style={{ fontSize: '14px', marginTop: '8px', lineHeight: 1.5 }}>
            {narrative.key_interpretation}
          </p>
          <div className="ps-rr-two-col" style={{ marginTop: '12px' }}>
            <div>
              <h4 className="ps-rr-card-title">Major Risks</h4>
              <ul className="ps-rr-list">
                {(narrative.major_risks || []).map((item, i) => (
                  <li key={i}>{item}</li>
                ))}
              </ul>
            </div>
            <div>
              <h4 className="ps-rr-card-title">Possible Government Actions</h4>
              <ul className="ps-rr-list">
                {(narrative.possible_government_actions || []).map((item, i) => (
                  <li key={i}>{item}</li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      )}

      {/* LIMITATIONS */}
      {limitations.length > 0 && (
        <div className="ps-rr-block" style={{ marginBottom: 0 }}>
          <h4 className="ps-rr-card-title">Methodological Limitations</h4>
          <ul className="ps-rr-list">
            {limitations.map((lim, i) => (
              <li key={i}>{lim}</li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}
