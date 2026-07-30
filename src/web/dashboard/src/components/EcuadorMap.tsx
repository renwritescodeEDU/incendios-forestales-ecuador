"use client";

import { useEffect, useMemo, useRef } from "react";
import {
  MapContainer,
  TileLayer,
  CircleMarker,
  Popup,
  useMap,
  ZoomControl,
} from "react-leaflet";
import "leaflet/dist/leaflet.css";

// Ecuador continental + Galápagos
const ECUADOR_CENTER: [number, number] = [-1.5, -83.5];
const ECUADOR_BOUNDS: [[number, number], [number, number]] = [
  [-7.5, -95.5],
  [4.0, -71.5],
];

interface FirePoint {
  LATITUDE: number;
  LONGITUDE: number;
  FRP: number;
  DPA_DESCAN: string;
  ACQ_DATE: string;
  precipitation: number;
  NDVI: number;
  CONFIDENCE: string;
  DAYNIGHT: string;
  BRIGHTNESS?: number;
}

interface MapProps {
  mode: "historical" | "prediction";
  firePoints?: FirePoint[];
  selectedPoint?: FirePoint | null;
  onSelectPoint?: (p: FirePoint) => void;
  predictionMarker?: { lat: number; lon: number; color: string } | null;
  focusLocation?: { lat: number; lon: number; zoom: number } | null;
}

// Colors based on FRP intensity
function frpColor(frp: number): string {
  if (frp < 10) return "#10b981";   // emerald
  if (frp < 40) return "#f59e0b";   // amber
  if (frp < 120) return "#f97316";  // orange
  return "#ef4444";                  // red
}

function frpRadius(frp: number): number {
  if (frp < 10) return 4;
  if (frp < 40) return 6;
  if (frp < 120) return 9;
  return 13;
}

// Fly-to effect when prediction marker changes
function MapController({
  lat,
  lon,
  zoom,
}: {
  lat: number;
  lon: number;
  zoom: number;
}) {
  const map = useMap();
  const prev = useRef<string>("");
  const key = `${lat},${lon}`;
  useEffect(() => {
    if (key !== prev.current) {
      map.flyTo([lat, lon], zoom, { animate: true, duration: 1.2 });
      prev.current = key;
    }
  }, [map, lat, lon, zoom, key]);
  return null;
}

export default function EcuadorMap({
  mode,
  firePoints = [],
  selectedPoint,
  onSelectPoint,
  predictionMarker,
  focusLocation,
}: MapProps) {
  const markers = useMemo(
    () =>
      firePoints.map((p, i) => {
        const color = frpColor(p.FRP);
        const r = frpRadius(p.FRP);
        const isSelected =
          selectedPoint?.LATITUDE === p.LATITUDE &&
          selectedPoint?.LONGITUDE === p.LONGITUDE;
        return (
          <CircleMarker
            key={i}
            center={[p.LATITUDE, p.LONGITUDE]}
            pathOptions={{
              color: color,
              fillColor: color,
              fillOpacity: isSelected ? 1 : 0.75,
              weight: isSelected ? 2 : 1,
            }}
            radius={isSelected ? r + 3 : r}
            eventHandlers={{
              click: () => onSelectPoint?.(p),
            }}
          >
            <Popup>
              <div className="p-3 min-w-[180px]">
                <p className="text-xs font-mono text-[#a1a1aa] uppercase tracking-widest mb-1">
                  Foco de Calor
                </p>
                <p className="font-semibold text-[#ededed] text-sm">
                  {p.DPA_DESCAN}
                </p>
                <p className="text-[#a1a1aa] text-xs mt-1">{p.ACQ_DATE}</p>
                <div className="mt-2 pt-2 border-t border-white/10 flex gap-3">
                  <div>
                    <p className="text-[10px] text-[#52525b] uppercase tracking-wide">FRP</p>
                    <p className="font-mono text-sm" style={{ color }}>
                      {p.FRP.toFixed(1)} MW
                    </p>
                  </div>
                  <div>
                    <p className="text-[10px] text-[#52525b] uppercase tracking-wide">Lluvia</p>
                    <p className="font-mono text-sm text-[#ededed]">
                      {p.precipitation.toFixed(1)} mm
                    </p>
                  </div>
                </div>
              </div>
            </Popup>
          </CircleMarker>
        );
      }),
    [firePoints, selectedPoint, onSelectPoint]
  );

  return (
    <MapContainer
      center={ECUADOR_CENTER}
      zoom={7}
      minZoom={6}
      maxZoom={14}
      maxBounds={ECUADOR_BOUNDS}
      maxBoundsViscosity={0.3}
      zoomControl={false}
      preferCanvas={true}
      className="w-full h-full"
      style={{ background: "#030303" }}
    >
      <TileLayer
        url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &copy; <a href="https://carto.com/attributions">CARTO</a>'
      />
      <ZoomControl position="bottomright" />

      {/* Historical fire points */}
      {mode === "historical" && markers}

      {/* Prediction marker */}
      {mode === "prediction" && predictionMarker && (
        <>
          <MapController
            lat={predictionMarker.lat}
            lon={predictionMarker.lon}
            zoom={9}
          />
          {/* Outer pulse ring */}
          <CircleMarker
            center={[predictionMarker.lat, predictionMarker.lon]}
            pathOptions={{
              color: predictionMarker.color,
              fillColor: predictionMarker.color,
              fillOpacity: 0.15,
              weight: 1,
            }}
            radius={32}
          />
          {/* Inner solid point */}
          <CircleMarker
            center={[predictionMarker.lat, predictionMarker.lon]}
            pathOptions={{
              color: predictionMarker.color,
              fillColor: predictionMarker.color,
              fillOpacity: 0.8,
              weight: 2,
            }}
            radius={10}
          />
        </>
      )}

      {/* Focus Controller (from parent) */}
      {focusLocation && (
        <MapController
          lat={focusLocation.lat}
          lon={focusLocation.lon}
          zoom={focusLocation.zoom}
        />
      )}

      {/* Default overview for Ecuador if no focus */}
      {mode === "historical" && firePoints.length === 0 && !focusLocation && (
        <MapController
          lat={ECUADOR_CENTER[0]}
          lon={ECUADOR_CENTER[1]}
          zoom={6}
        />
      )}
    </MapContainer>
  );
}
