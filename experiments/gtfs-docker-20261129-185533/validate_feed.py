#!/usr/bin/env python3
"""Validate one local GTFS ZIP with the pinned image and check report contents.

Python + Docker. 0=no ERROR, 1=reported data/system errors, 2=execution failure.
Only the input's parent and a new output directory are mounted into the container.
"""
import argparse
import os
from pathlib import Path
import platform
import subprocess
import uuid
from check_report import check
from replay import IMAGES

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('input',type=Path);parser.add_argument('output',type=Path);parser.add_argument('--timeout',type=int,default=90);parser.add_argument('--offline',action='store_true');args=parser.parse_args()
    if not hasattr(os,'getuid'):parser.error('Tested on Linux; Windows is not supported by this wrapper.')
    source=args.input.resolve();output=args.output.resolve()
    if not source.is_file():parser.error('Input ZIP does not exist.')
    if output.exists() and any(output.iterdir()):parser.error('Output must be new or empty; stale reports cannot be reused.')
    if any(',' in str(p) for p in [source.parent,output]):parser.error('Docker --mount paths must not contain commas.')
    output.mkdir(parents=True,exist_ok=True)
    arch='arm64' if platform.machine().lower() in ['arm64','aarch64'] else 'amd64';image=IMAGES[arch]
    if subprocess.run(['docker','image','inspect',image],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode:
        if args.offline:parser.error('The pinned image is not local; omit --offline to allow its download.')
        if subprocess.run(['docker','pull',image],timeout=600).returncode:return 2
    name='osa-gtfs-'+uuid.uuid4().hex[:16]
    cmd=['docker','run','--rm','--name',name,'--platform','linux/'+arch,'--network','none','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges','--pids-limit','256','--cpus','2','--memory','2g','--user',str(os.getuid())+':'+str(os.getgid()),'--tmpfs','/tmp:rw,nosuid,nodev,size=268435456','--env','JAVA_TOOL_OPTIONS=-XX:ActiveProcessorCount=2 -Xmx1g -Duser.home=/tmp','--mount',f'type=bind,source={source.parent},target=/inputs,readonly','--mount',f'type=bind,source={output},target=/outputs',image,'-i','/inputs/'+source.name,'-o','/outputs']
    try:result=subprocess.run(cmd,timeout=args.timeout)
    except subprocess.TimeoutExpired:
        subprocess.run(['docker','rm','-f',name],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);return 2
    if result.returncode:return 2
    try:code,report=check(output)
    except (OSError,ValueError,TypeError,KeyError) as exc:
        import json;print(json.dumps({'accepted_by_error_gate':False,'error':str(exc)}));return 2
    import json;print(json.dumps(report,indent=2));return code

if __name__=='__main__':raise SystemExit(main())
