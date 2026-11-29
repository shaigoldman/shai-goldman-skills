#!/usr/bin/env python3
"""Apply or independently verify an ordered, guarded batch of Pages text edits."""
import argparse, json, os, subprocess, sys, tempfile
from pathlib import Path
from pages_tool import Error, sha, snapshot, messages, pe, tokenize

HERE=Path(__file__).resolve().parent

def check_paths(*paths):
    if len({str(Path(p).resolve()) for p in paths})!=len(paths): raise Error('source, output and record paths must differ')

def replay(source, operations):
    doc, alltext=snapshot(source); text=alltext['body']
    for i,e in enumerate(operations,1):
        anchor=pe.u16(e['anchor']); positions=[]; j=0
        if not anchor: raise Error(f'edit {i}: empty anchor')
        while (j:=text.find(anchor,j))>=0: positions.append(j); j+=1
        if len(positions)!=1: raise Error(f'edit {i}: expected one raw body match, found {len(positions)}')
        start=positions[0]; end=start+len(anchor); new=pe.u16(e.get('text',''))
        if e['operation']=='insert': start=end if e['position']=='after' else start; end=start
        elif e['operation']=='delete': new=''
        text=text[:start]+new+text[end:]
    return doc,alltext,text

def verify(source,output,record):
    if sha(source)!=record['source_sha256'] or sha(output)!=record['output_sha256']: raise Error('source or output hash differs from batch record')
    d0,t0,expected=replay(source,record['operations']);d1,t1=snapshot(output)
    if set(t0)!=set(t1) or t1['body']!=expected or any(t0[k]!=t1[k] for k in t0 if k!='body'): raise Error('cumulative text comparison failed')
    other0,a0=messages(source);other1,a1=messages(output)
    if other0!=other1 or len(a0)!=len(a1): raise Error('archive entries or object count changed')
    changed=[]
    for (id0,m0,meta0),(id1,m1,meta1) in zip(a0,a1):
        if id0!=id1 or len(m0)!=len(m1) or meta0!=meta1: raise Error('archive identities or metadata changed')
        for j,((t0_,p0),(t1_,p1)) in enumerate(zip(m0,m1)):
            if t0_!=t1_:raise Error('object type changed')
            if p0!=p1: changed.append((id0,t0_,j,p0,p1))
    ai,mi=d0.select('body').slot
    if len(changed)!=1 or changed[0][:3]!=(a0[ai][0],2001,mi): raise Error('more than target body-storage object changed')
    before=tokenize(changed[0][3]);after=tokenize(changed[0][4])
    if [(n,w) for n,w,v in before]!=[(n,w) for n,w,v in after]: raise Error('body storage field structure changed')
    fields=sorted({n for (n,w,x),(_,_,y) in zip(before,after) if x!=y})
    return {'ok':True,'edits':len(record['operations']),'cumulative_body_text_matches':True,'other_storages_unchanged':True,'other_archive_entries_unchanged':True,'other_objects_unchanged':True,'changed_storage_fields':fields,'limitation':'Does not prove Pages compatibility or visual and semantic correctness of shifted formatting.'}

def validate_ops(data):
    if not isinstance(data,list) or not data: raise Error('plan must be a nonempty JSON array')
    out=[]
    for i,e in enumerate(data,1):
        if not isinstance(e,dict) or e.get('operation') not in ('replace','insert','delete'):raise Error(f'edit {i}: invalid operation')
        op=e['operation']; allowed={'operation','anchor'} | ({'text'} if op!='delete' else set()) | ({'position'} if op=='insert' else set())
        if set(e)!=allowed:raise Error(f'edit {i}: expected keys {sorted(allowed)}')
        if not isinstance(e['anchor'],str) or not e['anchor']:raise Error(f'edit {i}: anchor required')
        if op!='delete' and (not isinstance(e['text'],str) or not e['text']):raise Error(f'edit {i}: text must be nonempty')
        if op=='insert' and e['position'] not in ('before','after'):raise Error(f'edit {i}: position must be before or after')
        out.append(e)
    return out

def apply_batch(source, output_path, operations, record_path):
    """Apply a validated list to a new file; return cumulative verification.

    Raises Error for rejected plans and FileExistsError/OSError for I/O failures.
    The record contains private document text and must be protected accordingly.
    """
    check_paths(source, output_path, record_path)
    output=Path(output_path); record=Path(record_path)
    if output.exists() or record.exists(): raise Error('output or record already exists')
    ops=validate_ops(operations)
    replay(source,ops)
    output.parent.mkdir(parents=True,exist_ok=True);record.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.pages-batch-',dir=output.parent) as temp:
        current=str(Path(source).resolve()); step_records=[]
        for i,e in enumerate(ops):
            dst=str(Path(temp)/f'{i}.pages');rec=str(Path(temp)/f'{i}.json')
            cmd=[sys.executable,str(HERE/'pages_tool.py'),e['operation'],current,dst,'--anchor',e['anchor'],'--record',rec]
            if e['operation']!='delete':cmd+=['--text',e['text']]
            if e['operation']=='insert':cmd+=['--position',e['position']]
            run=subprocess.run(cmd,capture_output=True,text=True)
            if run.returncode: raise Error(f'edit {i+1} failed: {run.stderr.strip()}')
            step_records.append(json.loads(Path(rec).read_text(encoding='utf-8')));current=dst
        info={'schema':1,'source_sha256':sha(source),'output_sha256':sha(current),'operations':ops,'steps':step_records}
        result=verify(source,current,info)
        os.link(current,output)
        try:
            with record.open('x',encoding='utf-8') as f:json.dump(info,f,ensure_ascii=False,indent=2)
        except BaseException:output.unlink();raise
    return {'output':str(output),'record':str(record),'verification':result}

def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='cmd',required=True)
    a=sub.add_parser('apply');a.add_argument('source');a.add_argument('output');a.add_argument('--plan',required=True);a.add_argument('--record',required=True)
    v=sub.add_parser('verify');v.add_argument('source');v.add_argument('output');v.add_argument('--record',required=True)
    a=p.parse_args()
    try:
        if a.cmd=='verify':
            check_paths(a.source,a.output,a.record)
            record=json.loads(Path(a.record).read_text(encoding='utf-8'));validate_ops(record['operations']);result=verify(a.source,a.output,record)
        else:
            check_paths(a.source,a.output,a.record,a.plan)
            result=apply_batch(a.source,a.output,json.loads(Path(a.plan).read_text(encoding='utf-8')),a.record)
        print(json.dumps(result,ensure_ascii=False,indent=2))
    except (Error,OSError,ValueError,KeyError,TypeError) as e:print('ERROR: '+str(e),file=sys.stderr);sys.exit(1)
if __name__=='__main__': main()
