import json, re, shutil
from pathlib import Path
from datetime import datetime
root=Path(__file__).resolve().parent
out=root/'public'; out.mkdir(exist_ok=True)
shutil.copyfile(root/'index.html',out/'index.html')
tracks={'spa':'Spa-Francorchamps','barcelona':'Barcelona','nurburgring':'Nürburgring GP','nurburgring_24h':'Nürburgring 24h','brands_hatch':'Brands Hatch','mount_panorama':'Mount Panorama','laguna_seca':'Laguna Seca','paul_ricard':'Paul Ricard','watkins_glen':'Watkins Glen','cota':'Circuit of the Americas','red_bull_ring':'Red Bull Ring','oulton_park':'Oulton Park','donington':'Donington Park','kyalami':'Kyalami'}
sessions=[]
events={}
def session_type(raw):
    raw=str(raw).upper()
    return 'Practice' if raw.startswith(('FP','P')) else 'Qualifying' if raw.startswith('Q') else 'Race' if raw.startswith('R') else raw

for p in sorted((root/'results').glob('*.json')):
    try:
        j=json.loads(p.read_bytes()); match=re.fullmatch(r'(\d{6})_(\d{6})_([A-Za-z0-9]+)\.json',p.name)
        if not match: continue
        dt=datetime.strptime(match[1]+match[2],'%y%m%d%H%M%S')
        raw=j.get('sessionType') or match[3]; typ=session_type(raw)
        track=j.get('trackName','Unknown circuit'); server=j.get('serverName','')
        idx=j.get('sessionIndex'); weekend=j.get('raceWeekendIndex'); k=(server,track)
        prev=events.get(k)
        # Indexes can repeat after a restart; only join consecutive advancing sessions.
        same=(prev is not None and isinstance(idx,int) and isinstance(prev['idx'],int)
              and weekend is not None and weekend==prev['weekend'] and idx==prev['idx']+1
              and 0 <= (dt-prev['dt']).total_seconds() <= 12*3600
              and {'Practice':0,'Qualifying':1,'Race':2}.get(typ,-1)>= {'Practice':0,'Qualifying':1,'Race':2}.get(prev['type'],99))
        event=prev['event'] if same else p.stem
        events[k]={'idx':idx,'weekend':weekend,'dt':dt,'type':typ,'event':event}
        if not j.get('laps'): continue
        groups={}; entries={}; identities={}
        for line in j['sessionResult']['leaderBoardLines']:
            car=line['car']; model=car.get('carModel')
            for i,d in enumerate(car.get('drivers',[])):
                name=' '.join(filter(None,[d.get('firstName'),d.get('lastName')])) or d.get('shortName') or 'Unknown driver'
                ident=d.get('playerId') or name
                driver=identities.setdefault(ident,f'driver-{len(identities)}')
                source=(car['carId'],i); key=f'{driver}:{model}' if model is not None else f'{driver}:unknown-{source}'
                if key not in groups: groups[key]={'id':key,'driverKey':driver,'name':name,'model':model,'number':car.get('raceNumber'),'laps':[]}
                elif groups[key]['number']!=car.get('raceNumber'): groups[key]['number']=None
                entries[source]=key
        for l in j['laps']:
            source=(l['carId'],l.get('driverIndex',0)); key=entries.get(source,f'unmatched:{source}')
            if key not in groups: groups[key]={'id':key,'name':f'Car {source[0]} / driver {source[1]}','model':None,'laps':[]}
            groups[key]['laps'].append({'time':l.get('laptime',l.get('lapTime')),'splits':l.get('splits',[]),'valid':l.get('isValidForBest') in (True,1)})
        sessions.append({'eventId':event,'sessionId':p.stem,'sessionCode':str(raw),'sessionIndex':idx,'raceWeekendIndex':weekend,'date':f'{dt.day} {dt:%B %Y} · {dt:%H:%M:%S} (file timestamp)','track':tracks.get(track,track.replace('_',' ').title()),'server':server,'type':typ,'demo':False,'drivers':list(groups.values())})
    except (ValueError,KeyError,TypeError,AttributeError) as e: print(f'Skipping {p.name}: {e}')
(out/'session-archive.json').write_text(json.dumps(list(reversed(sessions)),ensure_ascii=False,separators=(',',':')),encoding='utf-8')
print(f'Published {len(sessions)} sessions')
