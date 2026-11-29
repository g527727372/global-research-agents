#!/usr/bin/env python3
"""Replay GTFS issue 1111 using pinned official images and original CC0 inputs.

Python standard library + Docker only. Never mounts credentials or the source
checkout; every validation is offline, unprivileged, bounded and disposable.
"""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import time
import uuid
from generate_fixture import generate

IMAGES={
 'amd64':'ghcr.io/mobilitydata/gtfs-validator@sha256:25861fd226e9c8ffd8cb8d0489a0a9a854f6f8c285dcfd081359164eefa273c6',
 'arm64':'ghcr.io/mobilitydata/gtfs-validator@sha256:3dec4f287f218fa4014b53c98dcdefc6ad13f4f9a71787c28dab93f714c485b1',
}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--platform',choices=['amd64','arm64'],default='arm64' if platform.machine().lower() in ['arm64','aarch64'] else 'amd64')
    parser.add_argument('--case-timeout',type=int,default=90)
    parser.add_argument('--offline',action='store_true',help='Refuse to pull a missing image.')
    args=parser.parse_args()
    if not hasattr(os,'getuid'):parser.error('This experiment supports Linux/macOS Docker clients; Windows has not been tested.')
    out=args.output.resolve()
    if out.exists() and any(out.iterdir()):parser.error('Use a fresh empty output directory to prevent stale reports.')
    out.mkdir(parents=True,exist_ok=True)
    if ',' in str(out):parser.error('Use an output path without commas (Docker --mount CSV syntax).')
    fixture=out/'input with spaces';manifest=generate(fixture);logs=out/'logs';logs.mkdir()
    image=IMAGES[args.platform]
    report={'experiment':'gtfs-validator-issue-1111','upstream_release':'v8.0.1','image':image,'platform':'linux/'+args.platform,'python':sys.version,'host_platform':platform.platform(),'input_manifest':manifest,'cases':[],'checks':[],'scope':'Actual executions by one Codex operator. No external independent owner review, upstream fix or macOS original-environment replay is claimed.'}
    def command(name,argv,timeout=90):
        start=time.monotonic()
        try:
            result=subprocess.run(argv,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout)
            code=result.returncode;stdout=result.stdout;stderr=result.stderr
        except subprocess.TimeoutExpired as exc:
            stdout=exc.stdout or b'';stderr=(exc.stderr or b'')+b'\nEXPERIMENT TIMEOUT\n';code=124
        (logs/(name+'.stdout.txt')).write_bytes(stdout);(logs/(name+'.stderr.txt')).write_bytes(stderr)
        row={'name':name,'command':argv,'exit_code':code,'wall_seconds':round(time.monotonic()-start,6),'stdout_sha256':hashlib.sha256(stdout).hexdigest(),'stderr_sha256':hashlib.sha256(stderr).hexdigest()}
        return row
    inspected=subprocess.run(['docker','image','inspect',image],capture_output=True,text=True)
    if inspected.returncode:
        if args.offline:raise SystemExit('Pinned image is not local; omit --offline to pull it.')
        pulled=command('image-pull',['docker','pull',image],timeout=600)
        if pulled['exit_code']:raise SystemExit('Image pull failed; inspect logs/image-pull.stderr.txt.')
        inspected=subprocess.run(['docker','image','inspect',image],capture_output=True,text=True,check=True)
    info=json.loads(inspected.stdout)[0]
    report['image_metadata']={k:info.get(k) for k in ['Id','RepoDigests','Architecture','Os','Created','Size']}
    report['entrypoint']=info['Config'].get('Entrypoint');report['image_labels']=info['Config'].get('Labels')
    version=subprocess.run(['docker','version','--format','{{json .}}'],capture_output=True,text=True,check=True)
    report['docker_version']=json.loads(version.stdout)
    def check(name,ok,details=None):
        report['checks'].append({'name':name,'passed':bool(ok),'details':details})
        (out/'results.json').write_text(json.dumps(report,indent=2)+'\n')
        if not ok:raise AssertionError(name+': '+str(details))
    def docker(name,extra,mounts=()):
        container='osa-gtfs-'+uuid.uuid4().hex[:16]
        argv=['docker','run','--rm','--name',container,'--platform','linux/'+args.platform,'--network','none','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges','--pids-limit','256','--cpus','2','--memory','2g','--user',str(os.getuid())+':'+str(os.getgid()),'--tmpfs','/tmp:rw,nosuid,nodev,size=268435456','--env','JAVA_TOOL_OPTIONS=-XX:ActiveProcessorCount=2 -Xmx1g -Duser.home=/tmp']
        for mount in mounts:argv+=['--mount',mount]
        argv+=[image,*extra]
        row=command(name,argv,args.case_timeout)
        if row['exit_code']==124:subprocess.run(['docker','rm','-f',container],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        report['cases'].append(row);(out/'results.json').write_text(json.dumps(report,indent=2)+'\n');return row
    help_result=docker('help',['--help'])
    check('Pinned image starts the validator and prints CLI help',help_result['exit_code']==0)
    noargs=docker('legacy-no-validator-arguments',[])
    check('Old bare-container invocation does not silently validate data',noargs['exit_code']!=0,{'exit_code':noargs['exit_code']})
    nested=docker('legacy-nested-java-command',['java','-jar','gtfs-validator-v-snapshot_cli.jar'])
    check('Do not pass a second java invocation to the image ENTRYPOINT',nested['exit_code']!=0,{'exit_code':nested['exit_code']})
    def summarize(directory):
        data=json.loads((directory/'report.json').read_text());notices=data['notices']
        if not isinstance(notices,list):raise TypeError('Unexpected report notice schema.')
        counts=Counter();normalized=[]
        for n in notices:
            severity=str(n['severity']).upper();count=int(n.get('totalNotices',len(n.get('sampleNotices',[]))))
            counts[severity]+=count;normalized.append({'code':n['code'],'severity':severity,'totalNotices':count})
        errors=json.loads((directory/'system_errors.json').read_text());system=errors.get('notices',[]) if isinstance(errors,dict) else errors
        return {'severity_counts':dict(counts),'notices':sorted(normalized,key=lambda n:(n['code'],n['severity'])),'system_notices':system,'html_report_exists':(directory/'report.html').is_file(),'report_sha256':hashlib.sha256((directory/'report.json').read_bytes()).hexdigest()}
    def validate(name,input_name):
        dest=out/name;dest.mkdir()
        row=docker(name,['-i','/inputs/'+input_name,'-o','/outputs'],[f'type=bind,source={fixture},target=/inputs,readonly',f'type=bind,source={dest},target=/outputs'])
        if (dest/'report.json').is_file():row['report']=summarize(dest)
        return row
    valid=validate('valid-output-with-spaces','valid.zip')
    check('Valid synthetic feed is fully validated offline',valid['exit_code']==0 and 'report' in valid,valid)
    check('Valid feed produces JSON and HTML with no ERROR notices or system errors',valid['report']['severity_counts'].get('ERROR',0)==0 and not valid['report']['system_notices'] and valid['report']['html_report_exists'],valid['report'])
    broken=validate('invalid-missing-stops-output','invalid-missing-stops.zip')
    check('Broken feed is detected from report contents',bool(broken.get('report',{}).get('severity_counts',{}).get('ERROR',0)) or bool(broken.get('report',{}).get('system_notices')),broken)
    repeated=validate('valid-repeated-output','valid.zip')
    check('Fresh repeat agrees on semantic notices',repeated['exit_code']==0 and repeated.get('report',{}).get('notices')==valid['report']['notices'] and not repeated['report']['system_notices'],repeated.get('report'))
    check('Input ZIP bytes remain unchanged under read-only mounts',all(hashlib.sha256((fixture/name).read_bytes()).hexdigest()==record['sha256'] for name,record in manifest['files'].items()))
    wrapper=Path(__file__).with_name('validate_feed.py')
    good=command('wrapper-valid',[sys.executable,str(wrapper),str(fixture/'valid.zip'),str(out/'wrapper valid output'),'--offline'],args.case_timeout)
    bad=command('wrapper-invalid',[sys.executable,str(wrapper),str(fixture/'invalid-missing-stops.zip'),str(out/'wrapper invalid output'),'--offline'],args.case_timeout)
    missing=command('wrapper-missing-input',[sys.executable,str(wrapper),str(fixture/'does-not-exist.zip'),str(out/'wrapper missing output'),'--offline'],args.case_timeout)
    stale=command('wrapper-stale-output',[sys.executable,str(wrapper),str(fixture/'valid.zip'),str(out/'wrapper valid output'),'--offline'],args.case_timeout)
    report['wrapper_cases']=[good,bad,missing,stale]
    check('Portable wrapper accepts valid data and rejects invalid data despite upstream exit zero',good['exit_code']==0 and bad['exit_code']==1,{'valid':good['exit_code'],'invalid':bad['exit_code']})
    check('Missing input and stale output fail before a new validation',missing['exit_code']==2 and stale['exit_code']==2,{'missing_input':missing['exit_code'],'stale_output':stale['exit_code']})
    check('Every validator invocation stays within declared isolation and resource limits',all('--network' in c['command'] and '--read-only' in c['command'] and '--cpus' in c['command'] and '--memory' in c['command'] for c in report['cases']))
    report['invalid_feed_exit_code']=broken['exit_code'];report['passed']=True
    (out/'results.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'passed':True,'checks':report['checks'],'valid_notices':valid['report']['notices'],'invalid_notices':broken['report']['notices'],'invalid_feed_exit_code':broken['exit_code'],'results':str(out/'results.json')},indent=2))

if __name__=='__main__':main()
