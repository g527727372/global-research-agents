#!/usr/bin/env python3
"""Check actual GTFS report contents: 0=no ERROR, 1=data/system errors, 2=unreadable report.

The validator process exit code reports execution success, not GTFS validity.
Warnings are retained and reported; they do not fail this explicitly ERROR-only gate.
"""
import argparse
from collections import Counter
import json
from pathlib import Path

def check(directory):
    directory=Path(directory)
    report=json.loads((directory/'report.json').read_text())
    system=json.loads((directory/'system_errors.json').read_text())
    if not isinstance(report,dict) or not isinstance(report.get('notices'),list):raise ValueError('Unexpected report.json schema')
    system_notices=system.get('notices') if isinstance(system,dict) else system
    if not isinstance(system_notices,list):raise ValueError('Unexpected system_errors.json schema')
    counts=Counter()
    for notice in report['notices']:
        if not isinstance(notice,dict) or notice.get('severity') not in ['ERROR','WARNING','INFO']:raise ValueError('Unrecognized notice severity')
        count=notice.get('totalNotices')
        if not isinstance(count,int) or isinstance(count,bool) or count<0:raise ValueError('Invalid notice count')
        counts[notice['severity']]+=count
    valid=counts['ERROR']==0 and not system_notices
    return (0 if valid else 1),{'accepted_by_error_gate':valid,'error_notices':counts['ERROR'],'warning_notices':counts['WARNING'],'info_notices':counts['INFO'],'system_notice_groups':len(system_notices),'scope':'This checks the pinned validator reports, not real-world transit quality or independent GTFS conformance.'}

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('directory',type=Path);args=parser.parse_args()
    try:code,result=check(args.directory)
    except (OSError,ValueError,TypeError,KeyError) as exc:code,result=2,{'accepted_by_error_gate':False,'error':str(exc)}
    print(json.dumps(result,indent=2));return code

if __name__=='__main__':raise SystemExit(main())
