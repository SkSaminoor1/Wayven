"use client";

import React, { useEffect, useRef } from "react";
import "leaflet/dist/leaflet.css";

interface TripMapProps {
  polyline: [number, number][];
  origin?: { lat: number; lng: number; name?: string };
  destination?: { lat: number; lng: number; name?: string };
  stagingStops?: { lat: number; lng: number; name?: string }[];
  className?: string;
}

export const TripMap: React.FC<TripMapProps> = ({
  polyline,
  origin,
  destination,
  stagingStops = [],
  className = "h-[450px] w-full rounded-2xl",
}) => {
  const mapContainerRef = useRef<HTMLDivElement>(null);
  const mapInstanceRef = useRef<any>(null);

  useEffect(() => {
    let isMounted = true;

    async function initMap() {
      if (!mapContainerRef.current) return;
      const L = (await import("leaflet")).default;

      if (!isMounted) return;

      // Clean existing instance
      if (mapInstanceRef.current) {
        mapInstanceRef.current.remove();
        mapInstanceRef.current = null;
      }

      // Default center: India center approx (20.5937, 78.9629)
      const centerLat = origin ? origin.lat : 20.5937;
      const centerLng = origin ? origin.lng : 78.9629;

      const map = L.map(mapContainerRef.current, {
        zoomControl: true,
        attributionControl: false,
      }).setView([centerLat, centerLng], 6);

      // Free OpenStreetMap Tile Layer (Zero API spend)
      L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        maxZoom: 18,
      }).addTo(map);

      // Attribution
      L.control
        .attribution({ position: "bottomright", prefix: false })
        .addAttribution('&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>')
        .addTo(map);

      // Custom Pin Icons using SVG
      const createIcon = (color: string, label: string) => {
        return L.divIcon({
          className: "custom-div-icon",
          html: `
            <div style="background-color: ${color}; color: white; border-radius: 9999px; width: 28px; height: 28px; display: flex; align-items: center; justify-content: center; font-weight: 800; font-size: 11px; border: 2px solid white; box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.3);">
              ${label}
            </div>
          `,
          iconSize: [28, 28],
          iconAnchor: [14, 14],
        });
      };

      // Add Polyline
      if (polyline && polyline.length > 0) {
        const polylineLayer = L.polyline(polyline, {
          color: "#ea580c", // Warm saffron orange
          weight: 5,
          opacity: 0.85,
          lineJoin: "round",
        }).addTo(map);

        map.fitBounds(polylineLayer.getBounds(), { padding: [40, 40] });
      }

      // Origin Pin
      if (origin) {
        L.marker([origin.lat, origin.lng], { icon: createIcon("#16a34a", "A") })
          .addTo(map)
          .bindPopup(`<b>Start:</b> ${origin.name || "Origin"}`);
      }

      // Destination Pin
      if (destination) {
        L.marker([destination.lat, destination.lng], { icon: createIcon("#dc2626", "B") })
          .addTo(map)
          .bindPopup(`<b>Destination:</b> ${destination.name || "Destination"}`);
      }

      // Staging Stops Pins
      stagingStops.forEach((st, idx) => {
        L.marker([st.lat, st.lng], { icon: createIcon("#d97706", `D${idx + 1}`) })
          .addTo(map)
          .bindPopup(`<b>Transit Stop:</b> ${st.name || `Day ${idx + 1}`}`);
      });

      mapInstanceRef.current = map;
    }

    initMap();

    return () => {
      isMounted = false;
      if (mapInstanceRef.current) {
        mapInstanceRef.current.remove();
        mapInstanceRef.current = null;
      }
    };
  }, [polyline, origin, destination, stagingStops]);

  return (
    <div className="relative w-full overflow-hidden rounded-2xl border border-stone-200 shadow-sm bg-stone-100">
      <div ref={mapContainerRef} className={className} />
      <div className="absolute top-3 right-3 z-[1000] bg-white/90 backdrop-blur px-2.5 py-1 rounded-md text-[10px] font-bold text-stone-700 shadow-sm border border-stone-200">
        Leaflet • OpenStreetMap (Zero-Spend)
      </div>
    </div>
  );
};

