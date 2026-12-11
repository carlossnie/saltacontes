"""Project the real map of Catalonia (ICGC boundaries pinned in frontend/mapa/data/) to SVG paths for the videos.

Writes video/src/mapa/geo.json: for each municipality its path, centroid and comarca; for each comarca its
outline and Matxa voice zone. Also copies the EMEX figures the videos use to video/src/mapa/dades.json, so
every number comes from the pinned snapshot (product rule 1) and nothing is typed by hand.
Run from video/: python3 scripts/geo.py
"""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'video/src/mapa'
LON0, LAT0, K = 1.5, 41.7, 420.0  # equirectangular, latitude-corrected: fine at the scale of Catalonia
COS = math.cos(math.radians(LAT0))


def proj(lon, lat):
    return (lon - LON0) * COS * K, -(lat - LAT0) * K


def rings(geom):
    polys = [geom['coordinates']] if geom['type'] == 'Polygon' else geom['coordinates']
    return [ring for poly in polys for ring in poly]


def path_and_centroid(geom):
    d, area, cx, cy = [], 0.0, 0.0, 0.0
    for ring in rings(geom):
        pts = [proj(lon, lat) for lon, lat in ring]
        d.append('M' + 'L'.join(f'{x:.1f} {y:.1f}' for x, y in pts) + 'Z')
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):  # shoelace centroid
            c = x0 * y1 - x1 * y0
            area += c
            cx += (x0 + x1) * c
            cy += (y0 + y1) * c
    if abs(area) < 1e-9:
        x, y = pts[0]
        return ''.join(d), [round(x, 1), round(y, 1)]
    return ''.join(d), [round(cx / (3 * area), 1), round(cy / (3 * area), 1)]


def main():
    mun = json.loads((ROOT / 'frontend/mapa/data/municipis.geojson').read_text())
    com = json.loads((ROOT / 'frontend/mapa/data/comarques.geojson').read_text())
    accents = json.loads((ROOT / 'backend/app/data/accents.json').read_text())
    out = {'municipis': [], 'comarques': []}
    for f in mun['features']:
        d, c = path_and_centroid(f['geometry'])
        p = f['properties']
        out['municipis'].append({'id': p['codi_ine'], 'nom': p['nom'], 'comarca': p['codi_comarca'], 'd': d, 'c': c})
    for f in com['features']:
        d, c = path_and_centroid(f['geometry'])
        p = f['properties']
        veu = accents['comarques'].get(p['codi_comarca'], accents['per_defecte'])
        out['comarques'].append({'id': p['codi_comarca'], 'nom': p['nom'], 'veu': veu, 'd': d, 'c': c})
    (OUT / 'geo.json').write_text(json.dumps(out, ensure_ascii=False, separators=(',', ':')))

    dades = {}
    for codi in ['252347', '082981', '171143', '250404']:  # Tremp, Vic, Olot, Balaguer: add what a video needs
        e = json.loads((ROOT / f'backend/app/data/emex/{codi}.json').read_text())
        dades[codi] = {'nom': e['nom'], 'font': 'Idescat, EMEX', 'indicadors': {
            k: {x: v[x] for x in ('valor', 'any', 'comarca', 'catalunya', 'unitat_emex', 'url')} for k, v in e['indicadors'].items()}}
    (OUT / 'dades.json').write_text(json.dumps(dades, ensure_ascii=False, indent=1))
    print(len(out['municipis']), 'municipis', len(out['comarques']), 'comarques')


if __name__ == '__main__':
    main()
