export type VehicleCategory = 'car' | 'motorcycle';

export type VehicleSubtype =
  | 'hatchback'
  | 'sedan'
  | 'suv'
  | 'car_ev'
  | 'commuter'
  | 'cruiser'
  | 'adventure'
  | 'sport_tourer';

export type FuelType = 'petrol' | 'diesel' | 'ev';

export type TravelPace = 'chill' | 'balanced' | 'hardcore';

export interface GeoPoint {
  lat: number;
  lng: number;
  name?: string;
}

export interface VehicleProfile {
  category: VehicleCategory;
  subtype: VehicleSubtype;
  fuel_type: FuelType;
  mileage_kmpl: number;
  tank_range_km: number;
  ground_clearance_mm?: number;
}

export interface TripPreferences {
  pace: TravelPace;
  avoid_tolls: boolean;
  avoid_highways: boolean;
  prefer_scenic: boolean;
  allow_night_driving: boolean;
  travelers?: number;
  hotel_budget?: number;
  preferred_daily_distance?: number;
  max_driving_duration?: number;
}

export interface AdvisoryItem {
  severity: 'info' | 'warning' | 'critical';
  category: string;
  title: string;
  message: string;
  action_item?: string;
}

export interface HotelStay {
  id: string;
  name: string;
  city: string;
  location: GeoPoint;
  tier?: 'budget' | 'midscale' | 'premium';
  rating: number;
  star_category: number;
  estimated_price_inr: number;
  price_label: string;
  quote_type?: string;
  is_verified_quote: boolean;
  has_secured_parking: boolean;
  has_ev_charging: boolean;
  is_bike_friendly: boolean;
  contact_phone?: string;
  amenities: string[];
  is_demo_data: boolean;
  rooms_allocated?: number;
  disclaimer: string;
}

export interface WaypointStop {
  stop_order: number;
  stop_type: 'fuel' | 'food_chai' | 'scenic_viewpoint' | 'border_check' | 'overnight_halt';
  name: string;
  lat: number;
  lng: number;
  stop_after_km: number;
  recommended_duration_min: number;
  note?: string;
}

export interface ItineraryDay {
  day_number: number;
  date?: string;
  start_city: string;
  end_city: string;
  distance_km: number;
  duration_hours: number;
  polyline: [number, number][];
  pit_stops: WaypointStop[];
  overnight_stay?: HotelStay | null;
  available_hotel_options?: HotelStay[];
  candidate_stops_evaluated?: any[];
  advisories: AdvisoryItem[];
  summary: string;
}

export interface CostBreakdown {
  fuel_inr: number;
  tolls_inr: number;
  hotel_inr: number;
  food_misc_inr: number;
  total_inr: number;
  cost_per_person_inr: number;
  travelers_count: number;
  rooms_count: number;
  currency: string;
  fuel_quantity: number;
  fuel_unit?: string;
  quote_classification?: string;
  is_verified_quote: boolean;
  disclaimer: string;
}

export interface ChecklistCategory {
  category_name: string;
  items: string[];
}

export interface TripPlanResponse {
  trip_id: string;
  title: string;
  is_simulated_data: boolean;
  route_provider: string;
  origin: GeoPoint;
  destination: GeoPoint;
  total_distance_km: number;
  total_duration_hours: number;
  total_days: number;
  vehicle_profile: VehicleProfile;
  preferences: TripPreferences;
  vehicle_advisories: AdvisoryItem[];
  days: ItineraryDay[];
  cost_breakdown: CostBreakdown;
  packing_checklist: ChecklistCategory[];
  full_route_polyline: [number, number][];
}

export interface TripPlanRequest {
  origin: GeoPoint;
  destination: GeoPoint;
  start_date?: string;
  vehicle: VehicleProfile;
  preferences: TripPreferences;
}

export interface CorridorPreset {
  id: string;
  title: string;
  description: string;
  origin: GeoPoint;
  destination: GeoPoint;
  distance_km: number;
  duration_hours: number;
  recommended_days_car: number;
  recommended_days_bike: number;
  polyline: [number, number][];
}

export type PackageTier = 'budget' | 'balanced' | 'comfort' | 'scenic' | 'flexible';

export interface TripPackage {
  package_id: string;
  package_tier: PackageTier;
  title: string;
  tagline: string;
  description: string;
  total_distance_km: number;
  total_duration_hours: number;
  total_days: number;
  overnight_stays_count: number;
  planned_stops_count: number;
  cost_breakdown: CostBreakdown;
  plan: TripPlanResponse;
  highlights: string[];
}

export interface TripPackagesResponse {
  packages: TripPackage[];
  origin: GeoPoint;
  destination: GeoPoint;
  departure_date?: string;
  vehicle_category: string;
  travelers_count: number;
  rooms_count: number;
}

// ── AI Trip Planner Types ──────────────────────────────────────────────────
export type AIParseStatus = 'complete' | 'needs_clarification' | 'invalid';

export interface ClarificationQuestion {
  field: string;
  question: string;
  options?: string[];
}

export interface ExtractedTripPreferences {
  origin?: GeoPoint | null;
  destination?: GeoPoint | null;
  start_date?: string | null;
  vehicle_category?: VehicleCategory | null;
  vehicle_subtype?: VehicleSubtype | null;
  fuel_type?: FuelType | null;
  mileage_kmpl?: number | null;
  tank_range_km?: number | null;
  travelers?: number | null;
  rooms_count?: number | null;
  hotel_budget?: number | null;
  pace?: TravelPace | null;
  preferred_daily_distance?: number | null;
  max_driving_duration?: number | null;
  avoid_tolls?: boolean | null;
  prefer_scenic?: boolean | null;
  raw_origin_text?: string | null;
  raw_destination_text?: string | null;
}

export interface TripParseResponse {
  status: AIParseStatus;
  extracted_preferences: ExtractedTripPreferences;
  missing_fields: string[];
  assumptions: string[];
  clarification_questions: ClarificationQuestion[];
  ready_for_generation: boolean;
  structured_plan_request?: TripPlanRequest | null;
}

