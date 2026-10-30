import React from "react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import HomePage from "../app/page";
import * as api from "../lib/api";
import { TripPlanResponse, TripParseResponse } from "../lib/types";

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

describe("AI Trip Planner Homepage Integration Test", () => {
  const mockPlanResponse: TripPlanResponse = {
    trip_id: "trip-ai-bengaluru-goa",
    title: "Bengaluru, Karnataka to Panaji, Goa Road Trip",
    is_simulated_data: true,
    route_provider: "mock",
    origin: { lat: 12.9716, lng: 77.5946, name: "Bengaluru, Karnataka" },
    destination: { lat: 15.4909, lng: 73.8278, name: "Panaji, Goa" },
    total_distance_km: 560.0,
    total_duration_hours: 11.5,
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
      pace: "balanced",
      avoid_tolls: true,
      avoid_highways: false,
      prefer_scenic: true,
      allow_night_driving: false,
      travelers: 2,
      hotel_budget: 2500,
      preferred_daily_distance: 300,
      max_driving_duration: 7.0,
    },
    vehicle_advisories: [],
    days: [],
    cost_breakdown: {
      fuel_inr: 1800.0,
      tolls_inr: 0.0,
      hotel_inr: 2500.0,
      food_misc_inr: 1500.0,
      total_inr: 5800.0,
      cost_per_person_inr: 2900.0,
      travelers_count: 2,
      rooms_count: 1,
      currency: "INR",
      fuel_quantity: 17.5,
      is_verified_quote: false,
      disclaimer: "Mock Rate",
    },
    packing_checklist: [],
    full_route_polyline: [[12.9716, 77.5946], [15.4909, 73.8278]],
  };

  const mockParseResponseComplete: TripParseResponse = {
    status: "complete",
    extracted_preferences: {
      origin: { lat: 12.9716, lng: 77.5946, name: "Bengaluru, Karnataka" },
      destination: { lat: 15.4909, lng: 73.8278, name: "Panaji, Goa" },
      start_date: "2026-11-20",
      vehicle_category: "motorcycle",
      vehicle_subtype: "adventure",
      fuel_type: "petrol",
      travelers: 2,
      hotel_budget: 2500.0,
      pace: "balanced",
      avoid_tolls: true,
      prefer_scenic: true,
      preferred_daily_distance: 300.0,
      max_driving_duration: 7.0,
    },
    missing_fields: [],
    assumptions: ["Assumed standard midscale hotel budget of ₹2,500/night.", "Assumed 2 travelers."],
    clarification_questions: [],
    ready_for_generation: true,
  };

  const mockParseResponseClarify: TripParseResponse = {
    status: "needs_clarification",
    extracted_preferences: {
      origin: null,
      destination: { lat: 15.4909, lng: 73.8278, name: "Panaji, Goa" },
      vehicle_category: "motorcycle",
      vehicle_subtype: "adventure",
      travelers: 1,
    },
    missing_fields: ["origin"],
    assumptions: ["Assumed solo rider."],
    clarification_questions: [
      {
        field: "origin",
        question: "Which city will you be departing from in India?",
        options: ["Bengaluru", "Mumbai", "Pune"],
      },
    ],
    ready_for_generation: false,
  };

  beforeEach(() => {
    vi.restoreAllMocks();
    mockPush.mockReset();
    sessionStorage.clear();
    // Default health mock
    vi.spyOn(api, "fetchHealth").mockResolvedValue({
      status: "healthy",
      service: "WayVen - India Road Trip Planner",
      version: "1.0.0",
      mode: "mock_mode",
      database: "connected",
      active_route_provider: "mock",
      active_hotel_provider: "mock",
      api_spending: "0.00 INR (100% Zero-Spend Architecture)",
      ai: {
        enabled: false,
        provider: "mock",
        healthy: true,
        model: "mock-roadtrip-v1",
        simulated: true,
        error: null,
      },
    });
  });

  it("switches seamlessly between 'Plan with AI' and 'Plan Manually' modes", async () => {
    render(<HomePage />);

    // Initially in manual mode
    expect(screen.getByTestId("mode-tab-manual")).toBeInTheDocument();
    expect(screen.getByTestId("mode-tab-ai")).toBeInTheDocument();
    expect(screen.getByText(/Let's Go/i)).toBeInTheDocument();

    // Click 'Plan with AI'
    fireEvent.click(screen.getByTestId("mode-tab-ai"));

    // AI planner elements should appear
    expect(await screen.findByTestId("ai-trip-planner")).toBeInTheDocument();
    expect(screen.getByText(/Mock AI Mode Active/i)).toBeInTheDocument();
    expect(screen.getByPlaceholderText(/Describe your road trip in ordinary words/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Analyze Road Trip/i })).toBeInTheDocument();

    // Switch back to 'Plan Manually'
    fireEvent.click(screen.getByTestId("mode-tab-manual"));
    expect(screen.getByText(/Let's Go/i)).toBeInTheDocument();
  });

  it("allows user to select example prompt, parses trip, displays editable extracted preferences and confirms to existing planTrip engine", async () => {
    const parseSpy = vi.spyOn(api, "parseTripWithAI").mockResolvedValueOnce(mockParseResponseComplete);
    const planTripSpy = vi.spyOn(api, "planTrip").mockResolvedValueOnce(mockPlanResponse);
    vi.spyOn(api, "fetchTripPackages").mockResolvedValueOnce({
      packages: [],
      origin: mockPlanResponse.origin,
      destination: mockPlanResponse.destination,
      vehicle_category: "motorcycle",
      travelers_count: 2,
      rooms_count: 1,
    });

    render(<HomePage />);

    // Switch to AI tab
    fireEvent.click(screen.getByTestId("mode-tab-ai"));
    await screen.findByTestId("ai-trip-planner");

    // Click an example prompt
    const exampleBtn = screen.getByRole("button", { name: /Bangalore to Goa/i });
    fireEvent.click(exampleBtn);

    // Verify AI parse endpoint was called
    await waitFor(() => {
      expect(parseSpy).toHaveBeenCalledWith(expect.stringContaining("Bangalore to Goa"));
    });

    // Extracted preferences and assumptions should render
    expect(await screen.findByText(/Extracted Trip Preferences \(Editable\)/i)).toBeInTheDocument();
    expect(screen.getByText(/AI Inferred Defaults/i)).toBeInTheDocument();
    expect(screen.getByText(/Assumed 2 travelers/i)).toBeInTheDocument();

    // Confirm button is present with trip summary
    expect(screen.getByText(/Trip Ready for Generation/i)).toBeInTheDocument();
    const confirmBtn = screen.getByRole("button", { name: /Confirm & Plan Road Trip/i });
    expect(confirmBtn).toBeInTheDocument();

    // User confirms and submits to deterministic engine
    fireEvent.click(confirmBtn);

    await waitFor(() => {
      expect(planTripSpy).toHaveBeenCalledTimes(1);
    });

    expect(planTripSpy).toHaveBeenCalledWith(
      expect.objectContaining({
        origin: expect.objectContaining({ name: expect.stringContaining("Bengaluru") }),
        destination: expect.objectContaining({ name: expect.stringContaining("Goa") }),
        vehicle: expect.objectContaining({ category: "motorcycle" }),
      })
    );

    // Navigates to existing trip-results page
    await waitFor(() => {
      expect(mockPush).toHaveBeenCalledWith("/trip-results");
    });
  });

  it("handles missing information and clarification flow preserving context", async () => {
    vi.spyOn(api, "parseTripWithAI").mockResolvedValueOnce(mockParseResponseClarify);
    const clarifySpy = vi.spyOn(api, "clarifyTripWithAI").mockResolvedValueOnce(mockParseResponseComplete);

    render(<HomePage />);
    fireEvent.click(screen.getByTestId("mode-tab-ai"));
    await screen.findByTestId("ai-trip-planner");

    // Type incomplete prompt
    const textarea = screen.getByPlaceholderText(/Describe your road trip/i);
    fireEvent.change(textarea, { target: { value: "Motorcycle trip to Goa" } });
    fireEvent.click(screen.getByRole("button", { name: /Analyze Road Trip/i }));

    // Clarification question should appear
    expect(await screen.findByText(/Which city will you be departing from in India\?/i)).toBeInTheDocument();

    // Quick option chips should be clickable
    const bengaluruChip = screen.getByRole("button", { name: /\+ Bengaluru/i });
    expect(bengaluruChip).toBeInTheDocument();

    fireEvent.click(bengaluruChip);

    await waitFor(() => {
      expect(clarifySpy).toHaveBeenCalledWith(
        "Bengaluru",
        mockParseResponseClarify.extracted_preferences
      );
    });

    // Should now transition to complete state
    expect(await screen.findByText(/Trip Ready for Generation/i)).toBeInTheDocument();
  });

  it("displays error banner and retry button when AI parsing fails", async () => {
    const parseSpy = vi.spyOn(api, "parseTripWithAI")
      .mockRejectedValueOnce(new Error("AI service temporarily unavailable"))
      .mockResolvedValueOnce(mockParseResponseComplete);

    render(<HomePage />);
    fireEvent.click(screen.getByTestId("mode-tab-ai"));
    await screen.findByTestId("ai-trip-planner");

    const textarea = screen.getByPlaceholderText(/Describe your road trip/i);
    fireEvent.change(textarea, { target: { value: "Delhi to Jaipur road trip" } });
    fireEvent.click(screen.getByRole("button", { name: /Analyze Road Trip/i }));

    // Error message and retry button appear
    expect(await screen.findByText(/AI service temporarily unavailable/i)).toBeInTheDocument();
    const retryBtn = screen.getByRole("button", { name: /Retry/i });
    expect(retryBtn).toBeInTheDocument();

    // Click retry
    fireEvent.click(retryBtn);

    await waitFor(() => {
      expect(parseSpy).toHaveBeenCalledTimes(2);
    });

    expect(await screen.findByText(/Trip Ready for Generation/i)).toBeInTheDocument();
  });
});

