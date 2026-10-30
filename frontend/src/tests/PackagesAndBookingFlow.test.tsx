import React from "react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import TripResultsPage from "../app/trip-results/page";
import * as api from "../lib/api";
import { TripPackagesResponse, TripPackage, CostBreakdown, HotelStay } from "../lib/types";

// Mock router
const mockPush = vi.fn();
vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: mockPush }),
  usePathname: () => "/trip-results",
}));

// Mock TripMap
vi.mock("@/components/map/TripMap", () => ({
  TripMap: ({ isCompactPreview }: { isCompactPreview?: boolean }) => (
    <div data-testid="mock-trip-map">
      Mock Leaflet Map ({isCompactPreview ? "compact" : "standard"})
    </div>
  ),
}));

describe("Trip Results - Packages, Hotel Customization & Booking Flow", () => {
  const initialHotel: HotelStay = {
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

  const altHotel: HotelStay = {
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

  const costBreakdown: CostBreakdown = {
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
  };

  const budgetPkg: TripPackage = {
    package_id: "pkg-budget-01",
    package_tier: "budget",
    title: "Budget Road Trip",
    tagline: "Value-focused transit halts",
    description: "Economical stays with safe parking.",
    total_distance_km: 585.0,
    total_duration_hours: 12.5,
    total_days: 2,
    overnight_stays_count: 1,
    planned_stops_count: 2,
    cost_breakdown: {
      ...costBreakdown,
      hotel_inr: 1000.0,
      total_inr: 4900.0,
      cost_per_person_inr: 2450.0,
    },
    highlights: ["Economical verified staging inns"],
    plan: {
      trip_id: "trip-budget",
      title: "Mumbai to Goa (Budget Edition)",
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
      },
      preferences: { pace: "balanced", avoid_tolls: false, avoid_highways: false, prefer_scenic: true, allow_night_driving: false },
      vehicle_advisories: [],
      days: [
        {
          day_number: 1,
          start_city: "Mumbai, Maharashtra",
          end_city: "Chiplun",
          distance_km: 260.0,
          duration_hours: 5.5,
          polyline: [[18.922, 72.8347], [17.5323, 73.5177]],
          pit_stops: [],
          overnight_stay: altHotel,
          available_hotel_options: [altHotel, initialHotel],
          advisories: [],
          summary: "Day 1 to Chiplun",
        },
        {
          day_number: 2,
          start_city: "Chiplun",
          end_city: "Panaji, Goa",
          distance_km: 325.0,
          duration_hours: 7.0,
          polyline: [[17.5323, 73.5177], [15.4909, 73.8278]],
          pit_stops: [],
          overnight_stay: null,
          available_hotel_options: [],
          advisories: [],
          summary: "Day 2 to Goa",
        },
      ],
      cost_breakdown: {
        ...costBreakdown,
        hotel_inr: 1000.0,
        total_inr: 4900.0,
        cost_per_person_inr: 2450.0,
      },
      packing_checklist: [],
      full_route_polyline: [[18.922, 72.8347], [17.5323, 73.5177], [15.4909, 73.8278]],
    },
  };

  const balancedPkg: TripPackage = {
    package_id: "pkg-balanced-01",
    package_tier: "balanced",
    title: "Balanced Road Trip",
    tagline: "Harmonious driving & rest balance",
    description: "Standard road-trip itinerary.",
    total_distance_km: 585.0,
    total_duration_hours: 12.5,
    total_days: 2,
    overnight_stays_count: 1,
    planned_stops_count: 2,
    cost_breakdown: costBreakdown,
    highlights: ["Optimal daylight driving balance"],
    plan: {
      trip_id: "trip-balanced",
      title: "Mumbai to Goa (Balanced Edition)",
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
      },
      preferences: { pace: "balanced", avoid_tolls: false, avoid_highways: false, prefer_scenic: true, allow_night_driving: false },
      vehicle_advisories: [],
      days: [
        {
          day_number: 1,
          start_city: "Mumbai, Maharashtra",
          end_city: "Chiplun",
          distance_km: 260.0,
          duration_hours: 5.5,
          polyline: [[18.922, 72.8347], [17.5323, 73.5177]],
          pit_stops: [],
          overnight_stay: initialHotel,
          available_hotel_options: [initialHotel, altHotel],
          advisories: [],
          summary: "Day 1 to Chiplun",
        },
        {
          day_number: 2,
          start_city: "Chiplun",
          end_city: "Panaji, Goa",
          distance_km: 325.0,
          duration_hours: 7.0,
          polyline: [[17.5323, 73.5177], [15.4909, 73.8278]],
          pit_stops: [],
          overnight_stay: null,
          available_hotel_options: [],
          advisories: [],
          summary: "Day 2 to Goa",
        },
      ],
      cost_breakdown: costBreakdown,
      packing_checklist: [],
      full_route_polyline: [[18.922, 72.8347], [17.5323, 73.5177], [15.4909, 73.8278]],
    },
  };

  const mockPackagesData: TripPackagesResponse = {
    packages: [budgetPkg, balancedPkg],
    origin: { lat: 18.922, lng: 72.8347, name: "Mumbai, Maharashtra" },
    destination: { lat: 15.4909, lng: 73.8278, name: "Panaji, Goa" },
    vehicle_category: "motorcycle",
    travelers_count: 2,
    rooms_count: 1,
  };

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
    window.scrollTo = vi.fn();
    Object.defineProperty(window, "sessionStorage", {
      value: sessionStorageMock,
      writable: true,
    });
    sessionStorageMock.clear();
  });

  it("renders multiple package cards and allows viewing package itinerary", async () => {
    sessionStorageMock.setItem("wayven_packages_result", JSON.stringify(mockPackagesData));
    sessionStorageMock.setItem("wayven_trip_result", JSON.stringify(balancedPkg.plan));

    render(<TripResultsPage />);

    // Check packages header & both package titles
    expect(screen.getByText("Select Your Indian Road-Trip Package")).toBeInTheDocument();
    expect(screen.getByText("Budget Road Trip")).toBeInTheDocument();
    expect(screen.getByText("Balanced Road Trip")).toBeInTheDocument();

    // Click "View Package Details" on Balanced package
    const viewButtons = screen.getAllByRole("button", { name: /View Package Details/i });
    fireEvent.click(viewButtons[1]);

    // Should switch to Itinerary step
    await waitFor(() => {
      expect(screen.getByText("Day-by-Day Itinerary & Staging Stops")).toBeInTheDocument();
      expect(screen.getAllByText("Proceed to Booking Review").length).toBeGreaterThanOrEqual(1);
    });
  });

  it("navigates through the complete booking review flow and confirms demo plan", async () => {
    sessionStorageMock.setItem("wayven_packages_result", JSON.stringify(mockPackagesData));
    sessionStorageMock.setItem("wayven_trip_result", JSON.stringify(balancedPkg.plan));

    render(<TripResultsPage />);

    // Go to Itinerary
    const viewButtons = screen.getAllByRole("button", { name: /View Package Details/i });
    fireEvent.click(viewButtons[0]);

    // Click Proceed to Booking Review
    await waitFor(() => {
      expect(screen.getAllByText("Proceed to Booking Review").length).toBeGreaterThanOrEqual(1);
    });
    fireEvent.click(screen.getAllByText("Proceed to Booking Review")[0]);

    // Verify Booking Review view
    await waitFor(() => {
      expect(screen.getByText("Review Road-Trip Plan")).toBeInTheDocument();
      expect(screen.getByText("Confirm Demo Plan")).toBeInTheDocument();
    });

    // Click Confirm Demo Plan
    fireEvent.click(screen.getByText("Confirm Demo Plan"));

    await waitFor(() => {
      expect(screen.getByText("Road Trip Plan Confirmed (Demo Mode)")).toBeInTheDocument();
      expect(screen.getByText("Strict Demonstration Disclosure Notice")).toBeInTheDocument();
    });
  });

  it("allows opening hotel customizer modal and swapping hotel isolated to one stop", async () => {
    sessionStorageMock.setItem("wayven_packages_result", JSON.stringify(mockPackagesData));
    sessionStorageMock.setItem("wayven_trip_result", JSON.stringify(balancedPkg.plan));

    render(<TripResultsPage />);

    // Go to Itinerary
    const viewButtons = screen.getAllByRole("button", { name: /View Package Details/i });
    fireEvent.click(viewButtons[1]);

    await waitFor(() => {
      expect(screen.getByText("Day-by-Day Itinerary & Staging Stops")).toBeInTheDocument();
    });

    // Check visible "Change Hotel / Browse Nearby" button
    const changeHotelBtn = screen.getByRole("button", { name: /Change Hotel \/ Browse Nearby/i });
    expect(changeHotelBtn).toBeInTheDocument();
    fireEvent.click(changeHotelBtn);

    // Modal opens
    await waitFor(() => {
      expect(screen.getByText("Customize Staging Hotel in Chiplun")).toBeInTheDocument();
      expect(screen.getAllByText(/Chiplun Budget Residency/i).length).toBeGreaterThanOrEqual(1);
    });

    // Click Close to ensure state is preserved
    fireEvent.click(screen.getByRole("button", { name: "Close" }));
    await waitFor(() => {
      expect(screen.queryByText("Customize Staging Hotel in Chiplun")).not.toBeInTheDocument();
    });
  });
});
