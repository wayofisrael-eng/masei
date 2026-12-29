// Masei map style. One calm, near-monochrome map; the only gold thing is the route you chose.
// buildStyle(theme, manifest, data) -> MapLibre style JSON. Vector schema "masei-1" (see tools/build_map.py).
(function () {
  const PAL = {
    day: {
      land: '#F4F6FC', sea: '#C6DAE2', water: '#BCD4DE', waterLine: '#6C9CB2', wood: '#DBE5CF', farm: '#EEE9DA', built: '#E3DDD0',
      sand: '#F2E5C6', rock: '#E4DED3', quarry: '#D9D3C7', park: '#D8E6CE', salt: '#E8EDEE',
      roadCase: '#B5AD9F', road: '#FFFFFF', street: '#FBF9F4', track: '#3A332A', path: '#6E655A', rail: '#8A8378', power: '#B9B2A6',
      cliff: '#8C6B4F', text: '#2B2620', soft: '#6A635A', halo: '#F4F6FC', waterText: '#3F7189', prot: '#2E7D5B', mil: '#C8372D',
      bound: '#8F84A0', forestText: '#4C7A3F', landText: '#7A5A3C', oslo: '#7A5CA8', g3: '#8A5A00', g4: '#C4460A', g5: '#9B0F2E', ink: '#13204A', gold: '#E3A612', idle: '#13204A', idleCase: '#FFFFFF', black: '#111111', her: '#A4532F'
    },
    night: {
      land: '#101214', sea: '#0A1920', water: '#10232C', waterLine: '#3F6C81', wood: '#131A14', farm: '#141510', built: '#1A1B1D',
      sand: '#191710', rock: '#17181A', quarry: '#1B1C1E', park: '#142016', salt: '#16191B',
      roadCase: '#000000', road: '#565A5E', street: '#2D3033', track: '#CFC8BA', path: '#8A8478', rail: '#5A5F63', power: '#34383B',
      cliff: '#9A7B5E', text: '#E9E4D8', soft: '#A39D91', halo: '#101214', waterText: '#7FB2C8', prot: '#4FAE86', mil: '#E0574C',
      bound: '#6E6578', forestText: '#7FB36F', landText: '#C9A27C', oslo: '#A990D6', g3: '#E0B050', g4: '#FF8A4A', g5: '#FF5C7A', ink: '#F4F6FC', gold: '#F2B824', idle: '#E9E4D8', idleCase: '#000000', black: '#EDEDED', her: '#E8A583'
    }
  };
  const z = (...stops) => ['interpolate', ['exponential', 1.5], ['zoom'], ...stops];
  // zoom curve times a per-feature factor k (plus a constant): the zoom interpolation has to stay the outermost expression
  const zk = (k, add, ...stops) => { const o = ['interpolate', ['exponential', 1.5], ['zoom']]; for (let i = 0; i < stops.length; i += 2) o.push(stops[i], add ? ['+', add, ['*', k, stops[i + 1]]] : ['*', k, stops[i + 1]]); return o; };
  const RW = ['match', ['get', 'kind'], 'motorway', 2.2, 'trunk', 2, 'primary', 1.7, 'secondary', 1.4, 'tertiary', 1.15, 1];

  // What the user chose to see. Tracks for vehicles are always drawn; the rest can be switched off, so a 4X4 driver sees a 4X4 map.
  const DEFAULTS = { grades: true, bold: true, hike: true, paths: false, mil: true, res: true, oslo: true, poi: true, her: true, herq: true, herDrive: true, herVoice: true };
  const HIDE = { hike: ['mk-case', 'mk', 'mk2'], paths: ['rd-path'], mil: ['mil-f', 'mil-h', 'mil-l'], res: ['prot-f', 'prot-l'], oslo: ['oslo-f', 'oslo-l', 'oslo-name'], poi: ['poi'] };
  window.MAP_DEFAULTS = DEFAULTS;
  function vectorLayers(P, theme, O) {
    const TW = O.bold ? 1.45 : 1;                    // vehicle tracks drawn stronger
    const mk = (prop) => ['match', ['get', prop], 'red', '#D1352B', 'blue', '#1F6FD0', 'green', '#2F8F4E', 'black', P.black,
      'orange', '#F07F1A', 'purple', '#8B4AB8', 'yellow', '#D9B612', 'brown', '#8C5A2B', 'white', '#FFFFFF', '#888888'];
    const isKind = (...k) => ['in', ['get', 'kind'], ['literal', k]];
    const F = ['RubikRegular'], M = ['RubikMedium'], B = ['RubikBold'];
    const label = { 'text-halo-color': P.halo, 'text-halo-width': 1.4 };
    return [
      { id: 'sea', sl: 'sea', type: 'fill', paint: { 'fill-color': P.sea } },
      { id: 'landcover', sl: 'landcover', type: 'fill', paint: { 'fill-color': ['match', ['get', 'kind'], 'wood', P.wood, 'farm', P.farm, 'built', P.built, 'sand', P.sand, 'rock', P.rock, 'quarry', P.quarry, 'park', P.park, 'salt', P.salt, P.land], 'fill-opacity': 0.9 } },
      { id: 'water', sl: 'water', type: 'fill', paint: { 'fill-color': P.water, 'fill-opacity': ['case', ['==', ['get', 'i'], 1], 0.45, 1] } },
      { id: 'ww', sl: 'waterways', type: 'line', filter: ['!=', ['get', 'i'], 1], layout: { 'line-cap': 'round' }, paint: { 'line-color': P.waterLine, 'line-width': zk(['match', ['get', 'kind'], 'river', 2, 1], 0, 8, 0.6, 14, 1.6, 17, 3) } },
      { id: 'ww-i', sl: 'waterways', type: 'line', filter: ['==', ['get', 'i'], 1], paint: { 'line-color': P.waterLine, 'line-opacity': 0.85, 'line-dasharray': [5, 3], 'line-width': zk(['match', ['get', 'kind'], 'river', 1.8, 1], 0, 8, 0.5, 14, 1.3, 17, 2.6) } },
      { id: 'prot-f', sl: 'protected', type: 'fill', paint: { 'fill-color': P.prot, 'fill-opacity': 0.07 } },
      { id: 'prot-l', sl: 'protected', type: 'line', paint: { 'line-color': P.prot, 'line-opacity': 0.55, 'line-width': 1.2, 'line-dasharray': [4, 2] } },
      // military ground: a light tint and a diagonal hatch, as on a printed topographic map, so the terrain colours stay readable
      { id: 'mil-f', sl: 'military', type: 'fill', paint: { 'fill-color': P.mil, 'fill-opacity': 0.035 } },
      { id: 'mil-h', sl: 'military', type: 'fill', paint: { 'fill-pattern': 'pat-' + theme + '-mil', 'fill-opacity': ['match', ['get', 'kind'], 'fire', 1, 0.55] } },
      { id: 'mil-l', sl: 'military', type: 'line', paint: { 'line-color': P.mil, 'line-opacity': 0.6, 'line-width': 1.2, 'line-dasharray': [2, 2] } },
      { id: 'oslo-f', sl: 'oslo', type: 'fill', minzoom: 8, paint: { 'fill-color': P.oslo, 'fill-opacity': ['interpolate', ['linear'], ['zoom'], 7, ['match', ['get', 'kind'], 'A', 0.10, 0.04], 11, ['match', ['get', 'kind'], 'A', 0.17, 0.07]] } },
      { id: 'oslo-l', sl: 'oslo', type: 'line', minzoom: 8, paint: { 'line-color': P.oslo, 'line-opacity': ['match', ['get', 'kind'], 'A', 0.8, 0.45], 'line-width': 1.1 } },
      { id: 'cliff', sl: 'lines', type: 'line', filter: isKind('cliff'), paint: { 'line-color': P.cliff, 'line-width': z(12, 0.8, 16, 2) } },
      { id: 'power', sl: 'lines', type: 'line', minzoom: 13, filter: isKind('power'), paint: { 'line-color': P.power, 'line-width': 0.8 } },
      { id: 'rail', sl: 'lines', type: 'line', filter: isKind('rail'), paint: { 'line-color': P.rail, 'line-width': z(8, 0.8, 14, 2), 'line-dasharray': [6, 2] } },
      { id: 'bound', sl: 'bounds', type: 'line', layout: { 'line-join': 'round', 'line-cap': 'round' }, paint: { 'line-color': P.bound, 'line-opacity': 0.75, 'line-width': z(4, 0.9, 12, 1.8) } },
      // roads, bottom to top
      { id: 'rd-case', sl: 'roads', type: 'line', filter: isKind('motorway', 'trunk', 'primary', 'secondary', 'tertiary', 'minor'), layout: { 'line-cap': 'round', 'line-join': 'round' },
        paint: { 'line-color': P.roadCase, 'line-width': zk(RW, 1.6, 5, 0.5, 10, 1.3, 14, 3.4, 17, 9) } },
      { id: 'rd-path', sl: 'roads', type: 'line', filter: isKind('path'), paint: { 'line-color': P.path, 'line-width': z(12, 0.7, 16, 1.5), 'line-dasharray': [1, 2] } },
      { id: 'rd-street', sl: 'roads', type: 'line', filter: isKind('street', 'service'), layout: { 'line-cap': 'round' }, paint: { 'line-color': theme === 'day' ? '#CFC8BC' : P.street, 'line-width': z(13, 0.7, 16, 3) } },
      // Tracks. The grade is OpenStreetMap's tracktype, which in Israel is defined by the vehicle a track needs: 1-2 any car, 3 all-wheel drive, 4 high clearance or low gear, 5 locking differentials.
      { id: 'rd-track', sl: 'roads', type: 'line', filter: ['all', isKind('track'), ['!', ['in', ['get', 'g'], ['literal', O.grades ? [1, 2, 3, 4, 5] : [1, 2]]]], ['!=', ['get', 'fwd'], 1]], paint: { 'line-color': P.track, 'line-width': z(10, 0.6 * TW, 14, 1.5 * TW, 17, 3 * TW), 'line-dasharray': [5, 2] } },
      { id: 'rd-track-good', sl: 'roads', type: 'line', filter: ['all', isKind('track'), ['in', ['get', 'g'], ['literal', [1, 2]]], ['!=', ['get', 'fwd'], 1]], layout: { 'line-cap': 'round' }, paint: { 'line-color': P.track, 'line-width': z(10, 0.7 * TW, 14, 1.7 * TW, 17, 3.4 * TW) } },
      ...(O.grades ? [
        { id: 'rd-track-hard-case', sl: 'roads', type: 'line', filter: ['all', isKind('track'), ['any', ['in', ['get', 'g'], ['literal', [4, 5]]], ['==', ['get', 'fwd'], 1]]], layout: { 'line-cap': 'round', 'line-join': 'round' }, paint: { 'line-color': P.halo, 'line-opacity': 0.9, 'line-width': z(9, 2.6, 14, 6, 17, 10) } },
        { id: 'rd-track-g3', sl: 'roads', type: 'line', filter: ['all', isKind('track'), ['==', ['get', 'g'], 3], ['!=', ['get', 'fwd'], 1]], paint: { 'line-color': P.g3, 'line-width': z(10, 0.9 * TW, 14, 2 * TW, 17, 3.8 * TW), 'line-dasharray': [5, 1.6] } },
        { id: 'rd-track-g4', sl: 'roads', type: 'line', minzoom: 9, filter: ['all', isKind('track'), ['any', ['==', ['get', 'g'], 4], ['all', ['==', ['get', 'fwd'], 1], ['!=', ['get', 'g'], 5]]]], paint: { 'line-color': P.g4, 'line-width': z(9, 1.2, 14, 2.8, 17, 5), 'line-dasharray': [3, 1.1] } },
        { id: 'rd-track-g5', sl: 'roads', type: 'line', minzoom: 9, filter: ['all', isKind('track'), ['==', ['get', 'g'], 5]], paint: { 'line-color': P.g5, 'line-width': z(9, 1.4, 14, 3.2, 17, 5.6), 'line-dasharray': [1.5, 0.9] } }
      ] : [{ id: 'rd-track-4wd', sl: 'roads', type: 'line', filter: ['==', ['get', 'fwd'], 1], paint: { 'line-color': P.track, 'line-width': z(10, 1, 14, 2.4, 17, 4.5), 'line-dasharray': [1.4, 1] } }]),
      { id: 'rd-fill', sl: 'roads', type: 'line', filter: isKind('motorway', 'trunk', 'primary', 'secondary', 'tertiary', 'minor'), layout: { 'line-cap': 'round', 'line-join': 'round' },
        paint: { 'line-color': P.road, 'line-width': zk(RW, 0, 5, 0.5, 10, 1.3, 14, 3.4, 17, 9) } },
      { id: 'rd-noentry', sl: 'roads', type: 'line', minzoom: 12, filter: ['has', 'acc'], paint: { 'line-color': P.mil, 'line-opacity': 0.75, 'line-width': 1.2, 'line-dasharray': [1, 3] } },
      { id: 'mk-case', sl: 'roads', type: 'line', minzoom: 10, filter: ['has', 'mk'], paint: { 'line-color': P.halo, 'line-width': z(10, 2.4, 14, 4.2), 'line-offset': z(10, 1.6, 14, 3.2, 17, 5) } },
      { id: 'mk', sl: 'roads', type: 'line', minzoom: 10, filter: ['has', 'mk'], paint: { 'line-color': mk('mk'), 'line-opacity': O.bold ? 0.8 : 1, 'line-width': z(10, 1.3, 14, O.bold ? 2 : 2.4), 'line-offset': z(10, 1.6, 14, 3.2, 17, 5) } },
      { id: 'mk2', sl: 'roads', type: 'line', minzoom: 12, filter: ['has', 'mk2'], paint: { 'line-color': mk('mk2'), 'line-width': z(12, 1.5, 14, 2.4), 'line-offset': z(12, -2.2, 14, -3.2, 17, -5) } },
      '@routes',
      '@heritage',
      // labels
      { id: 'ww-name', sl: 'waterways', type: 'symbol', minzoom: 12, filter: ['has', 'name'], layout: { 'symbol-placement': 'line', 'text-field': ['get', 'name'], 'text-font': F, 'text-size': 11.5, 'text-letter-spacing': 0.04, 'symbol-spacing': 420 }, paint: { 'text-color': P.waterText, ...label } },
      { id: 'rd-name', sl: 'roads', type: 'symbol', minzoom: 12.5, filter: ['all', ['has', 'name'], ['!', ['has', 'ref']]], layout: { 'symbol-placement': 'line', 'text-field': ['get', 'name'], 'text-font': F, 'text-size': 11.5, 'symbol-spacing': 480 }, paint: { 'text-color': P.soft, ...label } },
      { id: 'rd-ref', sl: 'roads', type: 'symbol', minzoom: 8, filter: ['has', 'ref'], layout: { 'symbol-placement': 'line', 'text-field': ['get', 'ref'], 'text-font': B, 'text-size': 10.5, 'symbol-spacing': 520, 'text-rotation-alignment': 'viewport' }, paint: { 'text-color': P.soft, 'text-halo-color': P.road, 'text-halo-width': 2.4 } },
      { id: 'poi', sl: 'pois', type: 'symbol', minzoom: 10, layout: { 'icon-image': ['concat', 'poi-' + theme + '-', ['get', 'kind']], 'icon-size': 0.5, 'icon-allow-overlap': false,
        'symbol-sort-key': ['match', ['get', 'kind'], 'camp', 1, 'spring', 2, 'fuel', 2, 'hospital', 2, 'peak', 3, 'pass', 3, 'fort', 4, 'view', 5, 9],
        'text-field': ['step', ['zoom'], '', 12.5, ['case', ['has', 'ele'], ['concat', ['coalesce', ['get', 'name'], ''], '\n', ['to-string', ['get', 'ele']]], ['coalesce', ['get', 'name'], '']]],
        'text-font': F, 'text-size': 11, 'text-anchor': 'top', 'text-offset': [0, 0.9], 'text-optional': true, 'text-max-width': 7 }, paint: { 'text-color': P.soft, ...label } },
      { id: 'area-name', sl: 'area_labels', type: 'symbol', minzoom: 10, filter: O.res ? ['!=', ['get', 'kind'], 'military'] : ['!', ['in', ['get', 'kind'], ['literal', ['military', 'reserve']]]], layout: { 'text-field': ['get', 'name'], 'text-font': M, 'text-size': z(8, 11, 14, 14), 'text-max-width': 7, 'text-letter-spacing': 0.06 },
        paint: { 'text-color': ['match', ['get', 'kind'], 'reserve', P.prot, 'forest', P.forestText, 'land', P.landText, 'beach', P.landText, P.waterText], ...label } },
      { id: 'oslo-name', sl: 'oslo', type: 'symbol', minzoom: 9.5, layout: { 'text-field': ['concat', 'שטח ', ['get', 'kind']], 'text-font': M, 'text-size': 11 }, paint: { 'text-color': P.oslo, ...label } },
      { id: 'place-small', sl: 'places', type: 'symbol', minzoom: 11.5, filter: isKind('locality', 'isolated_dwelling', 'farm', 'hamlet'), layout: { 'text-field': ['get', 'name'], 'text-font': F, 'text-size': 11.5, 'text-max-width': 7 }, paint: { 'text-color': P.soft, ...label } },
      { id: 'place-village', sl: 'places', type: 'symbol', minzoom: 10.3, filter: isKind('village'), layout: { 'text-field': ['get', 'name'], 'text-font': M, 'text-size': z(9, 11, 14, 14.5), 'text-max-width': 7 }, paint: { 'text-color': P.text, ...label } },
      { id: 'place-town', sl: 'places', type: 'symbol', filter: isKind('town'), layout: { 'text-field': ['get', 'name'], 'text-font': B, 'text-size': z(7, 11.5, 13, 17), 'text-max-width': 7 }, paint: { 'text-color': P.text, ...label } },
      { id: 'place-city', sl: 'places', type: 'symbol', filter: isKind('city'), layout: { 'text-field': ['get', 'name'], 'text-font': B, 'text-size': z(5, 12, 12, 21), 'text-max-width': 7, 'symbol-sort-key': ['-', 0, ['coalesce', ['get', 'pop'], 0]] }, paint: { 'text-color': P.text, 'text-halo-color': P.halo, 'text-halo-width': 1.8 } }
    ];
  }

  function routeLayers(P, sel) {
    const notSel = ['!=', ['get', 'id'], sel || ''], isSel = ['==', ['get', 'id'], sel || ''];
    const round = { 'line-cap': 'round', 'line-join': 'round' };
    return [
      { id: 'rt-idle-case', type: 'line', source: 'routes', filter: notSel, layout: round, paint: { 'line-color': '#13204A', 'line-opacity': sel ? 0.4 : 1, 'line-width': z(6, 3.6, 10, 5.5, 14, 9) } },
      { id: 'rt-idle', type: 'line', source: 'routes', filter: notSel, layout: round, paint: { 'line-color': P.gold, 'line-opacity': sel ? 0.4 : 1, 'line-width': z(6, 2, 10, 3.2, 14, 5.6) } },
      { id: 'rt-idle-gap', type: 'line', source: 'gaps', filter: notSel, paint: { 'line-color': P.gold, 'line-opacity': sel ? 0.4 : 1, 'line-width': 2.2, 'line-dasharray': [1, 2.5] } },
      { id: 'rt-sel-case', type: 'line', source: 'routes', filter: isSel, layout: round, paint: { 'line-color': '#13204A', 'line-width': z(6, 5, 14, 10, 18, 16) } },
      { id: 'rt-sel-gap', type: 'line', source: 'gaps', filter: isSel, paint: { 'line-color': P.gold, 'line-width': z(6, 2, 14, 4), 'line-dasharray': [0.8, 1.8] } },
      { id: 'rt-sel', type: 'line', source: 'routes', filter: isSel, layout: round, paint: { 'line-color': P.gold, 'line-width': z(6, 3, 14, 6.5, 18, 11) } },
      // where the chosen route runs on a road that the map grades 3 to 5, the grade's colour runs inside the gold line
      { id: 'rt-grade', type: 'line', source: 'grade', layout: round, paint: { 'line-color': ['match', ['get', 'g'], 3, P.g3, 4, P.g4, 5, P.g5, P.g4], 'line-width': z(6, 1.2, 14, 3, 18, 5.5) } },
      { id: 'rt-done', type: 'line', source: 'done', layout: round, paint: { 'line-color': '#8F877B', 'line-width': z(6, 3, 14, 6.5, 18, 11) } },      // what is already behind the vehicle
      { id: 'rt-arrow', type: 'symbol', source: 'routes', filter: isSel, minzoom: 12.5, layout: { 'symbol-placement': 'line', 'symbol-spacing': 90, 'icon-image': 'rt-arr', 'icon-size': z(12, 0.55, 17, 1), 'icon-allow-overlap': true, 'icon-ignore-placement': true, 'icon-rotation-alignment': 'map' } },      // which way the route goes
      { id: 'rt-km-dot', type: 'circle', source: 'km', minzoom: 8.5, paint: { 'circle-radius': z(9, 6.5, 14, 9.5), 'circle-color': '#13204A', 'circle-stroke-color': P.gold, 'circle-stroke-width': 1.5 } },
      { id: 'rt-km-txt', type: 'symbol', source: 'km', minzoom: 8.5, layout: { 'text-field': ['get', 'km'], 'text-font': ['RubikBold'], 'text-size': z(9, 8.5, 14, 11.5), 'text-allow-overlap': true, 'text-ignore-placement': true }, paint: { 'text-color': '#F4F6FC' } },
      { id: 'rec-case', type: 'line', source: 'rec', filter: ['!=', ['get', 'st'], 1], layout: round, paint: { 'line-color': '#FFFFFF', 'line-width': z(6, 4, 14, 8) } },
      { id: 'rec-line', type: 'line', source: 'rec', filter: ['!=', ['get', 'st'], 1], layout: round, paint: { 'line-color': '#D8432F', 'line-width': z(6, 2.4, 14, 5) } },
      { id: 'rec-dash', type: 'line', source: 'rec', filter: ['==', ['get', 'st'], 1], paint: { 'line-color': '#D8432F', 'line-width': z(6, 2, 14, 4), 'line-dasharray': [0.9, 1.7] } },      // a straight leg of a plan: no road there in the map
      { id: 'rt-hit', type: 'line', source: 'routes', paint: { 'line-color': '#000', 'line-opacity': 0, 'line-width': 22 } },
      { id: 'reports', type: 'symbol', source: 'reports', layout: { 'icon-image': ['concat', 'rep-', ['get', 'kind']], 'icon-size': z(6, 0.5, 11, 0.8, 15, 1), 'icon-anchor': 'bottom', 'icon-allow-overlap': true } }
    ];
  }

  // Places from the Hebrew Bible: a quiet layer of its own, drawn under the map's names so that they keep their room.
  // The more verses name a place, the sooner it shows; a land (the Negev, the Arabah) is a name alone, set above the spot.
  function heritageLayers(P, theme) {
    const F = ['RubikRegular'], M = ['RubikMedium'], halo = { 'text-halo-color': P.halo, 'text-halo-width': 1.5 };
    // a place whose identification is not certain carries a question mark, as in a Bible atlas, and is drawn a little fainter
    const NAME = ['case', ['==', ['get', 'c'], 0], ['concat', ['get', 'n'], ' (?)'], ['get', 'n']], DIM = ['case', ['==', ['get', 'c'], 0], 0.8, 1];
    const pt = (cls, minzoom) => ({ id: 'her-' + cls, type: 'symbol', source: 'heritage', minzoom, filter: ['all', ['!=', ['get', 't'], 'r'], ['==', ['get', 'cls'], cls]],
      layout: { 'icon-image': 'poi-' + theme + '-her', 'icon-size': z(7, 0.4, 12, 0.54), 'icon-allow-overlap': true, 'icon-ignore-placement': true, 'symbol-sort-key': ['-', 0, ['get', 'm']],
        'text-field': NAME, 'text-font': cls > 1 ? F : M, 'text-size': z(8, 11, 14, 14), 'text-anchor': 'top', 'text-offset': [0, 0.8], 'text-optional': true, 'text-max-width': 7 },
      paint: { 'text-color': P.her, 'text-opacity': DIM, 'icon-opacity': DIM, ...halo } });
    return [
      { id: 'her-r', type: 'symbol', source: 'heritage', minzoom: 7, filter: ['==', ['get', 't'], 'r'],
        layout: { 'text-field': NAME, 'text-font': M, 'text-size': z(7, 11.5, 12, 15.5), 'text-letter-spacing': 0.12, 'text-variable-anchor': ['bottom', 'top', 'right', 'left'], 'text-radial-offset': 1.1, 'text-justify': 'auto', 'text-max-width': 8, 'symbol-sort-key': ['-', 0, ['get', 'm']] },
        paint: { 'text-color': P.her, ...halo } },
      pt(3, 12), pt(2, 11), pt(1, 10.4), pt(0, 9.9)
    ];
  }
  // The four hours of the map (0.18). Morning, noon and sunset are the light map in another light; the lines and the warnings keep their colours.
  const HOURS = {
      "morning": {
          "land": "#FBF0DC",
          "farm": "#F9EBCB",
          "built": "#F0E1CC",
          "sand": "#F8E9D2",
          "rock": "#ECE6E0",
          "wood": "#DDEAD6",
          "park": "#DAE9D3",
          "sea": "#BFE0EA",
          "water": "#B5DAE6",
          "halo": "#FBF7F1",
          "roadCase": "#C9C2BA",
          "track": "#5B4A3A",
          "idle": "#16234A",
          "text": "#1B2442",
          "soft": "#5C6480"
      },
      "day": {
          "land": "#F7F7F4",
          "farm": "#F3F2EA",
          "built": "#E8E8E8",
          "sand": "#F5EDDA",
          "rock": "#EDECEA",
          "sea": "#BCD9EA",
          "water": "#B2D2E6",
          "halo": "#FFFFFF",
          "roadCase": "#C3C6CE",
          "track": "#4A4540",
          "idle": "#16234A",
          "text": "#16234A",
          "soft": "#5C6480"
      },
      "sunset": {
          "land": "#F6E3D3",
          "farm": "#F3DDC8",
          "built": "#E8D3C6",
          "sand": "#F7D9B4",
          "rock": "#ECD6C8",
          "wood": "#DBD9B8",
          "park": "#D8D8B4",
          "sea": "#A9B9D6",
          "water": "#A4B4D2",
          "halo": "#FBEADC",
          "roadCase": "#C9A694",
          "track": "#5A3A34",
          "idle": "#2A2352",
          "text": "#2A2352",
          "soft": "#6B5470"
      },
      "night": {
          "land": "#0E1730",
          "farm": "#101A34",
          "built": "#17213D",
          "sand": "#141C34",
          "rock": "#131C36",
          "quarry": "#17203A",
          "wood": "#0F2030",
          "park": "#0F2232",
          "salt": "#172442",
          "sea": "#081022",
          "water": "#0A1C38",
          "waterLine": "#3D689C",
          "halo": "#0E1730",
          "roadCase": "#070C1A",
          "road": "#5B6888",
          "street": "#2B3757",
          "track": "#B9BFD0",
          "path": "#76809C",
          "text": "#EEF1FA",
          "soft": "#9BA5C2",
          "idle": "#F2C14A",
          "idleCase": "#0A1020",
          "bound": "#5A628A",
          "power": "#26314F"
      }
  };
  const BASE_PAL = { day: Object.assign({}, PAL.day), night: Object.assign({}, PAL.night) };
  window.MASEI_HOUR = h => { const t = h === 'night' ? 'night' : 'day'; PAL[t] = Object.assign({}, BASE_PAL[t], HOURS[h] || HOURS.day); };
  window.MASEI_HOUR('day'); window.MASEI_HOUR('night');
  window.MASEI_PAL = PAL;
  window.buildStyle = function (theme, manifest, data, sel) {
    const P = PAL[theme];
    const sources = {
      routes: { type: 'geojson', data: data.routes },
      gaps: { type: 'geojson', data: data.gaps },
      reports: { type: 'geojson', data: data.reports },
      km: { type: 'geojson', data: data.km || { type: 'FeatureCollection', features: [] } },
      done: { type: 'geojson', data: data.done || { type: 'FeatureCollection', features: [] } },
      grade: { type: 'geojson', data: data.grade || { type: 'FeatureCollection', features: [] } },
      rec: { type: 'geojson', data: data.rec || { type: 'FeatureCollection', features: [] } },
      heritage: { type: 'geojson', data: data.heritage || { type: 'FeatureCollection', features: [] } }
    };
    if (data.far) sources.far = { type: 'geojson', data: data.far };
    const layers = [{ id: 'bg', type: 'background', paint: { 'background-color': P.land } }];
    const srcs = (manifest && manifest.sources) || [];
    const top = Math.max(0, ...srcs.map(s => s.maxzoom));
    for (const s of srcs) {
      sources[s.id] = { type: 'vector', tiles: ['pmtiles://' + s.id + '/{z}/{x}/{y}'], minzoom: s.minzoom, maxzoom: s.maxzoom, bounds: s.bounds, attribution: '© OpenStreetMap' };
    }
    const O = Object.assign({}, DEFAULTS, data.opts || {}), off = new Set();
    for (const k in HIDE) if (!O[k]) HIDE[k].forEach(id => off.add(id));
    for (const L of vectorLayers(P, theme, O)) {
      if (L === '@heritage') { if (O.her) layers.push(...heritageLayers(P, theme)); continue; }
      if (L !== '@routes' && off.has(L.id)) continue;
      if (L === '@routes') { layers.push(...routeLayers(P, sel)); continue; }
      for (const s of srcs) {
        const lo = Math.max(L.minzoom || 0, s.minzoom), hi = s.maxzoom === top ? 24 : s.maxzoom + 1;
        if (lo >= hi) continue;
        const { sl, ...rest } = L;
        layers.push({ ...rest, id: L.id + '@' + s.id, source: s.id, 'source-layer': sl, minzoom: lo, maxzoom: hi });
      }
      if (L.id === 'sea' && data.far) layers.push(                 // beyond the map's own data: the sea goes on, and land hides the straight end of the gulf
        { id: 'far-sea', type: 'fill', source: 'far', filter: ['==', ['get', 'k'], 'sea'], paint: { 'fill-color': P.sea } },
        { id: 'far-land', type: 'fill', source: 'far', filter: ['==', ['get', 'k'], 'land'], paint: { 'fill-color': P.land } });
    }
    if (!srcs.length) layers.push(...routeLayers(P, sel).filter(l => !layers.find(x => x.id === l.id)));
    { const i = layers.findIndex(l => l.id === 'reports'); if (i >= 0) layers.push(layers.splice(i, 1)[0]); }      // reports stand over everything, the names of places too
    return { version: 8, glyphs: 'glyph://{fontstack}/{range}', sources, layers };
  };
})();
