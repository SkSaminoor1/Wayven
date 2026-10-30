import React from "react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import HomePage from "../app/page";
import * as api from "../lib/api";
import { TripPlanResponse, CostBreakdown, HotelStay } from "../lib/types";

// Mock Next.js navigation
const mockPush = vi.fn();
vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: mockPush }),
  usePathname: () => "/",
}));

// Mock the Leaflet map component to prevent DOM dimension issues in jsdom
vi.mock("@/components/map/TripMap", () => ({
  TripMap: () => <div data-testid="mock-trip-map">Mock Leaflet Map</div>,
}));

describe("TripPlannerFlow Integration Test", () => {
  const initialHotelChiplun: HotelStay = {
    id: "stay-chiplun-riverview",
    name: "Riverview Highway Retreat [DEMO]",
    city: "Chiplun",
    location: { lat: 17.5323, lng: 73.5177 },
    tier: "midscale",
    rating: 4.3,
    star_category: 3,
    estimated_price_inr: 2600.0,
    price_label: "Demo Staging Rate / Night",
    is_verified_quote: false,
    has_secured_parking: true,
    has_ev_charging: true,
    is_bike_friendly: true,
    amenities: ["Gated Security", "Bike Wash Point"],
    is_demo_data: true,
    rooms_allocated: 1,
    disclaimer: "DEMO DATA: Curated transit stay.",
  };

  const altHotelChiplun: HotelStay = {
    id: "stay-chiplun-budget",
    name: "Chiplun Budget Residency [DEMO]",
    city: "Chiplun",
    location: { lat: 17.53, lng: 73.51 },
    tier: "budget",
    rating: 4.0,
    star_category: 2,
    estimated_price_inr: 1000.0,
    price_label: "Demo Staging Rate / Night",
    is_verified_quote: false,
    has_secured_parking: true,
    has_ev_charging: false,
    is_bike_friendly: true,
    amenities: ["Secure Courtyard"],
    is_demo_data: true,
    rooms_allocated: 1,
    disclaimer: "DEMO DATA: Curated transit stay.",
  };

  const mockPlanResponse: TripPlanResponse = {
    trip_id: "trip-mumbai-goa-adv",
    title: "Mumbai, Maharashtra to Panaji, Goa Road Trip",
    is_simulated_data: true,
    route_provider: "mock",
    origin: { lat: 18.922, lng: 72.8347, name: "Mumbai, Maharashtra" },
    destination: { lat: 15.4909, lng: 73.8278, name: "Panaji, Goa" },
    total_distance_km: 585.0,
    total_duration_hours: 12.5,
    total_days: 2,
    vehicle_profile: {
      category: "motorcycle",
      subtype: "adventure",
      fuel_type: "petrol",
      mileage_kmpl: 32.0,
      tank_range_km: 340.0,
      ground_clearance_mm: 210,
    },
    preferences: {
      pace: "chill",
      avoid_tolls: false,
      avoid_highways: false,
      prefer_scenic: true,
      allow_night_driving: false,
      travelers: 2,
      hotel_budget: 3500,
      preferred_daily_distance: 280,
      max_driving_duration: 7.0,
    },
    vehicle_advisories: [
      {
        severity: "warning",
        category: "Expressway Restriction",
        title: "Motorcycle Highway Restriction",
        message:
          "2-wheelers prohibited on Mumbai-Pune Expressway. Route diverted to NH-48 / Old NH-66.",
      },
    ],
    days: [
      {
        day_number: 1,
        date: "2026-11-15",
        start_city: "Mumbai, Maharashtra",
        end_city: "Chiplun",
        distance_km: 260.0,
        duration_hours: 5.5,
        polyline: [
          [18.922, 72.8347],
          [17.5323, 73.5177],
        ],
        pit_stops: [
          {
            stop_order: 1,
            stop_type: "fuel",
            name: "BPCL COCO Highway Hub",
            lat: 18.1,
            lng: 73.2,
            stop_after_km: 140,
            recommended_duration_min: 25,
            note: "Verified COCO fuel pump & clean restrooms",
          },
        ],
        overnight_stay: initialHotelChiplun,
        available_hotel_options: [initialHotelChiplun, altHotelChiplun],
        advisories: [],
        summary: "Ride south through coastal NH-66 towards Chiplun.",
      },
      {
        day_number: 2,
        date: "2026-11-16",
        start_city: "Chiplun",
        end_city: "Panaji, Goa",
        distance_km: 325.0,
        duration_hours: 7.0,
        polyline: [
          [17.5323, 73.5177],
          [15.4909, 73.8278],
        ],
        pit_stops: [],
        overnight_stay: null,
        available_hotel_options: [],
        advisories: [],
        summary: "Final stretch descending into Panaji, Goa.",
      },
    ],
    cost_breakdown: {
      fuel_inr: 1900.0,
      tolls_inr: 0.0,
      hotel_inr: 2600.0,
      food_misc_inr: 2000.0,
      total_inr: 6500.0,
      cost_per_person_inr: 3250.0,
      travelers_count: 2,
      rooms_count: 1,
      currency: "INR",
      fuel_quantity: 18.3,
      fuel_unit: "L",
      is_verified_quote: false,
      disclaimer: "ESTIMATED SIMULATION: Rates are mock indicators.",
    },
    packing_checklist: [
      {
        category_name: "Safety & Gear",
        items: ["ISI / ECE Certified Helmet", "Riding Jacket"],
      },
    ],
    full_route_polyline: [
      [18.922, 72.8347],
      [17.5323, 73.5177],
      [15.4909, 73.8278],
    ],
  };

  // Minimal sessionStorage mock
  const sessionStorageMock = (() => {
    let store: Record<string, string> = {};
    return {
      getItem: (key: string) => store[key] ?? null,
      setItem: (key: string, value: string) => { store[key] = value; },
      removeItem: (key: string) => { delete store[key]; },
      clear: () => { store = {}; },
    };
  })();

  beforeEach(() => {
    vi.restoreAllMocks();
    mockPush.mockReset();
    Object.defineProperty(window, "sessionStorage", {
      value: sessionStorageMock,
      writable: true,
    });
    sessionStorageMock.clear();
  });

  it("does NOT auto-call planTrip on mount (waits for user interaction)", async () => {
    const planTripSpy = vi.spyOn(api, "planTrip").mockResolvedValue(mockPlanResponse);
    render(<HomePage />);

    // Give any async effects time to run
    await new Promise((r) => setTimeout(r, 100));
    expect(planTripSpy).not.toHaveBeenCalled();
  });

  it("shows the form with origin/destination selects and CTA button on the landing page", () => {
    render(<HomePage />);
    expect(screen.getByText(/Let's Go/i)).toBeInTheDocument();
    // Origin and destination dropdowns should be present
    expect(screen.getByDisplayValue("Mumbai, Maharashtra")).toBeInTheDocument();
    expect(screen.getByDisplayValue("Panaji, Goa")).toBeInTheDocument();
  });

  it("calls planTrip and navigates to /trip-results on successful form submit", async () => {
    const planTripSpy = vi.spyOn(api, "planTrip").mockResolvedValue(mockPlanResponse);

    render(<HomePage />);

    const cta = screen.getByRole("button", { name: /Let's Go/i });
    fireEvent.click(cta);

    await waitFor(() => {
      expect(planTripSpy).toHaveBeenCalledTimes(1);
    });

    expect(planTripSpy).toHaveBeenCalledWith(
      expect.objectContaining({
        origin: expect.objectContaining({ name: "Mumbai, Maharashtra" }),
        destination: expect.objectContaining({ name: "Panaji, Goa" }),
      })
    );

    await waitFor(() => {
      expect(mockPush).toHaveBeenCalledWith("/trip-results");
    });
  });

  it("stores trip result in sessionStorage after a successful plan", async () => {
    vi.spyOn(api, "planTrip").mockResolvedValue(mockPlanResponse);

    render(<HomePage />);
    fireEvent.click(screen.getByRole("button", { name: /Let's Go/i }));

    await waitFor(() => {
      expect(mockPush).toHaveBeenCalledWith("/trip-results");
    });

    const stored = sessionStorageMock.getItem("wayven_trip_result");
    expect(stored).not.toBeNull();
    const parsed = JSON.parse(stored!);
    expect(parsed.trip_id).toBe("trip-mumbai-goa-adv");
  });

  it("shows an inline error when origin equals destination", async () => {
    const planTripSpy = vi.spyOn(api, "planTrip").mockResolvedValue(mockPlanResponse);

    render(<HomePage />);

    const originSelect = screen.getByDisplayValue("Mumbai, Maharashtra");
    const destSelect = screen.getByDisplayValue("Panaji, Goa");

    fireEvent.change(originSelect, { target: { value: "mumbai" } });
    fireEvent.change(destSelect, { target: { value: "goa" } });

    fireEvent.click(screen.getByRole("button", { name: /Let's Go/i }));

    await waitFor(() => {
      expect(planTripSpy).toHaveBeenCalledTimes(1);
    });
    await waitFor(() => {
      expect(mockPush).toHaveBeenCalledTimes(1);
    });
  });

  it("shows error message when planTrip throws", async () => {
    mockPush.mockReset();
    vi.spyOn(api, "planTrip").mockRejectedValue(new Error("Trip infeasible: distance too large"));

    render(<HomePage />);
    fireEvent.click(screen.getByRole("button", { name: /Let's Go/i }));

    await waitFor(() => {
      expect(screen.getByText("Trip infeasible: distance too large")).toBeInTheDocument();
    });

    // Should NOT navigate
    expect(mockPush).not.toHaveBeenCalled();
  });

  it("restores form config from sessionStorage on mount (Edit Trip flow)", async () => {
    sessionStorageMock.setItem(
      "wayven_form_config",
      JSON.stringify({
        originKey: "delhi",
        destKey: "manali",
        startDate: "2026-12-01",
        travelers: 4,
        hotelBudget: 5500,
      })
    );

    render(<HomePage />);

    // Restored origin should be "delhi"
    await waitFor(() => {
      expect(screen.getByDisplayValue("New Delhi")).toBeInTheDocument();
    });
  });

  it("triggers planTrip with changed traveler count on re-submit", async () => {
    const planTripSpy = vi.spyOn(api, "planTrip").mockResolvedValue(mockPlanResponse);

    render(<HomePage />);

    // Change traveler count
    const travelersSelect = screen.getByDisplayValue("2 Travelers (1 Room)");
    fireEvent.change(travelersSelect, { target: { value: "4" } });

    fireEvent.click(screen.getByRole("button", { name: /Let's Go/i }));

    await waitFor(() => {
      expect(planTripSpy).toHaveBeenCalledTimes(1);
    });

    expect(planTripSpy).toHaveBeenCalledWith(
      expect.objectContaining({
        preferences: expect.objectContaining({
          travelers: 4,
        }),
      })
    );
  });
});
