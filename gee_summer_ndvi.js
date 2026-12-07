// Summer (July-August) NDVI over cropland around six Po Valley cities, 2000-2025.
// Run in the Google Earth Engine Code Editor (code.earthengine.google.com).
// Output: a CSV in your Google Drive (folder "gee_exports"), to be saved as data/ndvi_summer.csv
//
// Data:
//   NDVI     MODIS MOD13Q1 v6.1, 250 m, 16-day composites (NASA LP DAAC)
//   cropland ESA WorldCover 10 m v200 (2021), class 40 = cropland
// Fatemeh Arab Sadeghabadi, 2026

var CITIES = {
  'Milano':   [9.19, 45.46],
  'Piacenza': [9.70, 45.05],
  'Mantova':  [10.79, 45.16],
  'Bologna':  [11.34, 44.49],
  'Padova':   [11.88, 45.41],
  'Rovigo':   [11.79, 45.07]
};
var BUFFER_M = 20000;          // 20 km around each city point (about one ERA5 grid cell)
var YEARS = ee.List.sequence(2000, 2025);

// cropland mask (WorldCover class 40)
var cropland = ee.ImageCollection('ESA/WorldCover/v200').first().eq(40);

// MODIS NDVI, keep only good and marginal pixels (SummaryQA 0 or 1), scale to -1..1
var modis = ee.ImageCollection('MODIS/061/MOD13Q1').map(function (img) {
  var good = img.select('SummaryQA').lte(1);
  return img.select('NDVI').multiply(0.0001).updateMask(good)
            .copyProperties(img, ['system:time_start']);
});

var features = [];
Object.keys(CITIES).forEach(function (city) {
  var area = ee.Geometry.Point(CITIES[city]).buffer(BUFFER_M);
  var perYear = YEARS.map(function (y) {
    y = ee.Number(y);
    var start = ee.Date.fromYMD(y, 7, 1);
    var end = ee.Date.fromYMD(y, 9, 1);
    var ndvi = modis.filterDate(start, end).mean().updateMask(cropland);
    var stats = ndvi.reduceRegion({
      reducer: ee.Reducer.mean().combine(ee.Reducer.count(), '', true),
      geometry: area,
      scale: 250,
      maxPixels: 1e9
    });
    return ee.Feature(null, {
      city: city,
      year: y,
      ndvi_jul_aug: stats.get('NDVI_mean'),
      n_pixels: stats.get('NDVI_count')
    });
  });
  features.push(ee.FeatureCollection(perYear));
});

var table = ee.FeatureCollection(features).flatten();
print('First rows', table.limit(10));

Export.table.toDrive({
  collection: table,
  description: 'ndvi_summer',
  folder: 'gee_exports',
  fileFormat: 'CSV',
  selectors: ['city', 'year', 'ndvi_jul_aug', 'n_pixels']
});

// Map, to check the areas and the cropland mask
Map.setCenter(10.8, 45.1, 8);
Map.addLayer(cropland.selfMask(), {palette: ['#c9a227']}, 'cropland (WorldCover)');
Object.keys(CITIES).forEach(function (city) {
  Map.addLayer(ee.Geometry.Point(CITIES[city]).buffer(BUFFER_M), {color: '4f6228'}, city);
});
