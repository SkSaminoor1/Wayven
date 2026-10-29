import React from "react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import { HealthCheckWidget } from "../components/shared/HealthCheckWidget";
import * as api from "../lib/api";

describe("HealthCheckWidget Component", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("renders healthy backend diagnostics when api call succeeds", async () => {
    vi.spyOn(api, "fetchHealth").mockResolvedValueOnce({
      status: "healthy",
      service: "WayVen - India Road Trip Planner",
      version: "1.0.0",
      mode: "mock_mode",
      database: "connected",
      active_route_provider: "mock",
      active_hotel_provider: "mock",
      api_spending: "0.00 INR (100% Zero-Spend Architecture)",
    });

    render(<HealthCheckWidget />);

    await waitFor(() => {
      expect(screen.getByText(/WayVen Foundation Health Status/i)).toBeInTheDocument();
      expect(screen.getByText(/healthy/i)).toBeInTheDocument();
      expect(screen.getByText(/connected/i)).toBeInTheDocument();
      expect(screen.getByText(/₹0.00 INR/i)).toBeInTheDocument();
    });
  });

  it("gracefully displays independent mode when backend is unreachable", async () => {
    vi.spyOn(api, "fetchHealth").mockRejectedValueOnce(
      new Error("Backend service unreachable")
    );

    render(<HealthCheckWidget />);

    await waitFor(() => {
      expect(screen.getByText(/Backend Server Independent Mode/i)).toBeInTheDocument();
      expect(screen.getByText(/The frontend operates independently/i)).toBeInTheDocument();
    });
  });
});

