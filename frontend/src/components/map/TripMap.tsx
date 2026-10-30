"use client";

import React, { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { Maximize2, MapPin, X } from "lucide-react";
import "leaflet/dist/leaflet.css";

interface TripMapProps {
  polyline: [number, number][];
  origin?: { lat: number; lng: number; name?: string };
  destination?: { lat: number; lng: number; name?: string };
  stagingStops?: { lat: number; lng: number; name?: string }[];
  className?: string;
  isCompactPreview?: boolean;
}

export const TripMap: React.FC<TripMapProps> = ({
  polyline,
  origin,
  destination,
  stagingStops = [],
  className = "h-[280px] w-full rounded-2xl",
  isCompactPreview = false,
}) => {
  const mapContainerRef = useRef<HTMLDivElement>(null);
  const modalContainerRef = useRef<HTMLDivElement>(null);
  const mapInstanceRef = useRef<any>(null);
  const modalMapInstanceRef = useRef<any>(null);

  const [isExpanded, setIsExpanded] = useState<boolean>(false);
  const [mounted, setMounted] = useState<boolean>(false);

  useEffect(() => {
    setMounted(true);
  }, []);

  // Initialize or update the base compact map
  useEffect(() => {
    let isMounted = true;

    async function initMap() {
      if (!mapContainerRef.current) return;
      const L = (await import("leaflet")).default;

      if (!isMounted) return;

      if (mapInstanceRef.current) {
        mapInstanceRef.current.remove();
        mapInstanceRef.current = null;
      }

      const centerLat = origin ? origin.lat : 20.5937;
      const centerLng = origin ? origin.lng : 78.9629;

      const map = L.map(mapContainerRef.current, {
        zoomControl: !isCompactPreview,
        attributionControl: false,
      }).setView([centerLat, centerLng], 6);

      L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        maxZoom: 18,
      }).addTo(map);

      L.control
        .attribution({ position: "bottomright", prefix: false })
        .addAttribution('&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>')
        .addTo(map);

      const createIcon = (color: string, label: string) => {
        return L.divIcon({
          className: "custom-div-icon",
          html: `
            <div style="background-color: ${color}; color: white; border-radius: 9999px; width: 26px; height: 26px; display: flex; align-items: center; justify-content: center; font-weight: 800; font-size: 10px; border: 2px solid white; box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.3);">
              ${label}
            </div>
          `,
          iconSize: [26, 26],
          iconAnchor: [13, 13],
        });
      };

      if (polyline && polyline.length > 0) {
        const polylineLayer = L.polyline(polyline, {
          color: "#ea580c",
          weight: 4.5,
          opacity: 0.9,
          lineJoin: "round",
        }).addTo(map);

        map.fitBounds(polylineLayer.getBounds(), { padding: [30, 30] });
      }

      if (origin) {
        L.marker([origin.lat, origin.lng], { icon: createIcon("#16a34a", "A") })
          .addTo(map)
          .bindPopup(`<b>Origin:</b> ${origin.name || "Start"}`);
      }

      if (destination) {
        L.marker([destination.lat, destination.lng], { icon: createIcon("#dc2626", "B") })
          .addTo(map)
          .bindPopup(`<b>Destination:</b> ${destination.name || "End"}`);
      }

      stagingStops.forEach((st, idx) => {
        L.marker([st.lat, st.lng], { icon: createIcon("#d97706", `D${idx + 1}`) })
          .addTo(map)
          .bindPopup(`<b>Stop ${idx + 1}:</b> ${st.name || `Halt ${idx + 1}`}`);
      });

      mapInstanceRef.current = map;
    }

    // Only init compact map when not expanded (or re-init when closed)
    if (!isExpanded) {
      initMap();
    }

    return () => {
      isMounted = false;
      if (mapInstanceRef.current) {
        mapInstanceRef.current.remove();
        mapInstanceRef.current = null;
      }
    };
  }, [isExpanded, polyline, origin, destination, stagingStops, isCompactPreview]);

  // Initialize modal expanded map when opened
  useEffect(() => {
    let isMounted = true;
    if (!isExpanded) {
      if (modalMapInstanceRef.current) {
        modalMapInstanceRef.current.remove();
        modalMapInstanceRef.current = null;
      }
      return;
    }

    async function initExpandedMap() {
      if (!modalContainerRef.current) return;
      const L = (await import("leaflet")).default;
      if (!isMounted) return;

      const centerLat = origin ? origin.lat : 20.5937;
      const centerLng = origin ? origin.lng : 78.9629;

      const map = L.map(modalContainerRef.current, {
        zoomControl: true,
        attributionControl: false,
      }).setView([centerLat, centerLng], 6);

      L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        maxZoom: 18,
      }).addTo(map);

      L.control
        .attribution({ position: "bottomright", prefix: false })
        .addAttribution('&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>')
        .addTo(map);

      const createIcon = (color: string, label: string) => {
        return L.divIcon({
          className: "custom-div-icon",
          html: `
            <div style="background-color: ${color}; color: white; border-radius: 9999px; width: 30px; height: 30px; display: flex; align-items: center; justify-content: center; font-weight: 800; font-size: 11px; border: 2px solid white; box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.3);">
              ${label}
            </div>
          `,
          iconSize: [30, 30],
          iconAnchor: [15, 15],
        });
      };

      if (polyline && polyline.length > 0) {
        const polylineLayer = L.polyline(polyline, {
          color: "#ea580c",
          weight: 5,
          opacity: 0.9,
          lineJoin: "round",
        }).addTo(map);

        setTimeout(() => {
          if (isMounted && map) {
            map.invalidateSize();
            map.fitBounds(polylineLayer.getBounds(), { padding: [50, 50] });
          }
        }, 150);
      }

      if (origin) {
        L.marker([origin.lat, origin.lng], { icon: createIcon("#16a34a", "A") })
          .addTo(map)
          .bindPopup(`<b>Start:</b> ${origin.name || "Origin"}`);
      }

      if (destination) {
        L.marker([destination.lat, destination.lng], { icon: createIcon("#dc2626", "B") })
          .addTo(map)
          .bindPopup(`<b>Destination:</b> ${destination.name || "Destination"}`);
      }

      stagingStops.forEach((st, idx) => {
        L.marker([st.lat, st.lng], { icon: createIcon("#d97706", `D${idx + 1}`) })
          .addTo(map)
          .bindPopup(`<b>Transit Stop:</b> ${st.name || `Day ${idx + 1}`}`);
      });

      modalMapInstanceRef.current = map;
    }

    initExpandedMap();

    return () => {
      isMounted = false;
      if (modalMapInstanceRef.current) {
        modalMapInstanceRef.current.remove();
        modalMapInstanceRef.current = null;
      }
    };
  }, [isExpanded, polyline, origin, destination, stagingStops]);

  return (
    <>
      {/* Compact / Standard Map Container: hidden while modal is open */}
      <div
        className={`relative w-full overflow-hidden rounded-2xl border border-stone-200 shadow-sm bg-stone-100 group ${
          isExpanded ? "invisible" : ""
        }`}
      >
        <div ref={mapContainerRef} className={className} />

        {/* Top Badges */}
        <div className="absolute top-2.5 right-2.5 z-[1000] flex items-center gap-1.5">
          <div className="bg-white/90 backdrop-blur px-2.5 py-1 rounded-md text-[10px] font-bold text-stone-700 shadow-xs border border-stone-200">
            Leaflet • OSM (Zero-Spend)
          </div>
          <button
            type="button"
            onClick={() => setIsExpanded(true)}
            className="bg-white/95 hover:bg-white text-stone-800 p-1.5 rounded-md text-xs font-bold shadow-xs border border-stone-200 transition-colors flex items-center gap-1 cursor-pointer"
            title="Expand Map"
          >
            <Maximize2 className="w-3.5 h-3.5 text-[#176B52]" />
            <span className="text-[10px] hidden sm:inline">Expand</span>
          </button>
        </div>
      </div>

      {/* Expanded Modal rendered via Portal directly into document.body */}
      {isExpanded && mounted && typeof document !== "undefined"
        ? createPortal(
            <div className="fixed inset-0 z-[99999] flex items-center justify-center p-3 sm:p-6 bg-black/75 backdrop-blur-xs animate-in fade-in">
              <div
                className="bg-white w-full max-w-5xl h-[85vh] rounded-3xl shadow-2xl overflow-hidden border border-stone-200 flex flex-col"
                onClick={(e) => e.stopPropagation()}
              >
                <div className="px-6 py-4 border-b border-stone-200 flex items-center justify-between bg-stone-50">
                  <div className="flex items-center gap-2">
                    <MapPin className="w-5 h-5 text-[#176B52]" />
                    <h3 className="font-extrabold text-stone-900 text-base">
                      Interactive Route Map ({origin?.name || "A"} &rarr; {destination?.name || "B"})
                    </h3>
                  </div>
                  <button
                    type="button"
                    onClick={() => setIsExpanded(false)}
                    className="w-8 h-8 rounded-full bg-white border border-stone-200 text-stone-600 hover:bg-stone-100 flex items-center justify-center cursor-pointer"
                    title="Close"
                  >
                    <X className="w-4 h-4" />
                  </button>
                </div>

                <div className="flex-1 relative w-full h-full">
                  <div ref={modalContainerRef} className="w-full h-full" />
                </div>

                <div className="px-6 py-3 border-t border-stone-200 bg-stone-50 flex items-center justify-between text-xs text-stone-500">
                  <span>
                    {stagingStops.length} Overnight Staging Stops marked along corridor geometry
                  </span>
                  <button
                    type="button"
                    onClick={() => setIsExpanded(false)}
                    className="px-4 py-1.5 rounded-xl bg-stone-900 hover:bg-[#176B52] text-white font-bold text-xs cursor-pointer transition-colors"
                  >
                    Close Fullscreen Map
                  </button>
                </div>
              </div>
            </div>,
            document.body
          )
        : null}
    </>
  );
};
