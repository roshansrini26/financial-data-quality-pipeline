

const r = $input.first().json;

const esc = (s) =>
  String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

const checkRows = Object.entries(r.issues_by_check)
  .map(([name, n]) => `<tr><td>${esc(name)}</td><td style="text-align:right">${n}</td></tr>`)
  .join('');

// Companies with the most flagged records
const perCompany = {};
for (const row of r.flagged_rows) {
  const name = row.company || `Unknown (${row.providerkey})`;
  perCompany[name] = (perCompany[name] || 0) + 1;
}
const topCompanies = Object.entries(perCompany)
  .sort((a, b) => b[1] - a[1])
  .slice(0, 5)
  .map(([name, n]) => `<li>${esc(name)}: ${n} flagged record(s)</li>`)
  .join('');

const subject = r.flagged_records > 0
  ? `Data quality check: ${r.flagged_records} of ${r.total_records} records flagged (${r.quality_score_pct}% clean)`
  : `Data quality check: all ${r.total_records} records passed`;

const html = `
<p>Data quality run on <b>${esc(r.input_file)}</b> (${esc(r.run_at)}).</p>
<p>
  Records checked: <b>${r.total_records}</b><br>
  Flagged for review: <b>${r.flagged_records}</b><br>
  Data quality score: <b>${r.quality_score_pct}%</b><br>
  Companies affected: <b>${r.companies_affected}</b> of ${r.companies_checked}
</p>
<table border="1" cellpadding="4" cellspacing="0">
  <tr><th>Check</th><th>Issues</th></tr>
  ${checkRows}
</table>
${topCompanies ? `<p>Companies with the most flagged records:</p><ul>${topCompanies}</ul>` : ''}
<p>Flagged records have been added to the "Review" tab of the review sheet.
Full results: ${esc(r.output_file)}.</p>
`;

return [{ json: { subject, html } }];
