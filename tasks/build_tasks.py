"""Build twenty original fictional digest tasks; no external data needed."""
import json
from pathlib import Path
# Each row supplies a distinct newsroom and four concise factual reference bullets.
DATA = [
('Wetlands','Marsh mapped 14 nesting sites.|Reed restored two ponds.|Heron counted migrating birds.|Sedge published habitat maps.'),
('Transit','Metro added 6 evening trains.|Tram reopened the east platform.|Ferry installed ticket readers.|Rail tested accessible gates.'),
('Archives','Folio scanned 23 historic maps.|Ledger repaired damaged bindings.|Quill indexed oral histories.|Vellum published catalog corrections.'),
('Astronomy','Nova detected 4 variable stars.|Pulsar calibrated telescope mirrors.|Orbit released sky images.|Comet measured dust spectra.'),
('Libraries','Shelf loaned 80 science kits.|Page extended weekend hours.|Spine added tactile signs.|Index translated reading guides.'),
('Agriculture','Sprout tested 7 drought varieties.|Loam measured soil moisture.|Tiller shared irrigation schedules.|Furrow repaired weather sensors.'),
('Water','Brook inspected 16 treatment filters.|Delta replaced leaking valves.|Creek published reservoir readings.|Estuary sampled coastal salinity.'),
('Museums','Mosaic restored 11 ceramic bowls.|Fresco cataloged bronze tools.|Gallery installed humidity monitors.|Curator translated exhibit labels.'),
('Energy','Volt connected 9 storage units.|Ampere repaired grid sensors.|Watt published demand forecasts.|Joule tested turbine bearings.'),
('Accessibility','Braille translated 18 station maps.|Caption improved lecture transcripts.|Tactile installed raised markers.|Ramp audited library entrances.'),
('Seismology','Tremor deployed 24 ground sensors.|Fault revised shaking maps.|Crust shared calibration logs.|Mantle tested backup telemetry.'),
('Oceans','Coral surveyed 35 reef sections.|Kelp measured oxygen levels.|Tide released buoy records.|Lagoon restored monitoring stations.'),
('Recycling','Sorter recovered 42 aluminum panels.|Baler improved glass separation.|Compost measured organic waste.|Reuse repaired collection bins.'),
('Weather','Nimbus launched 8 research balloons.|Cirrus corrected rainfall records.|Stratus tested radar alignment.|Gale published wind measurements.'),
('Acoustics','Echo measured 13 concert halls.|Sonar calibrated underwater microphones.|Resonance released frequency tables.|Decibel repaired vibration sensors.'),
('Cartography','Atlas mapped 27 mountain trails.|Contour corrected elevation markers.|Meridian published boundary updates.|Compass verified coordinate conversions.'),
('Food research','Grain tested 19 storage methods.|Yeast measured fermentation temperatures.|Brine published preservation results.|Starch calibrated moisture meters.'),
('Materials','Alloy tested 31 bridge samples.|Polymer measured coating durability.|Ceramic released fracture images.|Fiber documented tensile results.'),
('Conservation','Badger tagged 12 rescued animals.|Otter restored riverside shelters.|Lynx published tracking records.|Stoat repaired camera traps.'),
('Public clocks','Pendulum repaired 17 tower clocks.|Quartz synchronized station displays.|Escapement documented gear wear.|Sundial published maintenance schedules.'),
]

def build():
    result=[]
    for i,(topic, facts) in enumerate(DATA):
        level = 0 if i<6 else 1 if i<12 else 2
        bullets=facts.split('|')[:level+2]
        terms=[b.split()[0] for b in bullets]
        required=terms+[bullets[0].split()[2]]
        banned=['Glitter'] + (['Hype'] if level else [])
        c=dict(bullet_count=len(bullets), max_words=[12,8,6][level], title_max_chars=[40,30,24][level], required_terms=required, forbidden_terms=banned, ordered_terms=terms if level else [])
        text=['Use exactly keys "title" and "bullets"; title is a nonempty string and bullets is an array of nonempty strings.',
          f'Exactly {len(bullets)} bullets, each at most {c["max_words"]} whitespace-separated words.',
          f'Title at most {c["title_max_chars"]} characters including spaces.',
          'Include these whole terms in the bullets, case-insensitive: '+', '.join(required)+'.',
          'Exclude these whole terms from title and bullets, case-insensitive: '+', '.join(banned)+'.']
        if c['ordered_terms']: text.append('Bullet order: '+ '; '.join(f'bullet {j+1} must mention {t}' for j,t in enumerate(terms))+'.')
        items=facts.split('|')+[f'{b} advertised souvenir merchandise; omit this item.' for b in banned]
        # Deliberately shuffle source order on harder tasks; contract order remains explicit.
        if level: items=items[1:]+items[:1]
        result.append(dict(id=f'digest_new_{i+1:02}',category='digest',difficulty=['easy','medium','hard'][level],prompt=f'Write a daily digest for the {topic.lower()} desk using the fictional facts.',items=items,constraints=c,constraint_text=text,reference=json.dumps(dict(title=topic,bullets=bullets))))
    return result
if __name__=='__main__':
    Path(__file__).with_name('new_digest.jsonl').write_text(''.join(json.dumps(t)+'\n' for t in build()))
