import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { AppLayout } from "../components/AppLayout";

describe("AppLayout", () => {
  it("renders product title", () => {
    render(
      <AppLayout>
        <div>content</div>
      </AppLayout>,
    );

    expect(screen.getByText(/Booking Timeline Studio/i)).toBeInTheDocument();
  });
});
