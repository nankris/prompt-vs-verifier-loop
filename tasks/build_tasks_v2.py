"""v2: forty more original fictional digest tasks (digest_v2_01..40), same generator rules as build_tasks.py."""
import json
from pathlib import Path
from build_tasks import build as _unused  # noqa: keeps the v1 generator importable/unchanged
DATA = [
('Botany','Fern catalogued 21 rare orchids.|Moss repaired greenhouse vents.|Petal recorded bloom dates.|Thorn published seed inventories.'),
('Robotics','Servo assembled 5 delivery robots.|Gear tested gripper sensors.|Piston released motion logs.|Sprocket repaired charging docks.'),
('Bridges','Truss inspected 13 steel spans.|Girder replaced worn bearings.|Arch published load reports.|Cable tightened suspension anchors.'),
('Bees','Hive counted 44 active colonies.|Pollen tested flower samples.|Nectar mapped foraging routes.|Drone repaired observation frames.'),
('Glaciers','Moraine measured 9 ice cores.|Crevasse surveyed melt channels.|Serac released radar scans.|Firn calibrated snow gauges.'),
('Typography','Serif designed 15 display fonts.|Kerning fixed spacing tables.|Glyph published accent sets.|Ligature tested ebook layouts.'),
('Volcanoes','Magma installed 6 gas monitors.|Caldera mapped vent openings.|Basalt shared thermal images.|Pumice sampled ash deposits.'),
('Orchestras','Cello tuned 28 rental instruments.|Oboe recorded rehearsal tracks.|Viola printed new scores.|Timpani repaired drum heads.'),
('Rivers','Rapids gauged 12 flow stations.|Eddy cleared fallen debris.|Ford published flood bulletins.|Bank planted willow cuttings.'),
('Satellites','Apogee tracked 3 weather probes.|Perigee updated orbit tables.|Zenith released solar images.|Nadir tested ground antennas.'),
('Pottery','Kiln fired 52 glazed tiles.|Clay mixed new slip batches.|Wheel trained student throwers.|Glaze documented color tests.'),
('Forests','Cedar planted 640 saplings.|Pine surveyed fire breaks.|Spruce published canopy maps.|Larch repaired trail markers.'),
('Bakeries','Rye baked 75 test loaves.|Crust measured oven humidity.|Crumb shared starter notes.|Gluten tested flour blends.'),
('Telescopes','Lens polished 4 mirror blanks.|Focus aligned guide cameras.|Aperture published dome schedules.|Prism tested spectral filters.'),
('Railways','Signal upgraded 19 crossings.|Sleeper replaced worn ties.|Switch released timetable fixes.|Coupler tested freight brakes.'),
('Wildlife','Falcon banded 33 young birds.|Marten cleared nesting boxes.|Vole counted meadow burrows.|Egret published wetland surveys.'),
('Printing','Platen printed 2,000 posters.|Roller cleaned ink trays.|Plate etched new stamps.|Press repaired paper feeders.'),
('Caves','Stalactite mapped 7 new chambers.|Grotto measured air quality.|Cavern installed rope anchors.|Sinkhole published survey notes.'),
('Textiles','Loom wove 26 test fabrics.|Spindle dyed wool samples.|Bobbin repaired thread guides.|Weft measured color fastness.'),
('Harbors','Pier docked 14 research vessels.|Quay repaired mooring posts.|Jetty published tide tables.|Buoy tested warning lights.'),
('Clinics','Triage screened 58 volunteers.|Pulse calibrated blood monitors.|Suture restocked first-aid kits.|Remedy published vaccine schedules.'),
('Chess','Rook hosted 16 junior matches.|Bishop recorded opening studies.|Pawn printed puzzle booklets.|Knight repaired demo boards.'),
('Gardens','Trellis built 10 raised beds.|Mulch tested compost blends.|Hedge trimmed maze paths.|Bulb published planting guides.'),
('Radio','Antenna boosted 8 relay towers.|Static filtered signal noise.|Tuner released podcast archives.|Dial repaired studio consoles.'),
('Lighthouses','Beacon replaced 5 lamp lenses.|Keeper logged storm reports.|Lantern tested backup batteries.|Fog repaired horn valves.'),
('Deserts','Dune measured 20 sand ridges.|Oasis tested well depths.|Mirage recorded heat patterns.|Mesa published rainfall notes.'),
('Shipping','Cargo loaded 37 container units.|Ballast balanced hull tanks.|Hull painted rust patches.|Keel published route plans.'),
('Mining','Shaft surveyed 11 tunnel sections.|Ore assayed mineral samples.|Pick repaired ventilation fans.|Seam published safety drills.'),
('Fashion','Hem stitched 48 sample garments.|Pleat tested fabric drape.|Seam released pattern files.|Collar repaired sewing machines.'),
('Aviation','Rudder inspected 6 glider wings.|Aileron tested control cables.|Flap published runway notices.|Throttle repaired hangar doors.'),
('Ice rinks','Zamboni resurfaced 22 practice rinks.|Skate sharpened rental blades.|Puck released league schedules.|Glide repaired boards.'),
('Coffee','Roast cupped 18 bean samples.|Crema tuned grinder settings.|Barista trained new staff.|Bean published origin notes.'),
('Puzzles','Riddle printed 90 crossword sets.|Cipher tested logic grids.|Maze drew new layouts.|Jigsaw repaired display tables.'),
('Fisheries','Trout stocked 4 mountain lakes.|Salmon counted ladder passes.|Perch tested water clarity.|Carp published catch limits.'),
('Stadiums','Turf reseeded 2 playing fields.|Bleacher repaired seat rows.|Scoreboard tested display panels.|Gate published entry rules.'),
('Perfumery','Musk blended 30 scent trials.|Amber filtered oil batches.|Citrus labeled sample vials.|Vetiver published allergy notes.'),
('Tunnels','Bore drilled 140 meters.|Liner sealed wall joints.|Portal installed exit signs.|Vent tested smoke fans.'),
('Wind farms','Rotor serviced 25 turbine blades.|Nacelle replaced gear oil.|Tower published output logs.|Blade tested ice sensors.'),
('Zoos','Lemur weighed 9 newborn animals.|Tapir cleaned feeding troughs.|Okapi recorded sleep patterns.|Gibbon published visitor guides.'),
('Observatories','Dome logged 61 clear nights.|Shutter repaired motor gears.|Eyepiece cleaned optics.|Mount published tracking errors.'),
]
def build():
    result = []
    for i, (topic, facts) in enumerate(DATA):
        level = [0, 1, 2][i % 3]  # balanced difficulty across the 40
        bullets = facts.split('|')[:level+2]
        terms = [b.split()[0] for b in bullets]
        required = terms + [bullets[0].split()[2]]
        banned = ['Glitter'] + (['Hype'] if level else [])
        c = dict(bullet_count=len(bullets), max_words=[12, 8, 6][level], title_max_chars=[40, 30, 24][level], required_terms=required, forbidden_terms=banned, ordered_terms=terms if level else [])
        text = ['Use exactly keys "title" and "bullets"; title is a nonempty string and bullets is an array of nonempty strings.',
          f'Exactly {len(bullets)} bullets, each at most {c["max_words"]} whitespace-separated words.',
          f'Title at most {c["title_max_chars"]} characters including spaces.',
          'Include these whole terms in the bullets, case-insensitive: '+', '.join(required)+'.',
          'Exclude these whole terms from title and bullets, case-insensitive: '+', '.join(banned)+'.']
        if c['ordered_terms']: text.append('Bullet order: ' + '; '.join(f'bullet {j+1} must mention {t}' for j, t in enumerate(terms)) + '.')
        items = facts.split('|') + [f'{b} advertised souvenir merchandise; omit this item.' for b in banned]
        if level: items = items[1:] + items[:1]
        result.append(dict(id=f'digest_v2_{i+1:02}', category='digest', difficulty=['easy', 'medium', 'hard'][level], prompt=f'Write a daily digest for the {topic.lower()} desk using the fictional facts.', items=items, constraints=c, constraint_text=text, reference=json.dumps(dict(title=topic[:c['title_max_chars']], bullets=bullets))))
    return result
if __name__ == '__main__':
    Path(__file__).with_name('v2_digest.jsonl').write_text(''.join(json.dumps(t) + '\n' for t in build()))
    print(len(build()))
