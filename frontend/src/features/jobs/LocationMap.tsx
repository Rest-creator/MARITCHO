"use client";

import L from "leaflet";
import "leaflet/dist/leaflet.css";
import markerIcon2xUrl from "leaflet/dist/images/marker-icon-2x.png";
import markerIconUrl from "leaflet/dist/images/marker-icon.png";
import markerShadowUrl from "leaflet/dist/images/marker-shadow.png";
import { useEffect, useRef } from "react";
import { MapContainer, Marker, TileLayer, useMap, useMapEvents } from "react-leaflet";

// Leaflet's default marker icon references image paths that bundlers don't
// resolve correctly; bundle the package's own images as static assets
// (served from our own domain, no external CDN dependency) instead. Next's
// webpack loader turns a PNG import into a `{ src }` object; Vite (used by
// our vitest tests) turns it into a plain URL string — handle both.
function assetUrl(asset: string | { src: string }): string {
  return typeof asset === "string" ? asset : asset.src;
}

const markerIcon = new L.Icon({
  iconUrl: assetUrl(markerIconUrl),
  iconRetinaUrl: assetUrl(markerIcon2xUrl),
  shadowUrl: assetUrl(markerShadowUrl),
  iconSize: [25, 41],
  iconAnchor: [12, 41],
  popupAnchor: [1, -34],
  shadowSize: [41, 41],
});

// Harare, roughly the geographic middle of Zimbabwe's populated area — a
// reasonable default view before any suburb/GPS pin is chosen.
const ZIMBABWE_DEFAULT_CENTER: [number, number] = [-17.8292, 31.0522];
const DEFAULT_ZOOM = 13;
const NO_PIN_ZOOM = 6;

type Props = {
  /** The confirmed GPS pin (from GPS, a map tap/drag, or a prior save) —
   * renders a draggable marker. `null` until the person actually confirms a
   * point, even if a suburb has been picked from the list. */
  latitude: number | null;
  longitude: number | null;
  /** A suburb's centroid to recenter the view toward once one is picked
   * from the list, before any exact pin is confirmed. View-only: never
   * renders a marker, since it isn't a confirmed location. */
  previewCenter?: { latitude: number; longitude: number } | null;
  /** Called with the tapped/dragged point so the caller can resolve it to a
   * suburb and set it as the job's GPS pin. */
  onPick: (latitude: number, longitude: number) => void;
};

function RecenterOnChange({ latitude, longitude }: { latitude: number; longitude: number }) {
  const map = useMap();
  const lastCentered = useRef<string | null>(null);
  useEffect(() => {
    const key = `${latitude},${longitude}`;
    if (lastCentered.current === key) return;
    lastCentered.current = key;
    map.setView([latitude, longitude], Math.max(map.getZoom(), DEFAULT_ZOOM));
  }, [map, latitude, longitude]);
  return null;
}

function ClickToPick({ onPick }: { onPick: Props["onPick"] }) {
  useMapEvents({
    click(event) {
      onPick(event.latlng.lat, event.latlng.lng);
    },
  });
  return null;
}

/**
 * The "where is this?" map: tap anywhere, or drag the pin, to set the job's
 * exact location — same free OpenStreetMap tiles everywhere, no API key or
 * per-request billing (see ADR-012's rejection of a live geocoding API for
 * the same offline-first/low-data-bundle reasons).
 */
export function LocationMap({ latitude, longitude, previewCenter, onPick }: Props) {
  const hasPin = typeof latitude === "number" && typeof longitude === "number";
  const recenter = hasPin ? { latitude, longitude } : (previewCenter ?? null);
  const center: [number, number] = recenter
    ? [recenter.latitude, recenter.longitude]
    : ZIMBABWE_DEFAULT_CENTER;

  return (
    <div className="location-map">
      <MapContainer
        center={center}
        zoom={recenter ? DEFAULT_ZOOM : NO_PIN_ZOOM}
        scrollWheelZoom={false}
        style={{ height: "100%", width: "100%" }}
      >
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        <ClickToPick onPick={onPick} />
        {recenter && (
          <RecenterOnChange latitude={recenter.latitude} longitude={recenter.longitude} />
        )}
        {hasPin && (
          <Marker
            position={[latitude, longitude]}
            icon={markerIcon}
            draggable
            eventHandlers={{
              dragend: (event) => {
                const marker = event.target as L.Marker;
                const position = marker.getLatLng();
                onPick(position.lat, position.lng);
              },
            }}
          />
        )}
      </MapContainer>
    </div>
  );
}
