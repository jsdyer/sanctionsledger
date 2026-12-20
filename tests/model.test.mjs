import test from 'node:test';import assert from 'node:assert/strict';
import {analyse,listingYears} from '../web/model.mjs';
test('source update date is independent of capture date',()=>{const a=analyse([{regime:'R',kind:'individual',listed_year:'2020'}],{},{source_updated:'2026-01-01',captured_at:'2026-02-01'});assert.equal(a.metrics[3].value,'2026-01-01');});

test('listing timeline leaves gaps and excludes missing dates', () => {
  const rows = ['2024',null,'2022','2024',''].map(listed_year => ({listed_year}));
  assert.deepEqual(listingYears(rows), [
    {label:'2022',value:1},{label:'2023',value:0},{label:'2024',value:2}
  ]);
  assert.deepEqual(listingYears([]), []);
});
