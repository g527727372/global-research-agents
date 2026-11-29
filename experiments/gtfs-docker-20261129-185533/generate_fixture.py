#!/usr/bin/env python3
"""Generate original CC0 synthetic GTFS inputs with reproducible ZIP metadata."""
import hashlib
import json
from pathlib import Path
import zipfile

def generate(directory):
    directory=Path(directory);directory.mkdir(parents=True,exist_ok=True)
    files={
      'agency.txt':'agency_id,agency_name,agency_url,agency_timezone\nSYNTH,Synthetic Example Transit,https://example.org,Etc/UTC\n',
      'stops.txt':'stop_id,stop_name,stop_lat,stop_lon,location_type,wheelchair_boarding\nA,Synthetic Stop A,37.0,-122.0,0,1\nB,Synthetic Stop B,37.01,-122.0,0,1\n',
      'routes.txt':'route_id,agency_id,route_short_name,route_long_name,route_type\nR,SYNTH,1,Synthetic Test Route,3\n',
      'trips.txt':'route_id,service_id,trip_id,direction_id,wheelchair_accessible\nR,DAILY,T,0,1\n',
      'stop_times.txt':'trip_id,arrival_time,departure_time,stop_id,stop_sequence,pickup_type,drop_off_type\nT,08:00:00,08:00:00,A,1,0,0\nT,08:05:00,08:05:00,B,2,0,0\n',
      'calendar.txt':'service_id,monday,tuesday,wednesday,thursday,friday,saturday,sunday,start_date,end_date\nDAILY,1,1,1,1,1,1,1,20260101,20271231\n',
      'feed_info.txt':'feed_publisher_name,feed_publisher_url,feed_lang,feed_start_date,feed_end_date,feed_version\nSynthetic Example Publisher,https://example.org,en,20260101,20271231,original-cc0-1\n',
    }
    manifest={'license':'CC0-1.0','provenance':'Original invented transit data; no real agency, timetable or upstream feed is redistributed.','files':{}}
    for name,missing in [('valid.zip',None),('invalid-missing-stops.zip','stops.txt')]:
        target=directory/name
        with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as archive:
            for key,value in sorted(files.items()):
                if key==missing:continue
                entry=zipfile.ZipInfo(key,(1980,1,1,0,0,0));entry.compress_type=zipfile.ZIP_DEFLATED;entry.external_attr=0o644<<16
                archive.writestr(entry,value.encode(),compresslevel=9)
        manifest['files'][name]={'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'bytes':target.stat().st_size,'intentionally_missing':missing}
    (directory/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    return manifest

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('directory');args=parser.parse_args()
    print(json.dumps(generate(args.directory),indent=2))
