#!/usr/bin/env python3
"""Guarded, copy-only text surgery and independent comparison for Pages."""
import argparse, contextlib, hashlib, io, json, os, sys, tempfile, zipfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent/'vendor'))
import pages_edit as pe
from iwa_codec import iwa_decode, archives, tokenize, read_varint

class Error(Exception): pass

def sha(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for part in iter(lambda:f.read(1024*1024),b''): h.update(part)
    return h.hexdigest()

def snapshot(path):
    doc=pe.Document(str(path)); out={}
    for name in doc.slots:
        doc.select(name); out[name]=doc.text()[0]
    doc.select('body')
    return doc,out

def messages(path):
    with zipfile.ZipFile(path) as z:
        names=z.namelist()
        if len(names)!=len(set(names)): raise Error('duplicate ZIP entries')
        other={n:hashlib.sha256(z.read(n)).hexdigest() for n in names if n != pe.BODY_ENTRY}
        arcs=archives(iwa_decode(z.read(pe.BODY_ENTRY)))
    objs=[]
    for info,msgs in arcs:
        ident=next((read_varint(v,0)[0] for n,w,v in tokenize(info) if n==1),None)
        # ArchiveInfo may change only the stored byte length of a message.
        normalized=[]
        for number,wire,value in tokenize(info):
            if number == 2 and wire == 2:
                value=tuple((n,w,v) for n,w,v in tokenize(value) if n!=3)
            normalized.append((number,wire,value))
        objs.append((ident, [(t,m) for t,m in msgs], normalized))
    return other,objs

def locate(doc, anchor):
    if not anchor: raise Error('anchor must be nonempty')
    text=doc.select('body').text()[0]; needle=pe.u16(anchor)
    points=[]; start=0
    while True:
        i=text.find(needle,start)
        if i<0: break
        points.append(i); start=i+1
    if len(points)!=1: raise Error(f'anchor must occur exactly once in raw body text; found {len(points)}')
    return text,points[0],needle

def verify(source, output, spec):
    before=sha(source); after=sha(output)
    if before!=spec['source_sha256'] or after!=spec['output_sha256']: raise Error('source or output hash differs from the edit record')
    d0,t0=snapshot(source); d1,t1=snapshot(output)
    text,i,anchor=locate(d0,spec['anchor']); n=pe.u16(spec['text'])
    if spec['operation']=='replace': expected=text[:i]+n+text[i+len(anchor):]
    elif spec['operation']=='delete': expected=text[:i]+text[i+len(anchor):]
    elif spec['operation']=='insert':
        point=i+(len(anchor) if spec['position']=='after' else 0)
        expected=text[:point]+n+text[point:]
    else: raise Error('unknown recorded operation')
    if set(t0)!=set(t1) or t1['body']!=expected or any(t0[k]!=t1[k] for k in t0 if k!='body'): raise Error('text storage comparison failed')
    o0,a0=messages(source); o1,a1=messages(output)
    if o0!=o1: raise Error('non-document archive entry changed')
    if len(a0)!=len(a1): raise Error('archive object count changed')
    changed=[]
    for (id0,m0,meta0),(id1,m1,meta1) in zip(a0,a1):
        if id0!=id1 or len(m0)!=len(m1) or meta0!=meta1: raise Error('archive object identities or metadata changed')
        for j,((typ0,b0),(typ1,b1)) in enumerate(zip(m0,m1)):
            if typ0!=typ1: raise Error('object type changed')
            if b0!=b1: changed.append((id0,typ0,j,b0,b1))
    ai,mi=d0.select('body').slot
    expected_id=a0[ai][0]
    if len(changed)!=1 or changed[0][:3]!=(expected_id,2001,mi): raise Error('more than the target text-storage object changed')
    old_fields=tokenize(changed[0][3]); new_fields=tokenize(changed[0][4])
    if [(n,w) for n,w,v in old_fields] != [(n,w) for n,w,v in new_fields]: raise Error('text storage field structure changed')
    changed_fields=sorted({n for (n,w,x),(_,_,y) in zip(old_fields,new_fields) if x!=y})
    return {'ok':True,'body_text_matches_requested_edit':True,'other_storages_unchanged':True,'other_archive_entries_unchanged':True,'other_objects_unchanged':True,'changed_storage_fields':changed_fields,'note':'A byte/object and text comparison; Pages rendering and the semantic correctness of shifted formatting still require inspection.'}

def main():
    p=argparse.ArgumentParser(); sub=p.add_subparsers(dest='op',required=True)
    for name in ('replace','insert','delete'):
        q=sub.add_parser(name); q.add_argument('source'); q.add_argument('output'); q.add_argument('--anchor',required=True)
        if name!='delete': q.add_argument('--text',required=True)
        if name=='insert': q.add_argument('--position',choices=['before','after'],required=True)
        q.add_argument('--record',required=True)
    v=sub.add_parser('verify'); v.add_argument('source'); v.add_argument('output'); v.add_argument('--record',required=True)
    a=p.parse_args()
    try:
        if a.op=='verify':
            print(json.dumps(verify(a.source,a.output,json.loads(Path(a.record).read_text())),ensure_ascii=False,indent=2)); return
        if len({str(Path(x).resolve()) for x in [a.source,a.output,a.record]})!=3: raise Error('source, output and record must be different paths')
        if Path(a.output).exists() or Path(a.record).exists(): raise Error('output or record already exists')
        doc,_=snapshot(a.source); text,i,anchor=locate(doc,a.anchor)
        if any(c in a.anchor for c in '\x04\x05\x0e\ufffc\n\r'): raise Error('anchor crosses a paragraph, attachment, or control character')
        new=getattr(a,'text',''); position=getattr(a,'position',None)
        if any(c in new for c in '\x04\x05\x0e\ufffc\n\r'): raise Error('new text cannot include paragraph, attachment, or control characters')
        if a.op!='delete' and not new: raise Error('new text must not be empty')
        start=i; end=i+len(anchor); replacement=pe.u16(new)
        if a.op=='insert': start=end if position=='after' else start; end=start
        if a.op=='delete': replacement=''
        out=Path(a.output); out.parent.mkdir(parents=True,exist_ok=True)
        record=Path(a.record); record.parent.mkdir(parents=True,exist_ok=True)
        fd,temp=tempfile.mkstemp(prefix='.pages-edit-',suffix='.pages',dir=out.parent); os.close(fd); os.unlink(temp)
        try:
            err=io.StringIO()
            with contextlib.redirect_stderr(err):
                report=doc.select('body').apply([(start,end,replacement)])
                if err.getvalue(): raise Error('editing reported: '+err.getvalue().strip())
                doc.save(temp)
                if err.getvalue(): raise Error('saving reported: '+err.getvalue().strip())
            spec={'operation':a.op,'anchor':a.anchor,'text':new,'position':position,'source_sha256':sha(a.source),'output_sha256':sha(temp),'utf16_start':start,'utf16_end':end,'report':report}
            result=verify(a.source,temp,spec)
            # Atomic no-clobber publication of the verified file and record.
            os.link(temp,out)
            try:
                with open(record,'x',encoding='utf-8') as f: json.dump(spec,f,ensure_ascii=False,indent=2)
            except BaseException:
                os.unlink(out); raise
        finally:
            if os.path.exists(temp): os.unlink(temp)
        print(json.dumps({'output':str(out),'record':str(record),'verification':result},ensure_ascii=False,indent=2))
    except (Error,ValueError,OSError,zipfile.BadZipFile) as e:
        print('ERROR: '+str(e),file=sys.stderr); sys.exit(1)
if __name__=='__main__': main()
