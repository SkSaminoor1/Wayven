import React from "react";
import { describe, it, expect, vi } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import { VehicleSelector } from "../components/planner/VehicleSelector";
import { VehicleProfile } from "../lib/types";

describe("VehicleSelector Component", () => {
  const initialCar: VehicleProfile = {
    category: "car",
    subtype: "suv",
    fuel_type: "diesel",
    mileage_kmpl: 16.0,
    tank_range_km: 550.0,
  };

  it("renders both Four Wheeler and Two Wheeler options", () => {
    const handleChange = vi.fn();
    render(<VehicleSelector value={initialCar} onChange={handleChange} />);

    expect(screen.getByText(/Four Wheeler/i)).toBeInTheDocument();
    expect(screen.getByText(/Two Wheeler/i)).toBeInTheDocument();
  });

  it("calls onChange with motorcycle defaults when motorcycle is clicked", () => {
    const handleChange = vi.fn();
    render(<VehicleSelector value={initialCar} onChange={handleChange} />);

    const bikeButton = screen.getByText(/Two Wheeler/i);
    fireEvent.click(bikeButton);

    expect(handleChange).toHaveBeenCalledWith(
      expect.objectContaining({
        category: "motorcycle",
        subtype: "adventure",
      })
    );
  });

  it("displays Indian Expressway Restrictions warning when category is motorcycle", () => {
    const bikeProfile: VehicleProfile = {
      category: "motorcycle",
      subtype: "adventure",
      fuel_type: "petrol",
      mileage_kmpl: 30.0,
      tank_range_km: 350.0,
    };
    const handleChange = vi.fn();
    render(<VehicleSelector value={bikeProfile} onChange={handleChange} />);

    expect(screen.getByText(/Indian Expressway Restrictions Enabled/i)).toBeInTheDocument();
  });
});

