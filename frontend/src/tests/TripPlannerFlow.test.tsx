import React from "react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import HomePage from "../app/page";
import * as api from "../lib/api";
import { TripPlanResponse, CostBreakdown, HotelStay } from "../lib/types";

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
        message: "2-wheelers prohibited on Mumbai-Pune Expressway. Route diverted to NH-48 / Old NH-66.",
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
        polyline: [[18.922, 72.8347], [17.5323, 73.5177]],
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
        polyline: [[17.5323, 73.5177], [15.4909, 73.8278]],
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
    full_route_polyline: [[18.922, 72.8347], [17.5323, 73.5177], [15.4909, 73.8278]],
  };

  const updatedRecalculatedCost: CostBreakdown = {
    fuel_inr: 1900.0,
    tolls_inr: 0.0,
    hotel_inr: 1000.0,
    food_misc_inr: 2000.0,
    total_inr: 4900.0,
    cost_per_person_inr: 2450.0,
    travelers_count: 2,
    rooms_count: 1,
    currency: "INR",
    fuel_quantity: 18.3,
    fuel_unit: "L",
    is_verified_quote: false,
    disclaimer: "ESTIMATED SIMULATION: Rates are mock indicators.",
  };

  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("plans a trip, displays daily itinerary, allows swapping staging hotels, and recalculates budget dynamically", async () => {
    const planTripSpy = vi.spyOn(api, "planTrip").mockResolvedValue(mockPlanResponse);
    const recalcSpy = vi.spyOn(api, "recalculateTripCost").mockResolvedValue(updatedRecalculatedCost);

    render(<HomePage />);

    // 1. Initial Plan generation on mount
    await waitFor(() => {
      expect(planTripSpy).toHaveBeenCalledTimes(1);
    });

    // 2. Verify Itinerary Display
    expect(await screen.findByText("Mumbai, Maharashtra to Panaji, Goa Road Trip")).toBeInTheDocument();
    expect(screen.getByText(/Chiplun → Panaji, Goa/i)).toBeInTheDocument();
    expect(screen.getByText("BPCL COCO Highway Hub")).toBeInTheDocument();
    expect(screen.getByText("Destination reached! Journey concludes at Panaji, Goa.")).toBeInTheDocument();

    // 3. Verify Initial Cost Breakdown (₹6,500 total, ₹3,250 / person)
    expect(screen.getAllByText("₹6,500").length).toBeGreaterThanOrEqual(1);
    expect(screen.getAllByText("₹3,250").length).toBeGreaterThanOrEqual(1);

    // 4. Verify Hotel Display & Options
    expect(screen.getAllByText("Riverview Highway Retreat [DEMO]")[0]).toBeInTheDocument();
    const altHotelOption = screen.getByText("Chiplun Budget Residency [DEMO]");
    expect(altHotelOption).toBeInTheDocument();

    // 5. Interact: Click to swap hotel to Chiplun Budget Residency
    fireEvent.click(altHotelOption);

    // 6. Verify recalculateTripCost was called with the swapped hotel ID
    await waitFor(() => {
      expect(recalcSpy).toHaveBeenCalledTimes(1);
    });
    expect(recalcSpy).toHaveBeenCalledWith(
      expect.objectContaining({
        selected_hotel_ids: ["stay-chiplun-budget"],
        travelers: 2,
        total_distance_km: 585.0,
      })
    );

    // 7. Verify UI updated with recalculated budget (₹4,900 total, ₹2,450 / person)
    await waitFor(() => {
      expect(screen.getAllByText("₹4,900").length).toBeGreaterThanOrEqual(1);
      expect(screen.getAllByText("₹2,450").length).toBeGreaterThanOrEqual(1);
    });
  });

  it("triggers new trip plan when user clicks recalculate button with altered preferences", async () => {
    const planTripSpy = vi.spyOn(api, "planTrip").mockResolvedValue(mockPlanResponse);

    render(<HomePage />);

    await waitFor(() => {
      expect(planTripSpy).toHaveBeenCalledTimes(1);
    });

    // Change traveler count
    const travelersSelect = screen.getByDisplayValue("2 Travelers (1 Room)");
    fireEvent.change(travelersSelect, { target: { value: "4" } });

    // Click recalculate button
    const recalcButton = screen.getByRole("button", { name: /Recalculate Road-Trip Plan/i });
    fireEvent.click(recalcButton);

    await waitFor(() => {
      expect(planTripSpy).toHaveBeenCalledTimes(2);
    });

    expect(planTripSpy).toHaveBeenLastCalledWith(
      expect.objectContaining({
        preferences: expect.objectContaining({
          travelers: 4,
        }),
      })
    );
  });
});
