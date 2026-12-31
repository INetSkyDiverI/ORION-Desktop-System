from datetime import datetime,timezone
from functools import lru_cache
from math import hypot
from calendar_manager import aggiorna

types=('roccioso','roccioso','roccioso','roccioso','gigante gassoso','gigante gassoso','gigante ghiacciato','gigante ghiacciato')
# NASA Hubble Messier Catalog: nome, numero, costellazione, milioni di anni luce.
galaxies={
    'Andromeda':('M31','Andromeda','2,5'),
    'Triangolo':('M33','Triangolo','3'),
    'Vortice':('M51','Cani da Caccia','31'),
    'Sombrero':('M104','Vergine','28'),
    'Girandola':('M101','Orsa Maggiore','25')
}

def info(path):
    return describe(path.stem.split('_')[1],datetime.now(timezone.utc).date())

@lru_cache(maxsize=32)
def describe(name,day):
    if name in galaxies:
        code,sky,distance=galaxies[name]
        return f'{name.upper()}  ·  {code}',f'Galassia  /  {sky}',f'≈ {distance} milioni di anni luce'
    if name=='Sole':
        km=hypot(*aggiorna.position(2,day))*149597870.7
        kind='Stella  /  Sistema solare'
    else:
        index=aggiorna.PLANETS.index(name)
        km=aggiorna.distance_km(index,day)
        kind=f'{index+1}° pianeta  /  {types[index]}'
    distance=f'≈ {km/1e6:,.1f}'.replace(',',' ').replace('.',',')+' milioni di km'
    return name.upper(),kind,'0 km  ·  Pianeta di origine' if name=='Terra' else distance
