"""Build aggregate-only comparisons from the non-commercial OpenSanctions bulk export."""
from collections import Counter, defaultdict
from datetime import datetime, timezone
from hashlib import sha1
from itertools import combinations
from pathlib import Path
from urllib.request import Request, urlopen
import csv
import io
import json
import re
import sys

OUTPUT = Path(__file__).resolve().parents[1] / 'data' / 'world.json'
HOST = 'https://data.opensanctions.org'
CANADA = 'ca_dfatd_sema_sanctions'
UK = 'gb_fcdo_sanctions'
CATEGORIES = ('People', 'Organizations', 'Vessels', 'Aircraft', 'Other')
GROUPS = {'Person':0, 'Company':1, 'Organization':1, 'LegalEntity':1,
          'PublicBody':1, 'Vessel':2, 'Airplane':3}
MAX_SIZE = 180_000_000


def get(url, limit):
    if not url.startswith(HOST + '/'):
        raise ValueError('Unexpected source host')
    req = Request(url, headers={'User-Agent':'CoolCode.ca Sanctions Ledger (https://coolcode.ca/sanctionsledger/)'})
    with urlopen(req, timeout=120) as response:
        content = response.read(limit + 1)
    if len(content) > limit:
        raise ValueError('Unexpected file size')
    return content


def catalogue(index):
    items = {d['name']:d for d in index['datasets']}
    group = items['sanctions']
    if group['type'] != 'collection' or group.get('disabled') or group['target_count'] < 10000:
        raise ValueError('Incomplete consolidated collection')
    version = group['version']
    if not re.fullmatch(r'[0-9]{14}-[a-z0-9]+', version):
        raise ValueError('Unexpected edition')
    csv_file = next(i for i in group['resources'] if i['name']=='targets.simple.csv')
    expected = f'{HOST}/artifacts/sanctions/{version}/targets.simple.csv'
    if (csv_file['url'] != expected or not 0 < csv_file['size'] <= MAX_SIZE
            or not re.fullmatch('[a-f0-9]{40}', csv_file['checksum'])):
        raise ValueError('Unexpected CSV metadata')
    sources = {}
    by_title = {}
    for sid in sorted(set(group['children'])):
        i = items[sid]
        p = i.get('publisher') or {}
        if (i['type'] != 'source' or not p.get('official') or i.get('disabled') or
                i.get('hidden') or i.get('deprecated')):
            continue
        title = i['title']
        if title in by_title or not re.fullmatch('[a-z0-9_]+',sid):
            raise ValueError('Missing or ambiguous source key')
        by_title[title] = sid
        sources[sid] = {'title':title,'publisher':p['name'],'jurisdiction':p['country_label']}
    if len(sources)<30 or not {CANADA,UK}.issubset(sources):
        raise ValueError('Too few sources')
    return group, csv_file, by_title, sources


def aggregate(content, by_title):
    """Count one row per consolidated ID and each pair at most once per row."""
    csv.field_size_limit(8_000_000)
    rows = csv.DictReader(io.TextIOWrapper(io.BytesIO(content),encoding='utf-8-sig',newline=''), strict=True)
    if not {'id','schema','dataset'}.issubset(rows.fieldnames or []):
        raise ValueError('Input columns changed')
    totals, pairs = defaultdict(Counter), defaultdict(Counter)
    seen = set()
    matched = 0
    for row in rows:
        if None in row or not row['id'] or row['id'] in seen or not row['schema'] or not row['dataset']:
            raise ValueError('Invalid or duplicate export row')
        seen.add(row['id'])
        titles = next(csv.reader([row['dataset']], delimiter=';', strict=True))
        ids = sorted({by_title[t.strip()] for t in titles if t.strip() in by_title})
        kind = GROUPS.get(row['schema'],4)
        if ids:
            matched += 1
        for sid in ids:
            totals[sid][kind] += 1
        for pair in combinations(ids,2):
            pairs[pair][kind] += 1
    return len(seen), matched, totals, pairs


def capture(index, read=get):
    group, resource, titles, sources = catalogue(index)
    content = read(resource['url'], resource['size'])
    if len(content)!=resource['size'] or sha1(content).hexdigest()!=resource['checksum']:
        raise ValueError('File incomplete or checksum changed')
    total, matched, counts, pairs = aggregate(content,titles)
    if (total != group['target_count'] or matched < total * 0.90 or len(counts)<30
            or not counts.get(CANADA) or not counts.get(UK)):
        raise ValueError(f'Incomplete data. Expected {group["target_count"]}, found {total} rows, {matched} mapped.')
    def values(counter):
        return [counter[i] for i in range(len(CATEGORIES))]
    # Only numeric indices are needed for the overlap matrix.
    ids = {sid:i for i,sid in enumerate(sorted(counts))}
    edition = {
        'version':group['version'],'exported':group['last_export'].removesuffix('Z')+'Z',
        'checksum':resource['checksum'],'rows':total,'covered':matched,
        'counts':{sid:values(counts[sid]) for sid in ids},
        'shared':[[ids[a],ids[b],*values(n)] for (a,b),n in sorted(pairs.items())],
    }
    return edition, {sid:sources[sid] for sid in ids}


def update(prior, index, read=get):
    group, resource, _, _ = catalogue(index)
    previous = prior.get('editions',[])
    if previous and previous[-1]['version'] > group['version']:
        raise ValueError('Refusing older data')
    if previous and previous[-1]['checksum'] == resource['checksum']:
        item = dict(previous[-1],version=group['version'],exported=group['last_export'].removesuffix('Z')+'Z')
        labels = prior['sources']
    else:
        item, labels = capture(index,read)
    day = item['exported'][:10]
    # One sample per UTC day. Retain older Mondays after the last 90 samples.
    editions = [e for e in previous if e['exported'][:10] != day] + [item]
    editions = [e for e in editions[:-90] if datetime.fromisoformat(e['exported']).weekday()==0] + editions[-90:]
    return {'source':'OpenSanctions, Consolidated Sanctions (CC BY-NC 4.0). Aggregate comparisons by CoolCode.',
            'checked_at':datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00','Z'),
            'categories':CATEGORIES,'sources':{**prior.get('sources',{}),**labels},'editions':editions}


def save(output=OUTPUT, cached_index=None):
    prior = json.loads(output.read_bytes()) if output.exists() else {}
    raw = cached_index.read_bytes() if cached_index else get(HOST+'/datasets/latest/index.json',12_000_000)
    data = update(prior,json.loads(raw))
    tmp = output.with_suffix('.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, separators=(',',':'))+'\n',encoding='utf-8')
    tmp.replace(output)
    e=data['editions'][-1]
    print('OpenSanctions',e['version'],e['rows'],e['covered'],len(e['counts']),len(e['shared']), flush=True)


if __name__=='__main__':
    try:
        save()
    except Exception as err:
        # Never print upstream CSV values or replace a good snapshot with a partial one.
        if not OUTPUT.exists():
            sys.exit('OpenSanctions baseline unavailable')
        print('::warning::OpenSanctions update unavailable. Keeping the previous checked edition.', type(err).__name__)
