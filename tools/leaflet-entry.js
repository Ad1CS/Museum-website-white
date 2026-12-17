// Optional rebuild from the repository root. The compiled file ships with Django.
// npm install --prefix tools --no-save --package-lock=false leaflet@1.9.4 esbuild@0.25.12
// tools/node_modules/.bin/esbuild tools/leaflet-entry.js --bundle --minify --format=iife --global-name=L --legal-comments=inline --outfile=static/vendor/leaflet-1.9.4/museum-map.js
/*! Leaflet 1.9.4 | (c) 2010-2023 Volodymyr Agafonkin, (c) 2010-2011 CloudMade | BSD-2-Clause, see LICENSE */
import { Simple } from 'leaflet/src/geo/crs/CRS.Simple';
import { stopPropagation } from 'leaflet/src/dom/DomEvent';
import 'leaflet/src/layer/vector/Renderer.getRenderer';
import 'leaflet/src/control/Control.Zoom';
import 'leaflet/src/layer/Tooltip';

export const CRS = { Simple };
export const DomEvent = { stopPropagation };
export { map } from 'leaflet/src/map/index';
export { toLatLng as latLng } from 'leaflet/src/geo/LatLng';
export { imageOverlay } from 'leaflet/src/layer/ImageOverlay';
export { layerGroup } from 'leaflet/src/layer/LayerGroup';
export { polygon } from 'leaflet/src/layer/vector/Polygon';
export { marker } from 'leaflet/src/layer/marker/Marker';
export { divIcon } from 'leaflet/src/layer/marker/DivIcon';
