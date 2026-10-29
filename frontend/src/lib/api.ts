import { TripPlanRequest, TripPlanResponse, CorridorPreset } from "./types";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

export async function fetchHealth() {
  const res = await fetch(`${API_BASE_URL}/health`, { cache: "no-store" });
  if (!res.ok) throw new Error("Backend service unreachable");
  return res.json();
}

export async function fetchFeaturedCorridors(): Promise<CorridorPreset[]> {
  try {
    const res = await fetch(`${API_BASE_URL}/corridors/featured`, { next: { revalidate: 3600 } });
    if (!res.ok) throw new Error("Failed to fetch corridors");
    return res.json();
  } catch (err) {
    console.warn("Falling back to local static corridors:", err);
    return [];
  }
}

export async function planTrip(request: TripPlanRequest): Promise<TripPlanResponse> {
  const res = await fetch(`${API_BASE_URL}/trips/plan`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(request),
  });

  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}));
    throw new Error(errorData.detail || "Failed to calculate road-trip plan");
  }

  return res.json();
}

