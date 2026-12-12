#!/usr/bin/env python3
"""Read-only task selector for the local TODO.md snapshot."""
from pathlib import Path
import argparse
import re

root = Path(__file__).resolve().parents[2]
parser = argparse.ArgumentParser(description='Inspect local task readiness and prerequisites; verify current status on GitHub.')
parser.add_argument('--owner', choices=['A','B','C','all'], default='A')
parser.add_argument('--max-stage', choices=[f'M{i}' for i in range(7)], default='M4')
parser.add_argument('--id', help='Inspect one stable task ID')
args = parser.parse_args()
text = (root/'TODO.md').read_text(encoding='utf-8')
tasks = {}
for match in re.finditer(r'^### \[([ x])\] (\S+) · ([^\n]+)\n(.*?)(?=^### |^## |\Z)',text,re.M|re.S):
    tick, tid, title, body = match.groups()
    fields=dict(re.findall(r'^- ([^:\n]+): (.*)$',body,re.M))
    deps=[] if fields['Dependencies']=='NONE' else fields['Dependencies'].split(',')
    tasks[tid]=(title,fields,deps,body)

def sort_key(tid):
    _,f,_,_=tasks[tid]
    return (int(f['Stage'][1]), f['Priority'], tid[0], tuple(map(int,tid[1:].split('.'))))

def not_done(tid):
    return [d for d in tasks[tid][2] if tasks[d][1]['Status']!='DONE']

if args.id:
    if args.id not in tasks:parser.error(f'Unknown task ID {args.id}')
    title,f,deps,body=tasks[args.id]
    print(f'{args.id} · {title}')
    print('Dependencies: '+(', '.join(f'{d}={tasks[d][1]["Status"]}' for d in deps) or 'NONE'))
    print('Ready to claim: '+str(f['Status']=='TODO' and not not_done(args.id)))
    print(body.strip())
else:
    selected=sorted([tid for tid,(_,f,_,_) in tasks.items() if (args.owner=='all' or f['Owner']==args.owner) and int(f['Stage'][1])<=int(args.max_stage[1])],key=sort_key)
    ready=[tid for tid in selected if tasks[tid][1]['Status']=='TODO' and not not_done(tid)]
    print(f'Owner={args.owner}, max-stage={args.max_stage}, ready={len(ready)}')
    for tid in ready:
        title,f,_,_=tasks[tid]
        print(f'  {tid} [{f["Stage"]}/{f["Priority"]}] {title}')
    for status in ('IN_PROGRESS','BLOCKED'):
        ids=[tid for tid in selected if tasks[tid][1]['Status']==status]
        if ids:print(f'{status}: '+', '.join(ids))
    if not ready:
        unfinished=[tid for tid in selected if tasks[tid][1]['Status']=='TODO']
        for tid in unfinished:print(f'  waiting {tid}: '+', '.join(not_done(tid)))
    print('Read-only local snapshot: verify current Issues and claim through A, per AGENTS.md.')
