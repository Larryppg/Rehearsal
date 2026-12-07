#!/usr/bin/env python3
"""Validate the documentation starter kit, not the not-yet-implemented application."""
from pathlib import Path
import copy
import json
import re
import sys
from collections import Counter
from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[2]
FIX = ROOT / 'src/tests/fixtures'

def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))

def require(condition, message):
    if not condition:
        raise AssertionError(message)

schema = read_json(ROOT / 'src/packages/contracts/schema.json')
Draft202012Validator.check_schema(schema)

def validator(name):
    return Draft202012Validator({**schema, '$ref': '#/$defs/' + name}, format_checker=FormatChecker())

def validate(name, value):
    validator(name).validate(value)

bundle = read_json(FIX / 'session_simulation.json')
validate('FixtureBundle', bundle)
for filename, name in [('observation.json','Observation'),('public_view.json','PublicView'),('proposal.json','Proposal')]:
    validate(name, read_json(FIX / filename))
negative = read_json(FIX / 'invalid_contracts.json')['cases']
for case in negative:
    require(not validator(case['type']).is_valid(case['value']), f"negative fixture accepted: {case['id']}")
print(f'PASS schema: {len(schema["$defs"])} definitions; 4 positive fixture files and {len(negative)} negative cases')

p = bundle['plan']
claims = {x['id']:x for x in p['claims']}
members = {x['id']:x for x in p['members']}
segments = {x['id']:x for x in p['segments']}
require(len(claims)==len(p['claims']) and len(members)==len(p['members']) and len(segments)==len(p['segments']), 'duplicate plan ID')
require(sum(x['target_ms'] for x in members.values())==p['total_ms'], 'plan budget mismatch')
require(all(x['min_ms']<=x['target_ms'] for x in members.values()), 'minimum budget > target')
positions={}
for i, seg in enumerate(p['segments']):
    require(seg['order']==i and seg['speaker_id'] in members, 'segment order/owner')
    fulls=[v for v in seg['variants'] if v['kind']=='full']
    require(len(fulls)==1 and fulls[0]['status']=='APPROVED', 'full variant approval')
    mandatory={cid for cid in seg['claim_ids'] if claims[cid]['mandatory']}
    for vi,v in enumerate(seg['variants']):
        included=[b['claim_id'] for b in v['blocks'] if b['claim_id'] is not None]
        require(len(included)==len(set(included)), 'claim duplicate in variant')
        require(set(included)<=set(seg['claim_ids']), 'variant claim not owned')
        if v['status']=='APPROVED':
            require(mandatory<=set(included) and v['reviewed_by'] and v['reviewed_at'], 'mandatory/approval missing')
    for k,b in enumerate(fulls[0]['blocks']):
        if b['claim_id'] is not None:
            require(b['claim_id'] not in positions,'claim assigned twice')
            positions[b['claim_id']]=(i,k)
    require(set(seg['claim_ids'])=={b['claim_id'] for b in fulls[0]['blocks'] if b['claim_id']}, 'full variant incomplete')
require(set(positions)==set(claims), 'unassigned claim')
for cid,cl in claims.items():
    for dep in cl['requires']:
        require(dep in positions and positions[dep]<positions[cid], 'prerequisite not earlier')
# Minimal sample replay only. Production reducer is A03/A04, not this checker.
state=copy.deepcopy(bundle['initial_snapshot'])
for i,ev in enumerate(bundle['events'],1):
    require(ev['seq']==i, 'fixture event gap')
    require(ev['source']=='SIMULATION','fixture event not explicitly simulated')
    require(ev['clock']['elapsed_ms']==ev['t_session_ms'],'fixture clock mismatch')
    require(sum(ev['clock']['used_ms'].values())==ev['t_session_ms'],'fixture used time mismatch')
    if ev['type']=='session.created':
        state=copy.deepcopy(ev['payload']['snapshot'])
    elif ev['type']=='session.phase':
        state.update(ev['payload'])
        if state['phase']=='RUNNING':state['identity_state']='ACTIVE'
    elif ev['type']=='coverage.changed':
        state['coverage'][ev['payload']['claim_id']]=copy.deepcopy(ev['payload']['record'])
    elif ev['type']=='speech.final':
        c=ev['payload']['chunk'];require(c['kind']=='final' and c['active_speech_ms']<=c['end_ms']-c['start_ms'],'invalid final')
    else:
        raise AssertionError('Sample replay checker does not implement this event: '+ev['type'])
    state.update(seq=ev['seq'],state_rev=ev['state_rev'],elapsed_ms=ev['clock']['elapsed_ms'],used_ms=ev['clock']['used_ms'])
require(state==bundle['expected_snapshot'],'sample replay expectation differs')
validate('SessionSnapshot',state)
for snap in [bundle['initial_snapshot'],state]:
    require(sum(snap['budget_ms'].values())+snap['reserve_ms']==p['total_ms'],'snapshot budget mismatch')
    require(set(snap['budget_ms'])==set(members),'snapshot missing member')
for case in read_json(FIX/'eta_cases.json')['cases']:
    duration=round(60000*sum(case['units'][k]/case['pace'][k] for k in ('zh','en')))
    require(duration==case['expected_eta_ms'] and case['budget_ms']-duration==case['expected_slack_ms'],'ETA arithmetic case mismatch')
sc=read_json(FIX/'scheduler_cases.json')
require(sc['source']=='SIMULATION' and len(sc['cases'])==20 and len({x['id'] for x in sc['cases']})==20,'scheduler case inventory')
print('PASS fixture semantics: budget/claim DAG, sample replay, 3 ETA arithmetic cases; 20 scheduler vectors inventoried (solver not implemented)')

# Read the sole authoritative task status file; no duplicate state store.
text=(ROOT/'TODO.md').read_text(encoding='utf-8')
tasks={}
required=['Task ID','Owner','Priority','Stage','Status','Dependencies','Objective','必读文档','允许修改的文件','实现要求','设计约束','输入与输出','异常处理','测试命令','验收标准','失败后的备选方案','交付物','后续关联任务']
for m in re.finditer(r'^### \[([ x])\] (\S+) · ([^\n]+)\n(.*?)(?=^### |^## |\Z)',text,re.M|re.S):
    tick,tid,title,body=m.groups()
    fields=dict(re.findall(r'^- ([^:\n]+): (.*)$',body,re.M))
    require(tid not in tasks and all(fields.get(k) for k in required),f'missing or duplicate task fields: {tid}')
    require(fields['Task ID']==tid and fields['Owner']==tid[0],f'task identity/owner mismatch: {tid}')
    require(fields['Status'] in ('TODO','IN_PROGRESS','BLOCKED','DONE') and (tick=='x')==(fields['Status']=='DONE'),f'task checkbox mismatch: {tid}')
    require(re.fullmatch(r'M[0-6]',fields['Stage']) is not None,f'invalid stage: {tid}')
    deps=[] if fields['Dependencies']=='NONE' else fields['Dependencies'].split(',')
    tasks[tid]=(fields,deps)
original={f'{letter}{i:02}' for letter,n in [('A',21),('B',9),('C',13)] for i in range(1,n+1)}
require(original<=set(tasks),'original task IDs not preserved')
for tid,(f,deps) in tasks.items():
    require(set(deps)<=set(tasks),f'unknown dependency: {tid}')
    if f['Owner']=='A' and int(f['Stage'][1])<=4:
        require(all(tasks[d][0]['Owner']=='A' and int(tasks[d][0]['Stage'][1])<=int(f['Stage'][1]) for d in deps), f'MVP task depends on later/other owner: {tid}')
    if f['Status']=='DONE':require(all(tasks[d][0]['Status']=='DONE' for d in deps),f'DONE with incomplete dependency: {tid}')
visiting=set();visited=set();order=[]
def visit(tid):
    require(tid not in visiting,f'dependency cycle at {tid}')
    if tid in visited:return
    visiting.add(tid)
    for d in tasks[tid][1]:visit(d)
    visiting.remove(tid);visited.add(tid);order.append(tid)
for tid in tasks:visit(tid)
core={tid for tid,(f,_) in tasks.items() if f['Owner']=='A' and int(f['Stage'][1])<=4}
def ancestors(tid):
    out=set()
    for d in tasks[tid][1]:out|={d}|ancestors(d)
    return out
require(core<=ancestors('A21')|{'A21'},'M4 A21 misses a mainline task')
print(f'PASS TODO: {len(tasks)} tasks, all {len(original)} original IDs, acyclic, {len(core)} A-only M0–M4 tasks; A21 covers mainline')
print('  stage counts:', dict(sorted(Counter(f['Stage'] for f,_ in tasks.values()).items())))

for req in ['README.md','src/README.md','product/README.md','AGENTS.md','TODO.md','PROGRESS.md','.env.example','.gitignore','docs/BUSINESS_LOGIC.md','docs/FAILURE_POLICY.md','docs/TESTING.md']:
    require((ROOT/req).is_file() and (ROOT/req).stat().st_size>0,f'missing {req}')
links=0
for path in sorted([*ROOT.glob('*.md'), *(ROOT/'docs').rglob('*.md'),
                    *(ROOT/'product').rglob('*.md'), ROOT/'src'/'README.md']):
    content=path.read_text(encoding='utf-8')
    for dest in re.findall(r'\[[^\]\n]*\]\(([^)\n]+)\)',content):
        if dest.startswith(('http:','https:','#','mailto:')):continue
        # Markdown links only, not future filenames in code fences.
        dest=dest.split('#')[0]
        require((path.parent/dest).exists(),f'broken local link: {path.relative_to(ROOT)} → {dest}')
        links+=1
print(f'PASS required files and {links} local Markdown links')
print('PASS documentation bundle validation ONLY. No ASR, application, network, optimizer implementation, or device testing was performed.')
