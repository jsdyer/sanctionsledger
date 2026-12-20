import {counts} from './shared.mjs';
// Preserve gaps in the time scale. Avoid allocating a long run for a malformed date.
export function listingYears(rows) {
  const series = counts(rows, 'listed_year').filter(({label}) => /^\d{4}$/.test(label))
    .sort((a,b) => a.label.localeCompare(b.label));
  if (!series.length) return [];
  const start = Number(series[0].label), end = Number(series.at(-1).label);
  if (end - start > 80) return series;
  const totals = new Map(series.map(p => [p.label,p.value]));
  return Array.from({length:end - start + 1}, (_,i) => {
    const label = String(start + i).padStart(4,'0');
    return {label, value:totals.get(label) || 0};
  });
}
export const present=rows=>rows;
export function analyse(rows,state,data){return{metrics:[{label:'Source-listed entries',value:rows.length,note:'Not a legal-status determination'},{label:'Regimes',value:new Set(rows.map(r=>r.regime)).size,note:'Regulation groupings'},{label:'Individuals',value:rows.filter(r=>r.kind==='individual').length,note:'Source identity fields'},{label:'Source updated',value:data.source_updated||'Unknown',note:'Separate from our capture date'}],panels:[{title:'Entries by regime',items:counts(rows,'regime')},{title:'Source-reported listing years',items:counts(rows,'listed_year'),note:'Historical listing date, not when this tool first observed the entry.'}]};}
