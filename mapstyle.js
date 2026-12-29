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
  const DEFAULTS = { grades: true, bold: true, relief: true, hike: true, paths: false, mil: true, res: true, oslo: true, poi: true, wayPts: true, her: true, herq: true, herDrive: true, herVoice: true };
  const HIDE = { hike: ['mk-case', 'mk', 'mk2'], paths: ['rd-path'], mil: ['mil-f', 'mil-h', 'mil-l', 'mil-n'], res: ['prot-f', 'prot-l', 'prot-a', 'prot-al', 'prot-d', 'prot-dl', 'prot-n'], oslo: ['oslo-f', 'oslo-l', 'oslo-name'], poi: ['poi'] };
  window.MAP_DEFAULTS = DEFAULTS;
  function vectorLayers(P, theme, O) {
    const TW = O.bold ? 1.45 : 1;                    // vehicle tracks drawn stronger
    const mk = (prop) => ['match', ['get', prop], 'red', '#D1352B', 'blue', '#1F6FD0', 'green', '#2F8F4E', 'black', P.black,
      'orange', '#F07F1A', 'purple', '#8B4AB8', 'yellow', '#D9B612', 'brown', '#8C5A2B', 'white', '#FFFFFF', '#888888'];
    const isKind = (...k) => ['in', ['get', 'kind'], ['literal', k]];
    const F = ['RubikRegular'], M = ['RubikMedium'], B = ['RubikBold'];
    const label = { 'text-halo-color': P.halo, 'text-halo-width': 1.4 };
    // How a trail map in Israel tells ways apart, from zoom Z2 on: two lines, a vehicle passes; one broken line, on foot only. Two full lines: any vehicle. Two broken lines: a 4X4 (grades 3 to 5, or not graded).
    // The colour of the lines is the colour painted on the rocks. How hard the way is, is told between the two lines, in a pale tint, so that it is never taken for a marking.
    const Z2 = 12, BW = O.bold ? 1.15 : 0.9, GAP = z(12, 2.2, 14, 4.4, 17, 10), EDGE = z(12, 1.15 * BW, 14, 1.75 * BW, 17, 3 * BW), night = theme === 'night';
    const tr = isKind('track'), good = ['all', ['in', ['coalesce', ['get', 'g'], 0], ['literal', [1, 2]]], ['!=', ['get', 'fwd'], 1]], hard = ['!', good], marked = ['has', 'mk'];
    const LANE = ['case', marked, mk('mk'), night ? '#958E80' : '#7B6B57'], TINT = night ? ['match', ['get', 'g'], 3, '#6B5518', 4, '#86430F', 5, '#7D1F3C', P.halo] : ['match', ['get', 'g'], 3, '#FBE08A', 4, '#FDB36B', 5, '#EFA0B8', P.halo];
    const double = (id, filter, color, dash) => ({ id, sl: 'roads', type: 'line', minzoom: Z2, filter: ['all', tr, ...filter], layout: { 'line-join': 'round' }, paint: { 'line-color': color, 'line-gap-width': GAP, 'line-width': EDGE, ...(dash ? { 'line-dasharray': [3.4, 1.7] } : {}) } });
    const OFF2 = z(12, -1.7, 14, -3.1, 17, -6.5), second = (id, filter, dash) => ({ id, sl: 'roads', type: 'line', minzoom: Z2, filter: ['all', tr, ['has', 'mk2'], ...filter], paint: { 'line-color': mk('mk2'), 'line-width': z(12, 1.3 * BW, 14, 1.95 * BW, 17, 3.2 * BW), 'line-offset': OFF2, ...(dash ? { 'line-dasharray': [3.4, 1.7] } : {}) } });
    return [
      { id: 'sea', sl: 'sea', type: 'fill', paint: { 'fill-color': P.sea } },
      { id: 'landcover', sl: 'landcover', type: 'fill', paint: { 'fill-color': ['match', ['get', 'kind'], 'wood', P.wood, 'farm', P.farm, 'built', P.built, 'sand', P.sand, 'rock', P.rock, 'quarry', P.quarry, 'park', P.park, 'salt', P.salt, P.land], 'fill-opacity': 0.9 } },
      { id: 'water', sl: 'water', type: 'fill', paint: { 'fill-color': P.water, 'fill-opacity': ['case', ['==', ['get', 'i'], 1], 0.45, 1] } },
      { id: 'ww', sl: 'waterways', type: 'line', filter: ['!=', ['get', 'i'], 1], layout: { 'line-cap': 'round' }, paint: { 'line-color': P.waterLine, 'line-width': zk(['match', ['get', 'kind'], 'river', 2, 1], 0, 8, 0.6, 14, 1.6, 17, 3) } },
      { id: 'ww-i', sl: 'waterways', type: 'line', filter: ['==', ['get', 'i'], 1], paint: { 'line-color': P.waterLine, 'line-opacity': 0.85, 'line-dasharray': [5, 3], 'line-width': zk(['match', ['get', 'kind'], 'river', 1.8, 1], 0, 8, 0.5, 14, 1.3, 17, 2.6) } },
      { id: 'prot-f', sl: 'protected', type: 'fill', paint: { 'fill-color': P.prot, 'fill-opacity': 0.07 } },
      { id: 'prot-l', sl: 'protected', type: 'line', paint: { 'line-color': P.prot, 'line-opacity': z(8, 0.55, 13, 0.9), 'line-width': z(8, 1.1, 13, 2.2) } },
      { id: 'prot-a', sl: 'approved', type: 'fill', paint: { 'fill-color': P.prot, 'fill-opacity': 0.035 } },
      { id: 'prot-al', sl: 'approved', type: 'line', paint: { 'line-color': P.prot, 'line-opacity': z(8, 0.5, 13, 0.85), 'line-width': z(8, 1.1, 13, 2), 'line-dasharray': [4, 2.5] } },
      { id: 'prot-d', sl: 'deposited', type: 'fill', paint: { 'fill-color': P.prot, 'fill-opacity': 0.015 } },
      { id: 'prot-dl', sl: 'deposited', type: 'line', paint: { 'line-color': P.prot, 'line-opacity': z(8, 0.5, 13, 0.8), 'line-width': z(8, 1.1, 13, 2), 'line-dasharray': [0.8, 2.6] } },
      // military ground: a light tint and a diagonal hatch, as on a printed topographic map, so the terrain colours stay readable
      { id: 'mil-f', sl: 'military', type: 'fill', paint: { 'fill-color': P.mil, 'fill-opacity': 0.035 } },
      { id: 'mil-h', sl: 'military', type: 'fill', paint: { 'fill-pattern': 'pat-' + theme + '-mil', 'fill-opacity': ['match', ['get', 'kind'], 'fire', 1, 0.55] } },
      { id: 'mil-l', sl: 'military', type: 'line', paint: { 'line-color': P.mil, 'line-opacity': z(8, 0.6, 13, 0.95), 'line-width': z(8, 1.1, 13, 2.4), 'line-dasharray': [3, 1.5] } },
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
      { id: 'rd-track', sl: 'roads', type: 'line', maxzoom: Z2, filter: ['all', isKind('track'), ['!', ['in', ['get', 'g'], ['literal', O.grades ? [1, 2, 3, 4, 5] : [1, 2]]]], ['!=', ['get', 'fwd'], 1]], paint: { 'line-color': P.track, 'line-width': z(10, 0.6 * TW, 14, 1.5 * TW, 17, 3 * TW), 'line-dasharray': [5, 2] } },
      { id: 'rd-track-good', sl: 'roads', type: 'line', maxzoom: Z2, filter: ['all', isKind('track'), ['in', ['get', 'g'], ['literal', [1, 2]]], ['!=', ['get', 'fwd'], 1]], layout: { 'line-cap': 'round' }, paint: { 'line-color': P.track, 'line-width': z(10, 0.7 * TW, 14, 1.7 * TW, 17, 3.4 * TW) } },
      ...(O.grades ? [
        { id: 'rd-track-hard-case', sl: 'roads', type: 'line', maxzoom: Z2, filter: ['all', isKind('track'), ['any', ['in', ['get', 'g'], ['literal', [4, 5]]], ['==', ['get', 'fwd'], 1]]], layout: { 'line-cap': 'round', 'line-join': 'round' }, paint: { 'line-color': P.halo, 'line-opacity': 0.9, 'line-width': z(9, 2.6, 14, 6, 17, 10) } },
        { id: 'rd-track-g3', sl: 'roads', type: 'line', maxzoom: Z2, filter: ['all', isKind('track'), ['==', ['get', 'g'], 3], ['!=', ['get', 'fwd'], 1]], paint: { 'line-color': P.g3, 'line-width': z(10, 0.9 * TW, 14, 2 * TW, 17, 3.8 * TW), 'line-dasharray': [5, 1.6] } },
        { id: 'rd-track-g4', sl: 'roads', type: 'line', minzoom: 9, maxzoom: Z2, filter: ['all', isKind('track'), ['any', ['==', ['get', 'g'], 4], ['all', ['==', ['get', 'fwd'], 1], ['!=', ['get', 'g'], 5]]]], paint: { 'line-color': P.g4, 'line-width': z(9, 1.2, 14, 2.8, 17, 5), 'line-dasharray': [3, 1.1] } },
        { id: 'rd-track-g5', sl: 'roads', type: 'line', minzoom: 9, maxzoom: Z2, filter: ['all', isKind('track'), ['==', ['get', 'g'], 5]], paint: { 'line-color': P.g5, 'line-width': z(9, 1.4, 14, 3.2, 17, 5.6), 'line-dasharray': [1.5, 0.9] } }
      ] : [{ id: 'rd-track-4wd', sl: 'roads', type: 'line', maxzoom: Z2, filter: ['==', ['get', 'fwd'], 1], paint: { 'line-color': P.track, 'line-width': z(10, 1, 14, 2.4, 17, 4.5), 'line-dasharray': [1.4, 1] } }]),
      { id: 'rd-track-in', sl: 'roads', type: 'line', minzoom: Z2, filter: tr, layout: { 'line-cap': 'round', 'line-join': 'round' }, paint: { 'line-color': P.halo, 'line-opacity': ['case', marked, 1, 0.45], 'line-width': z(12, 5.4, 14, 9, 17, 18) } },
      ...(O.grades ? [{ id: 'rd-track-tint', sl: 'roads', type: 'line', minzoom: Z2, filter: ['all', tr, ['in', ['get', 'g'], ['literal', [3, 4, 5]]]], layout: { 'line-join': 'round' }, paint: { 'line-color': TINT, 'line-width': z(12, 1.2, 14, 2.4, 17, 6.4) } }] : []),
      double('rd-track-2d', [['!', marked], hard], LANE, true), double('rd-track-2', [['!', marked], good], LANE),
      double('rd-track-m2d', [marked, hard], LANE, true), double('rd-track-m2', [marked, good], LANE),
      { id: 'mk2-gap', sl: 'roads', type: 'line', minzoom: Z2, filter: ['all', tr, ['has', 'mk2'], hard], paint: { 'line-color': P.halo, 'line-width': z(12, 1.4 * BW, 14, 2.1 * BW, 17, 3.4 * BW), 'line-offset': OFF2 } }, second('rd-track-m3d', [hard], true), second('rd-track-m3', [good]),
      { id: 'rd-fill', sl: 'roads', type: 'line', filter: isKind('motorway', 'trunk', 'primary', 'secondary', 'tertiary', 'minor'), layout: { 'line-cap': 'round', 'line-join': 'round' },
        paint: { 'line-color': P.road, 'line-width': zk(RW, 0, 5, 0.5, 10, 1.3, 14, 3.4, 17, 9) } },
      { id: 'rd-noentry', sl: 'roads', type: 'line', minzoom: 12, filter: ['has', 'acc'], paint: { 'line-color': P.mil, 'line-opacity': 0.75, 'line-width': 1.2, 'line-dasharray': [1, 3] } },
      // a marked footpath: one broken line, on the path itself
      { id: 'mk-case', sl: 'roads', type: 'line', minzoom: 10, filter: ['all', marked, isKind('path')], layout: { 'line-cap': 'round', 'line-join': 'round' }, paint: { 'line-color': P.halo, 'line-opacity': 0.85, 'line-width': z(10, 2.2, 14, 4.2, 17, 7) } },
      { id: 'mk', sl: 'roads', type: 'line', minzoom: 10, filter: ['all', marked, isKind('path')], paint: { 'line-color': mk('mk'), 'line-width': z(10, 1, 14, 1.9, 17, 3.4), 'line-dasharray': [2.6, 1.5] } },
      { id: 'mk2', sl: 'roads', type: 'line', minzoom: 12, filter: ['all', ['has', 'mk2'], isKind('path')], paint: { 'line-color': mk('mk2'), 'line-width': z(12, 1.2, 14, 1.9, 17, 3.4), 'line-offset': z(12, -2, 14, -3, 17, -5), 'line-dasharray': [2.6, 1.5] } },
      // a marking that runs along a paved road, or along a track seen from afar: a stripe beside it
      { id: 'rd-mk-far', sl: 'roads', type: 'line', minzoom: 10, maxzoom: Z2, filter: ['all', marked, tr], paint: { 'line-color': mk('mk'), 'line-width': 1.4, 'line-offset': 2 } },
      { id: 'rd-mk-road', sl: 'roads', type: 'line', minzoom: 11, filter: ['all', marked, ['!', isKind('path', 'track')]], paint: { 'line-color': mk('mk'), 'line-width': z(11, 1.3, 14, 2.2), 'line-offset': zk(RW, 1.6, 11, 0.8, 14, 2.4, 17, 5.5) } },
      '@routes',
      // the sign itself, as it is painted on the rocks: it shows over the golden line too, so a driver knows which colour to look for
      { id: 'mk-sign', sl: 'roads', type: 'symbol', minzoom: 13, filter: O.hike ? marked : ['all', marked, ['!', isKind('path')]], layout: { 'symbol-placement': 'line', 'symbol-spacing': 420, 'icon-image': ['concat', 'mks-', ['get', 'mk']], 'icon-size': z(13, 0.7, 16, 1), 'icon-rotation-alignment': 'viewport', 'icon-padding': 8 } },
      ...(O.grades ? [{ id: 'rd-gnum', sl: 'roads', type: 'symbol', minzoom: 13, filter: ['all', tr, ['in', ['get', 'g'], ['literal', [3, 4, 5]]]], layout: { 'symbol-placement': 'line', 'symbol-spacing': 300, 'icon-image': ['concat', 'gnum-' + theme + '-', ['to-string', ['get', 'g']]], 'icon-rotation-alignment': 'viewport', 'icon-padding': 8 } }] : []),
      '@heritage',
      // labels
      { id: 'ww-name', sl: 'waterways', type: 'symbol', minzoom: 12, filter: ['has', 'name'], layout: { 'symbol-placement': 'line', 'text-field': ['get', 'name'], 'text-font': F, 'text-size': 11.5, 'text-letter-spacing': 0.04, 'symbol-spacing': 420 }, paint: { 'text-color': P.waterText, ...label } },
      { id: 'rd-name', sl: 'roads', type: 'symbol', minzoom: 12.5, filter: ['all', ['has', 'name'], ['!', ['has', 'ref']]], layout: { 'symbol-placement': 'line', 'text-field': ['get', 'name'], 'text-font': F, 'text-size': 11.5, 'symbol-spacing': 480 }, paint: { 'text-color': P.soft, ...label } },
      { id: 'rd-ref', sl: 'roads', type: 'symbol', minzoom: 8, filter: ['has', 'ref'], layout: { 'symbol-placement': 'line', 'text-field': ['get', 'ref'], 'text-font': B, 'text-size': 10.5, 'symbol-spacing': 520, 'text-rotation-alignment': 'viewport' }, paint: { 'text-color': P.soft, 'text-halo-color': P.road, 'text-halo-width': 2.4 } },
      { id: 'poi', sl: 'pois', type: 'symbol', minzoom: 10, filter: ['any', ['has', 'name'], ['!', ['in', ['get', 'kind'], ['literal', ['water', 'well']]]]], layout: { 'icon-image': ['concat', 'poi-' + theme + '-', ['get', 'kind']], 'icon-size': 0.5, 'icon-allow-overlap': false,
        'symbol-sort-key': ['match', ['get', 'kind'], 'camp', 1, 'spring', 2, 'fuel', 2, 'hospital', 2, 'peak', 3, 'pass', 3, 'fort', 4, 'view', 5, 9],
        'text-field': ['step', ['zoom'], '', 12.5, ['case', ['has', 'ele'], ['concat', ['coalesce', ['get', 'name'], ''], '\n', ['to-string', ['get', 'ele']]], ['coalesce', ['get', 'name'], '']]],
        'text-font': F, 'text-size': 11, 'text-anchor': 'top', 'text-offset': [0, 0.9], 'text-optional': true, 'text-max-width': 7 }, paint: { 'text-color': P.soft, ...label } },
      { id: 'area-name', sl: 'area_labels', type: 'symbol', minzoom: 10, filter: O.res ? ['!=', ['get', 'kind'], 'military'] : ['!', ['in', ['get', 'kind'], ['literal', ['military', 'reserve']]]], layout: { 'text-field': ['get', 'name'], 'text-font': M, 'text-size': z(8, 11, 14, 14), 'text-max-width': 7, 'text-letter-spacing': 0.06 },
        paint: { 'text-color': ['match', ['get', 'kind'], 'reserve', P.prot, 'forest', P.forestText, 'land', P.landText, 'beach', P.landText, P.waterText], ...label } },
      { id: 'mil-n', sl: 'military', type: 'symbol', minzoom: 12, layout: { 'symbol-placement': 'line', 'symbol-spacing': 420, 'text-field': ['match', ['get', 'kind'], 'fire', 'שטח אש', 'שטח צבאי'], 'text-font': M, 'text-size': 11, 'text-offset': [0, 0.9] }, paint: { 'text-color': P.mil, ...label } },
      { id: 'prot-n', sl: 'names', type: 'symbol', minzoom: 12, layout: { 'symbol-placement': 'line', 'symbol-spacing': 460, 'text-field': ['concat', ['get', 'n'], ['match', ['get', 's'], 2, ' (עוד לא הוכרז)', 3, ' (תוכנית שלא אושרה)', '']], 'text-font': M, 'text-size': 11, 'text-offset': [0, 0.9] }, paint: { 'text-color': P.prot, ...label } },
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
      { id: 'rt-idle-case', type: 'line', source: 'routes', filter: notSel, layout: { ...round, visibility: 'none' }, paint: { 'line-color': '#13204A', 'line-opacity': sel ? 0.4 : 1, 'line-width': z(6, 3.6, 10, 5.5, 14, 9) } },
      { id: 'rt-idle', type: 'line', source: 'routes', filter: notSel, layout: { ...round, visibility: 'none' }, paint: { 'line-color': P.gold, 'line-opacity': sel ? 0.4 : 1, 'line-width': z(6, 2, 10, 3.2, 14, 5.6) } },
      { id: 'rt-idle-gap', type: 'line', source: 'gaps', filter: notSel, layout: { visibility: 'none' }, paint: { 'line-color': P.gold, 'line-opacity': sel ? 0.4 : 1, 'line-width': 2.2, 'line-dasharray': [1, 2.5] } },
      { id: 'rt-sel-case', type: 'line', source: 'routes', filter: isSel, layout: round, paint: { 'line-color': '#13204A', 'line-width': z(6, 5, 14, 10, 18, 16) } },
      { id: 'rt-sel-gap', type: 'line', source: 'gaps', filter: isSel, paint: { 'line-color': P.gold, 'line-width': z(6, 2, 14, 4), 'line-dasharray': [0.8, 1.8] } },
      { id: 'rt-sel', type: 'line', source: 'routes', filter: isSel, layout: round, paint: { 'line-color': P.gold, 'line-width': z(6, 3, 14, 6.5, 18, 11) } },
      { id: 'rt-done', type: 'line', source: 'done', layout: round, paint: { 'line-color': '#AEBAE0', 'line-width': z(6, 2, 14, 4.5, 18, 7), 'line-dasharray': [0.05, 1.9] } },      // what is already behind the vehicle
      { id: 'ah-case', type: 'line', source: 'ahead', layout: round, paint: { 'line-color': '#13204A', 'line-width': z(6, 5, 14, 10, 18, 16) } },
      { id: 'ah', type: 'line', source: 'ahead', layout: round, paint: { 'line-color': ['case', ['==', ['get', 'c'], 1], '#3D8BFF', ['==', ['get', 'f'], 1], '#CF9F2C', P.gold], 'line-width': z(6, 3, 14, 6.5, 18, 11) } },
      // where the chosen route runs on a road that the map grades 3 to 5, the grade's colour runs inside the gold line
      { id: 'rt-grade', type: 'line', source: 'grade', layout: round, paint: { 'line-color': ['match', ['get', 'g'], 3, P.g3, 4, P.g4, 5, P.g5, P.g4], 'line-width': z(6, 1.2, 14, 3, 18, 5.5) } },
      // the way to where the route begins: blue and broken, so it is never taken for the route itself
      { id: 'leg-case', type: 'line', source: 'leg', layout: round, paint: { 'line-color': '#FFFFFF', 'line-width': z(6, 5, 14, 10, 18, 16) } },
      { id: 'leg', type: 'line', source: 'leg', layout: { 'line-join': 'round' }, paint: { 'line-color': '#1E6FE0', 'line-width': z(6, 3, 14, 6.5, 18, 11), 'line-dasharray': [2, 0.9] } },
      { id: 'ah-arrow', type: 'symbol', source: 'ahead', minzoom: 11.5, layout: { 'symbol-placement': 'line', 'symbol-spacing': 80, 'icon-image': 'rt-arr', 'icon-size': z(12, 0.6, 17, 1), 'icon-allow-overlap': true, 'icon-ignore-placement': true, 'icon-rotation-alignment': 'map' } },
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
      ahead: { type: 'geojson', data: data.ahead || { type: 'FeatureCollection', features: [] } },
      grade: { type: 'geojson', data: data.grade || { type: 'FeatureCollection', features: [] } },
      openwater: { type: 'geojson', data: data.water || { type: 'FeatureCollection', features: [] } },
      topic: { type: 'geojson', data: data.topic || { type: 'FeatureCollection', features: [] }, cluster: true, clusterRadius: 34, clusterMaxZoom: 11 },
      way: { type: 'geojson', data: data.way || { type: 'FeatureCollection', features: [] } },
      leg: { type: 'geojson', data: data.leg || { type: 'FeatureCollection', features: [] } },
      rec: { type: 'geojson', data: data.rec || { type: 'FeatureCollection', features: [] } },
      heritage: { type: 'geojson', data: data.heritage || { type: 'FeatureCollection', features: [] } }
    };
    if (data.far) sources.far = { type: 'geojson', data: data.far };
    const layers = [{ id: 'bg', type: 'background', paint: { 'background-color': P.land } }];
    const srcs = (manifest && manifest.sources) || [];
    const parks = srcs.find(s => s.kind === 'parks'), rel = srcs.find(s => s.kind === 'relief'), cont = srcs.find(s => s.kind === 'contours'), top = Math.max(0, ...srcs.filter(s => !s.kind).map(s => s.maxzoom));
    for (const s of srcs) {
      if (s === rel) { sources[s.id] = { type: 'raster', tiles: ['pmtiles://' + s.id + '/{z}/{x}/{y}'], tileSize: 256, minzoom: s.minzoom, maxzoom: s.maxzoom, bounds: s.bounds, attribution: 'תבליט: Copernicus' }; continue; }
      sources[s.id] = { type: 'vector', tiles: ['pmtiles://' + s.id + '/{z}/{x}/{y}'], minzoom: s.minzoom, maxzoom: s.maxzoom, bounds: s.bounds, attribution: s === cont ? 'תבליט: Copernicus' : s === parks ? 'רשות הטבע והגנים' : '© OpenStreetMap' };
    }
    const O = Object.assign({}, DEFAULTS, data.opts || {}), off = new Set();
    for (const k in HIDE) if (!O[k]) HIDE[k].forEach(id => off.add(id));
    for (const L of vectorLayers(P, theme, O)) {
      if (L === '@heritage') { if (O.her) layers.push(...heritageLayers(P, theme)); continue; }
      if (L !== '@routes' && off.has(L.id)) continue;
      if (L === '@routes') { layers.push(...routeLayers(P, sel)); continue; }
      if (/^prot-/.test(L.id) && parks) {                    // the Authority's own file: declared (1) and approved in a plan (2); deposited only (3); beside it, reserves only the open map holds
        const { sl, ...rest } = L, n = { protected: 1, approved: 2, deposited: 3 }[sl];
        for (const [k, layer] of n > 1 ? [['', 'rtg']] : [['', 'rtg'], ['-o', 'osm']]) layers.push({ ...rest, id: L.id + k + '@parks', source: parks.id, 'source-layer': layer, ...(layer === 'rtg' && n ? { filter: ['==', ['get', 's'], n] } : layer === 'osm' && !n ? { filter: ['!=', ['get', 'n'], ''] } : {}) });
        continue;
      }
      if (/^(approved|deposited|names)$/.test(L.sl)) continue;
      for (const s of srcs) {
        if (s.kind) continue;
        const lo = Math.max(L.minzoom || 0, s.minzoom), hi = s.maxzoom === top ? 24 : s.maxzoom + 1;
        if (lo >= hi) continue;
        const { sl, ...rest } = L;
        layers.push({ ...rest, id: L.id + '@' + s.id, source: s.id, 'source-layer': sl, minzoom: lo, maxzoom: hi });
      }
      if (L.id === 'landcover' && O.relief) {                 // relief under everything that has a name or a line; the contour lines from where they can be read
        const N = theme === 'night', cc = N ? '#B79A6C' : '#8C6B4F';
        if (rel) layers.push({ id: 'relief', type: 'raster', source: rel.id, minzoom: 7, paint: { 'raster-opacity': ['interpolate', ['linear'], ['zoom'], 7, 0.75, 12, N ? 0.75 : 0.65, 15, 0.35], 'raster-fade-duration': 0 } });
        if (cont) layers.push({ id: 'cont', type: 'line', source: cont.id, 'source-layer': 'c', minzoom: 12.5, filter: ['!', ['has', 'i']], paint: { 'line-color': cc, 'line-opacity': ['interpolate', ['linear'], ['zoom'], 12.5, 0.12, 14, 0.3], 'line-width': 0.7 } },
          { id: 'cont-i', type: 'line', source: cont.id, 'source-layer': 'c', minzoom: 11.5, filter: ['has', 'i'], paint: { 'line-color': cc, 'line-opacity': ['interpolate', ['linear'], ['zoom'], 11.5, 0.2, 14, 0.5], 'line-width': 1.1 } },
          { id: 'cont-n', type: 'symbol', source: cont.id, 'source-layer': 'c', minzoom: 13, filter: ['has', 'i'], layout: { 'symbol-placement': 'line', 'symbol-spacing': 340, 'text-field': ['to-string', ['get', 'h']], 'text-font': ['RubikRegular'], 'text-size': 10.5 }, paint: { 'text-color': cc, 'text-halo-color': P.halo, 'text-halo-width': 1.4 } });
      }
      if (L.id === 'poi') { const { sl, filter, ...rest } = L; layers.push({ ...rest, id: 'poi@open', source: 'openwater', minzoom: 13 }); }      // taps and cisterns with no name: only in the open, not in towns (openwater.json)
      if (L.id === 'sea' && data.far) layers.push(                 // beyond the map's own data: the sea goes on, and land hides the straight end of the gulf
        { id: 'far-sea', type: 'fill', source: 'far', filter: ['==', ['get', 'k'], 'sea'], paint: { 'fill-color': P.sea } },
        { id: 'far-land', type: 'fill', source: 'far', filter: ['==', ['get', 'k'], 'land'], paint: { 'fill-color': P.land } });
    }
    if (!srcs.length) layers.push(...routeLayers(P, sel).filter(l => !layers.find(x => x.id === l.id)));
    // in a drive the points beside the route stand out: larger, always drawn, over the line
    if (O.poi) layers.push({ id: 'way', type: 'symbol', source: 'way', layout: { 'icon-image': ['concat', 'poi-' + theme + '-', ['get', 'kind']], 'icon-size': 0.8, 'icon-allow-overlap': true, 'text-field': ['get', 'name'], 'text-font': ['RubikMedium'], 'text-size': 13, 'text-anchor': 'top', 'text-offset': [0, 1.2], 'text-optional': true, 'text-max-width': 8 }, paint: { 'text-color': P.text, 'text-halo-color': P.halo, 'text-halo-width': 1.8 } });
    layers.push(                                             // a subject that the user chose to see: gold dots, and a number where many stand together
      { id: 'topic-c', type: 'circle', source: 'topic', filter: ['has', 'point_count'], paint: { 'circle-color': '#13204A', 'circle-stroke-color': '#F0B429', 'circle-stroke-width': 2, 'circle-radius': ['step', ['get', 'point_count'], 13, 20, 16, 100, 20] } },
      { id: 'topic-cn', type: 'symbol', source: 'topic', filter: ['has', 'point_count'], layout: { 'text-field': ['to-string', ['get', 'point_count']], 'text-font': ['RubikMedium'], 'text-size': 12, 'text-allow-overlap': true }, paint: { 'text-color': '#FFFFFF' } },
      { id: 'topic-p', type: 'circle', source: 'topic', filter: ['!', ['has', 'point_count']], paint: { 'circle-color': '#F0B429', 'circle-stroke-color': '#13204A', 'circle-stroke-width': 2, 'circle-radius': 7.5 } },
      { id: 'topic-n', type: 'symbol', source: 'topic', minzoom: 10.5, filter: ['!', ['has', 'point_count']], layout: { 'text-field': ['get', 'n'], 'text-font': ['RubikMedium'], 'text-size': 12.5, 'text-anchor': 'top', 'text-offset': [0, 0.8], 'text-optional': true, 'text-max-width': 9 }, paint: { 'text-color': P.text, 'text-halo-color': P.halo, 'text-halo-width': 1.6 } });
    { const i = layers.findIndex(l => l.id === 'reports'); if (i >= 0) layers.push(layers.splice(i, 1)[0]); }      // reports stand over everything, the names of places too
    return { version: 8, glyphs: 'glyph://{fontstack}/{range}', sources, layers };
  };
})();
