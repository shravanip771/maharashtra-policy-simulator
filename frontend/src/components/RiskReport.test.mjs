import test from 'node:test';
import assert from 'node:assert/strict';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import fs from 'node:fs/promises';
import os from 'node:os';
import { build } from 'esbuild';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const frontendRoot = path.resolve(__dirname, '../..');

const tmpDir = await fs.mkdtemp(path.join(os.tmpdir(), 'rr-test-'));
const bundleOut = path.join(tmpDir, 'bundle.cjs');

await build({
  stdin: {
    contents: `
      export { default as React } from 'react';
      export { renderToStaticMarkup } from 'react-dom/server';
      export {
        default as RiskReport,
        buildPdfPayload,
        buildFallbackPdfFilename,
        parseDownloadFilename,
      } from './src/components/RiskReport.jsx';
      export { default as App } from './src/App.jsx';
    `,
    resolveDir: frontendRoot,
    loader: 'js',
  },
  outfile: bundleOut,
  bundle: true,
  format: 'cjs',
  platform: 'node',
});

const imported = await import(pathToFileURL(bundleOut).href);
const {
  React,
  renderToStaticMarkup,
  RiskReport,
  buildPdfPayload,
  buildFallbackPdfFilename,
  parseDownloadFilename,
  App,
} = imported.default || imported;

const SAMPLE_REPORT = {
  methodology: {
    disclaimer: 'SIMULATED RESULTS DISCLAIMER: Synthetic student persona simulation.',
    funnel_note: 'Funnel counts are not artificially forced to be monotonically decreasing.',
  },
  summary: {
    total_personas: 83,
    eligible_count: 60,
    eligible_beneficiaries_count: 35,
    eligible_non_beneficiaries_count: 25,
    eligible_uptake_percentage: 58.33,
    uptake_gap_percentage: 41.67,
    total_estimated_fee_relief_inr: 2500000,
    realized_fee_relief_inr: 1500000,
    unrealized_fee_relief_inr: 1000000,
  },
  funnel: [
    { stage: 'eligible', label: 'Statutorily Eligible', count: 60, percentage_of_eligible: 100.0, drop_off_from_previous: 0 },
    { stage: 'sufficient_trust', label: 'Sufficient Institutional Trust', count: 38, percentage_of_eligible: 63.33, drop_off_from_previous: 22 },
    { stage: 'documents_ready', label: 'Documents Ready', count: 40, percentage_of_eligible: 66.67, drop_off_from_previous: -2 },
  ],
  barriers: {
    note: 'Overlapping prevalence; primary_priority_order is deterministic, not causal proof.',
    prevalence: {
      not_aware: { count: 10, percentage_of_eligible_non_beneficiaries: 40.0, percentage_of_eligible: 16.67 },
      low_digital_literacy: { count: 8, percentage_of_eligible_non_beneficiaries: 32.0, percentage_of_eligible: 13.33 },
    },
    primary_bottlenecks: {
      not_aware: { count: 10, percentage_of_eligible_non_beneficiaries: 40.0 },
      application_dropout: { count: 15, percentage_of_eligible_non_beneficiaries: 60.0 },
    },
  },
  district_analysis: [
    {
      district_name: 'Pune',
      total_personas: 83,
      eligible_count: 60,
      beneficiaries_count: 35,
      eligible_non_beneficiaries_count: 25,
      has_meaningful_uptake_rate: true,
      uptake_rate: 0.5833,
      uptake_gap_rate: 0.4167,
      most_frequent_primary_barrier: 'application_dropout',
    },
    {
      district_name: 'ZeroEligDistrict',
      total_personas: 5,
      eligible_count: 0,
      beneficiaries_count: 0,
      eligible_non_beneficiaries_count: 0,
      has_meaningful_uptake_rate: false,
      uptake_rate: null,
      uptake_gap_rate: null,
      most_frequent_primary_barrier: null,
    },
  ],
  demographic_analysis: {
    by_gender: { Female: { eligible_count: 30, beneficiaries_count: 22, eligible_non_beneficiaries_count: 8, uptake_rate: 0.7333 } },
    by_income_band: {
      policy_basis: 'Statutory DTE income slabs',
      bands: { 'Up to INR 250,000 (Tier 1)': { eligible_count: 40, beneficiaries_count: 25, uptake_rate: 0.625 } },
    },
    rural_urban: { status: 'UNAVAILABLE', reason: 'StudentPersona does not retain individual rural/urban residence.' },
  },
  recommendations: [
    {
      barrier: 'application_dropout',
      affected_eligible_non_beneficiaries: 15,
      percentage_of_eligible_non_beneficiaries: 60.0,
      title: 'Application Follow-Up & Deadline Reminders',
      suggested_intervention: 'Send automated reminders for incomplete drafts.',
      epistemic_label: 'Suggested intervention based on simulated patterns.',
    },
  ],
  limitations: ['All metrics reflect synthetic persona simulation.'],
  narrative: {
    provider: 'Google Gemini API (gemini-3.8-flash)',
    is_ai_generated: true,
    epistemic_label: 'AI interpretation of synthetic simulation results.',
    key_interpretation: 'Simulated results highlight application dropout in Pune.',
    major_risks: ['Application dropout (15 non-beneficiaries).'],
    possible_government_actions: ['Deploy automated reminders.'],
  },
};

test('1 & 3. RiskReport renders all sections and API values when present', () => {
  const html = renderToStaticMarkup(React.createElement(RiskReport, { riskReport: SAMPLE_REPORT, isStatewide: false }));
  assert.match(html, /Pre-Launch Risk Report/);
  assert.match(html, /District Pre-Launch Risk Report \(Pune\)/);
  assert.match(html, /₹25,00,000/);
  assert.match(html, /₹10,00,000/);
  assert.match(html, /Application Follow-Up &amp; Deadline Reminders/);
  assert.match(html, /Low Digital Literacy \(Portal Confidence\)/);
  assert.match(html, /Rural \/ Urban Analysis: UNAVAILABLE/);
});

test('2 & 10. Null/missing riskReport returns empty and App dashboard renders intact', () => {
  const emptyHtml = renderToStaticMarkup(React.createElement(RiskReport, { riskReport: null }));
  assert.equal(emptyHtml, '');
  const appHtml = renderToStaticMarkup(React.createElement(App));
  assert.match(appHtml, /Policy Simulator/);
  assert.match(appHtml, /Run Statewide Simulation/);
});

test('4. AI interpretation appears only when narrative exists', () => {
  const withNarr = renderToStaticMarkup(React.createElement(RiskReport, { riskReport: SAMPLE_REPORT }));
  assert.match(withNarr, /AI Interpretation \(Simulated Results\)/);
  assert.match(withNarr, /Simulated results highlight application dropout/);

  const withoutNarr = renderToStaticMarkup(
    React.createElement(RiskReport, { riskReport: { ...SAMPLE_REPORT, narrative: null } })
  );
  assert.doesNotMatch(withoutNarr, /AI Interpretation/);
  assert.doesNotMatch(withoutNarr, /Deterministic Summary Interpretation/);
});

test('5. Zero-eligible districts display N/A instead of 0%', () => {
  const html = renderToStaticMarkup(React.createElement(RiskReport, { riskReport: SAMPLE_REPORT }));
  assert.match(html, /ZeroEligDistrict/);
  assert.match(html, /N\/A \(No eligible\)/);
});

test('6. Negative funnel drop-offs display without clamping', () => {
  const html = renderToStaticMarkup(React.createElement(RiskReport, { riskReport: SAMPLE_REPORT }));
  assert.match(html, /-2 \(gain vs prior stage\)/);
});

test('7. Overlapping and primary barriers are clearly distinguished', () => {
  const html = renderToStaticMarkup(React.createElement(RiskReport, { riskReport: SAMPLE_REPORT }));
  assert.match(html, /All Problems Students Face/);
  assert.match(html, /Main Problem Assigned to Each Student/);
  assert.match(html, /not proof of cause/);
});

test('8. Missing demographic data does not crash the UI', () => {
  const html = renderToStaticMarkup(
    React.createElement(RiskReport, {
      riskReport: { ...SAMPLE_REPORT, demographic_analysis: {} },
    })
  );
  assert.match(html, /No gender breakdown available/);
  assert.match(html, /No income-band breakdown available/);
});

test('9. Switching between district and statewide refreshes scope heading', () => {
  const distHtml = renderToStaticMarkup(
    React.createElement(RiskReport, { riskReport: SAMPLE_REPORT, isStatewide: false })
  );
  const swHtml = renderToStaticMarkup(
    React.createElement(RiskReport, { riskReport: SAMPLE_REPORT, isStatewide: true })
  );
  assert.match(distHtml, /District Pre-Launch Risk Report/);
  assert.match(swHtml, /Statewide Pre-Launch Risk Report \(36 Districts\)/);
  assert.match(distHtml, /Download PDF Report/);
  assert.match(swHtml, /Download PDF Report/);
});

test('10. PDF payload and filename helpers preserve scope and handle statewide drill-down', () => {
  const swPayload = buildPdfPayload({
    riskReport: SAMPLE_REPORT,
    isStatewide: true,
    selectedDistrictName: 'Pune',
    simulationMeta: { scheme_name: 'Rajarshi Shahu', seed: 42, simulation_steps: 2 },
  });
  assert.equal(swPayload.is_statewide, true);
  assert.equal(swPayload.district_name, null);
  assert.equal(swPayload.seed, 42);
  assert.equal(buildFallbackPdfFilename(true, null), 'Maharashtra_Policy_Simulator_Statewide_Report.pdf');

  const distPayload = buildPdfPayload({
    riskReport: SAMPLE_REPORT,
    isStatewide: false,
    selectedDistrictName: 'Pune',
    simulationMeta: { scheme_name: 'Rajarshi Shahu', seed: 42, simulation_steps: 2 },
  });
  assert.equal(distPayload.is_statewide, false);
  assert.equal(distPayload.district_name, 'Pune');
  assert.equal(buildFallbackPdfFilename(false, 'Mumbai City'), 'Maharashtra_Policy_Simulator_Mumbai_City_Report.pdf');

  assert.equal(
    parseDownloadFilename('attachment; filename="Maharashtra_Policy_Simulator_Pune_Report.pdf"', 'fallback.pdf'),
    'Maharashtra_Policy_Simulator_Pune_Report.pdf'
  );
  assert.equal(parseDownloadFilename(null, 'fallback.pdf'), 'fallback.pdf');
});
