import React from "react";
import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { HotelCard } from "../components/planner/HotelCard";
import { HotelStay } from "../lib/types";

describe("HotelCard Component", () => {
  const mockHotel: HotelStay = {
    id: "stay-chiplun-riverview",
    name: "Riverview Highway Retreat [DEMO]",
    city: "Chiplun",
    location: { lat: 17.5323, lng: 73.5177 },
    rating: 4.3,
    star_category: 3,
    estimated_price_inr: 2600.0,
    price_label: "Demo Staging Rate / Night",
    has_secured_parking: true,
    has_ev_charging: true,
    is_bike_friendly: true,
    amenities: ["Gated Security", "Bike Wash Point"],
    is_demo_data: true,
    is_verified_quote: false,
    disclaimer: "DEMO DATA: Curated transit accommodation for trip planning simulation.",
  };

  it("renders demo stay badges prominently", () => {
    render(<HotelCard hotel={mockHotel} />);

    expect(screen.getByText(/SIMULATED DEMO STAY/i)).toBeInTheDocument();
    expect(screen.getByText(/Riverview Highway Retreat \[DEMO\]/i)).toBeInTheDocument();
    expect(screen.getByText(/Secure Parking/i)).toBeInTheDocument();
    expect(screen.getByText(/Bike Wash/i)).toBeInTheDocument();
  });

  it("renders the mandatory demo disclaimer", () => {
    render(<HotelCard hotel={mockHotel} />);
    expect(screen.getByText(/Curated transit accommodation for trip planning simulation/i)).toBeInTheDocument();
  });
});

