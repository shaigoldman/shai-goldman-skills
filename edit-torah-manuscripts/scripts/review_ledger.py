#!/usr/bin/env python3
"""Validate a Hebrew manuscript editorial ledger without assessing its claims."""
import argparse,collections,csv,json,sys
from pathlib import Path
REQUIRED=('id','status','category','printed_page','paragraph_start','original','proposed','reason')
STATUSES={'pending','applied','preserved','unresolved','approval'}

def audit(path):
    with Path(path).open(encoding='utf-8-sig',newline='') as f:
        reader=csv.DictReader(f)
        if not reader.fieldnames or any(k not in reader.fieldnames for k in REQUIRED):
            raise ValueError('CSV must include: '+', '.join(REQUIRED))
        rows=list(reader)
    errors=[];seen=set();count=collections.Counter()
    for i,r in enumerate(rows,2):
        key=(r.get('id') or '').strip();status=(r.get('status') or '').strip()
        if not key or key in seen:errors.append(f'line {i}: empty or duplicate id')
        seen.add(key)
        if status not in STATUSES:errors.append(f'line {i}: invalid status {status!r}')
        else:count[status]+=1
        for k in ('category','original','reason'):
            if not (r.get(k) or '').strip():errors.append(f'line {i}: missing {k}')
        if status in ('applied','approval') and not (r.get('proposed') or '').strip():errors.append(f'line {i}: {status} requires proposed text')
    return {'rows':len(rows),'status_counts':dict(count),'missing_printed_page':sum(not (r.get('printed_page') or '').strip() for r in rows),'missing_paragraph_opening':sum(not (r.get('paragraph_start') or '').strip() for r in rows),'errors':errors,'note':'Counts and fields only; textual accuracy, source verification and page labels require human review.'}

def main():
    p=argparse.ArgumentParser();p.add_argument('ledger');a=p.parse_args()
    try: result=audit(a.ledger)
    except (OSError,ValueError,csv.Error) as e:print('ERROR: '+str(e),file=sys.stderr);return 2
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return 1 if result['errors'] or result['status_counts'].get('pending',0) else 0
if __name__=='__main__':sys.exit(main())
