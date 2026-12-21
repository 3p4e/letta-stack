// Expands the compact camera lists in SI_CAMS / MK_CAMS into GEV's CCTV_SOURCES_JSON (printed to stdout).
const si = JSON.parse(process.env.SI_CAMS || '[]'), mk = JSON.parse(process.env.MK_CAMS || '[]');
const b = { sourceKind: 'official-road-authority-webcam', headingDeg: 0, headingConfidence: 'low', pitchDeg: -20, fovDeg: 60, rangeM: 150, mountHeightM: 8, groundElevationM: 0 };
const S = 'https://www.drsc.si/kamere/', M = 'https://streaming1.neotel.net.mk/stream/';
console.log(JSON.stringify([
  ...si.map(([n, la, lo, p]) => ({ ...b, feedType: 'image', id: 'si-drsi-' + p.split('/')[0].toLowerCase(), name: n, city: 'Slovenia', provider: 'DRSI via NAP Slovenia', url: S + p, snapshotUrl: S + p, lat: la, lon: lo, license: 'CC BY-SA 4.0, NAP Slovenia (DARS, DRSI)' })),
  ...mk.map(([i, n, la, lo, u]) => ({ ...b, feedType: 'hls', id: 'mk-roads-' + i, name: n, city: 'North Macedonia', provider: 'Public Enterprise for State Roads', url: M + u, snapshotUrl: '', lat: la, lon: lo, license: 'Published on roads.org.mk live webcast' })),
]));
