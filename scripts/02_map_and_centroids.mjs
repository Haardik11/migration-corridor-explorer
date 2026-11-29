// Step 2 of the pipeline: map outlines and corridor end points.
//
//   npm install                              (once: d3, topojson-client, world-atlas)
//   node scripts/02_map_and_centroids.mjs    (run from the repository root, after step 1)
//
// Writes
//   site/data/world-50m.json   Natural Earth 1:50m country outlines (copied from world-atlas)
//   site/data/centroids.json   one [longitude, latitude] point per country, keyed by UN M49 code
//
// Each centroid comes from the country's LARGEST polygon in the 1:10m outlines, so overseas
// territories do not pull France, Norway or the USA into the ocean. Eight small territories
// have no Natural Earth outline; their points are set by hand in MANUAL below.
import fs from "fs";
import * as d3 from "d3";
import * as topojson from "topojson-client";

const MIGRATION = "site/data/migration.json";
const ATLAS = "node_modules/world-atlas";

fs.copyFileSync(`${ATLAS}/countries-50m.json`, "site/data/world-50m.json");

const topo = JSON.parse(fs.readFileSync(`${ATLAS}/countries-10m.json`));
const features = topojson.feature(topo, topo.objects.countries).features;
const byId = new Map();
for (const f of features) {
  if (f.id == null) continue;
  let best = f.geometry;
  if (best.type === "MultiPolygon") {
    let area = -1;
    for (const p of f.geometry.coordinates) {
      const poly = { type: "Polygon", coordinates: p }, a = d3.geoArea(poly);
      if (a > area) { area = a; best = poly; }
    }
  }
  byId.set(+f.id, d3.geoCentroid(best).map(v => +v.toFixed(2)));
}

const MANUAL = {               // territories without a Natural Earth outline
  175: [45.15, -12.83],        // Mayotte
  254: [-53.1, 3.93],          // French Guiana
  312: [-61.55, 16.25],        // Guadeloupe
  474: [-61.02, 14.64],        // Martinique
  535: [-68.26, 12.2],         // Bonaire, Sint Eustatius and Saba
  638: [55.54, -21.12],        // Réunion
  772: [-171.85, -9.2],        // Tokelau
  830: [-2.3, 49.35],          // Channel Islands
};

const data = JSON.parse(fs.readFileSync(MIGRATION));
const out = {}, missing = [];
for (const c of data.countries) {
  if (byId.has(c.id)) out[c.id] = byId.get(c.id);
  else if (MANUAL[c.id]) out[c.id] = MANUAL[c.id];
  else missing.push(`${c.id} ${c.name}`);
}
fs.writeFileSync("site/data/centroids.json", JSON.stringify(out));
console.log(`centroids: ${Object.keys(out).length} countries, missing: ${missing.length ? missing.join(", ") : "none"}`);
if (missing.length) process.exit(1);
