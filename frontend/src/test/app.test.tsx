import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";
import { brandConfig } from "@/config/brand.config";
import { navigationItems } from "@/config/navigation.config";
import { LoginPage } from "@/pages/AuthPages";
import { formatDuration, formatLatency } from "@/utils";

describe("Mithra Voice AI Frontend", () => {
  it("loads centralized branding configuration", () => {
    expect(brandConfig.companyName).toBe("UNIQ MIND TECH");
    expect(brandConfig.productName).toBe("Mithra Voice AI");
  });

  it("gates billing navigation behind payment feature flag", () => {
    const billingItem = navigationItems.find((i) => i.path === "/billing");
    expect(billingItem?.requiresPayment).toBe(true);
    const visibleInFreeMode = navigationItems.filter((i) => !i.requiresPayment);
    expect(visibleInFreeMode.some((i) => i.path === "/billing")).toBe(false);
    expect(visibleInFreeMode.length).toBeGreaterThanOrEqual(10);
  });

  it("formats real latency and duration without fabricating missing values", () => {
    expect(formatLatency(null)).toBe("N/A");
    expect(formatLatency(undefined)).toBe("N/A");
    expect(formatLatency(245.4)).toBe("245 ms");
    expect(formatDuration(null)).toBe("—");
    expect(formatDuration(75)).toBe("1m 15s");
  });

  it("renders LoginPage form controls", () => {
    render(
      <MemoryRouter>
        <LoginPage />
      </MemoryRouter>,
    );
    expect(screen.getByRole("heading", { name: /sign in/i })).toBeInTheDocument();
    expect(screen.getByPlaceholderText("you@company.com")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /sign in/i })).toBeInTheDocument();
  });
});
