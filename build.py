import json, re, shutil
from pathlib import Path
from datetime import datetime
root=Path(__file__).resolve().parent
out=root/'public'; out.mkdir(exist_ok=True)
shutil.copyfile(root/'index.html',out/'index.html')
tracks={'spa':'Spa-Francorchamps','barcelona':'Barcelona','nurburgring':'Nürburgring GP','nurburgring_24h':'Nürburgring 24h','brands_hatch':'Brands Hatch','mount_panorama':'Mount Panorama','laguna_seca':'Laguna Seca','paul_ricard':'Paul Ricard','watkins_glen':'Watkins Glen','cota':'Circuit of the Americas','red_bull_ring':'Red Bull Ring','oulton_park':'Oulton Park','donington':'Donington Park','kyalami':'Kyalami'}
sessions=[]
for p in sorted((root/'results').glob('*.json'),reverse=True):
    try:
        j=json.loads(p.read_bytes()); match=re.fullmatch(r'(\d{6})_(\d{6})_([A-Za-z0-9]+)\.json',p.name)
        if not match or not j.get('laps'): continue
        dt=datetime.strptime(match[1]+match[2],'%y%m%d%H%M%S')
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
        raw=j.get('sessionType') or match[3]; typ='Practice' if raw in ('FP','P') else 'Qualifying' if raw.startswith('Q') else 'Race' if raw.startswith('R') else raw
        track=j.get('trackName','Unknown circuit'); sessions.append({'date':f'{dt.day} {dt:%B %Y} · {dt:%H:%M:%S} (file timestamp)','track':tracks.get(track,track.replace('_',' ').title()),'server':j.get('serverName',''),'type':typ,'demo':False,'drivers':list(groups.values())})
    except (ValueError,KeyError,TypeError,AttributeError) as e: print(f'Skipping {p.name}: {e}')
(out/'session-archive.json').write_text(json.dumps(sessions,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
print(f'Published {len(sessions)} sessions')
