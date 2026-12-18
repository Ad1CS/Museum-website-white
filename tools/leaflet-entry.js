// Optional rebuild from the repository root. The compiled file ships with Django.
// npm install --prefix tools --no-save --package-lock=false leaflet@1.9.4 esbuild@0.25.12
// tools/node_modules/.bin/esbuild tools/leaflet-entry.js --bundle --minify --format=iife --global-name=L --legal-comments=inline --outfile=static/vendor/leaflet-1.9.4/museum-map.js
/*! Leaflet 1.9.4 | (c) 2010-2023 Volodymyr Agafonkin, (c) 2010-2011 CloudMade | BSD-2-Clause, see LICENSE */
import { Simple } from 'leaflet/src/geo/crs/CRS.Simple';
import { stopPropagation } from 'leaflet/src/dom/DomEvent';
import 'leaflet/src/layer/vector/Renderer.getRenderer';
import 'leaflet/src/layer/Tooltip';
// Keep the default map interactions except double-click zoom, which the
// museum disables. The map uses its own navigation and no Leaflet controls.
import 'leaflet/src/map/handler/Map.BoxZoom';
import 'leaflet/src/map/handler/Map.Drag';
import 'leaflet/src/map/handler/Map.Keyboard';
import 'leaflet/src/map/handler/Map.ScrollWheelZoom';
import 'leaflet/src/map/handler/Map.TapHold';
import 'leaflet/src/map/handler/Map.TouchZoom';

export const CRS = { Simple };
export const DomEvent = { stopPropagation };
export { createMap as map } from 'leaflet/src/map/Map';
export { toLatLng as latLng } from 'leaflet/src/geo/LatLng';
export { imageOverlay } from 'leaflet/src/layer/ImageOverlay';
export { layerGroup } from 'leaflet/src/layer/LayerGroup';
export { polygon } from 'leaflet/src/layer/vector/Polygon';
export { marker } from 'leaflet/src/layer/marker/Marker';
export { divIcon } from 'leaflet/src/layer/marker/DivIcon';
