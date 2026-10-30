import {
  TripPlanRequest,
  TripPlanResponse,
  TripPackagesResponse,
  CorridorPreset,
  CostBreakdown,
  HotelStay,
  VehicleProfile,
  TripParseResponse,
  ExtractedTripPreferences,
} from "./types";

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

export async function fetchTripPackages(request: TripPlanRequest): Promise<TripPackagesResponse> {
  const res = await fetch(`${API_BASE_URL}/trips/packages`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(request),
  });

  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}));
    throw new Error(errorData.detail || "Failed to generate road-trip packages");
  }

  return res.json();
}

export interface RecalculateCostPayload {
  total_distance_km: number;
  total_days: number;
  vehicle: VehicleProfile;
  travelers: number;
  selected_hotel_ids: string[];
  include_tolls?: boolean;
  include_food?: boolean;
  daily_food_budget_per_person_inr?: number;
}

export async function recalculateTripCost(payload: RecalculateCostPayload): Promise<CostBreakdown> {
  const res = await fetch(`${API_BASE_URL}/trips/recalculate-cost`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      ...payload,
      include_tolls: payload.include_tolls ?? true,
      include_food: payload.include_food ?? true,
      daily_food_budget_per_person_inr: payload.daily_food_budget_per_person_inr ?? 750.0,
    }),
  });

  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}));
    throw new Error(errorData.detail || "Failed to recalculate cost breakdown");
  }

  return res.json();
}

export async function parseTripWithAI(
  prompt: string,
  contextPreferences?: ExtractedTripPreferences
): Promise<TripParseResponse> {
  const res = await fetch(`${API_BASE_URL}/ai/parse-trip`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      user_prompt: prompt,
      context_preferences: contextPreferences || null,
    }),
  });

  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}));
    throw new Error(errorData.detail || "Failed to analyze trip description with AI.");
  }

  return res.json();
}

export async function clarifyTripWithAI(
  userResponse: string,
  previousPreferences: ExtractedTripPreferences
): Promise<TripParseResponse> {
  const res = await fetch(`${API_BASE_URL}/ai/clarify-trip`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      user_response: userResponse,
      previous_preferences: previousPreferences,
    }),
  });

  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}));
    throw new Error(errorData.detail || "Failed to submit clarification to AI.");
  }

  return res.json();
}
