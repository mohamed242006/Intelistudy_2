/**
 * "Back to <parent>" on every page with a breadcrumb (2026-11-30). The target is the page's logical parent (the last
 * linked crumb), never browser history, so it is the same after a reload, from a bookmark or in a new tab.
 */
import { render, screen, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { BackLink, Breadcrumb, parentOf } from "@/design-system/compositions/Breadcrumb";
import { tokenStore } from "@/lib/auth/token-store";
import { HOSTILE } from "../helpers/data";

vi.mock("next/navigation", async () => (await import("../helpers/navigation")).navigationMock());
vi.mock("next/link", () => ({
  default: ({ href, children, ...rest }: { href: string; children: React.ReactNode; scroll?: boolean }) => {
    const attributes: Record<string, unknown> = { ...rest };
    delete attributes.scroll;
    return (
      <a href={href} {...attributes}>
        {children}
      </a>
    );
  },
}));

beforeEach(() => tokenStore.clear());

describe("BACK-01 the back link follows the breadcrumb's parent", () => {
  it("BACK-01a points at the last linked crumb and names it; it sits outside the breadcrumb trail", () => {
    render(<Breadcrumb items={[{ label: "Courses", href: "/#courses" }, { label: "HPC2", href: "/courses/c1" }, { label: "Summaries" }]} />);
    const link = screen.getByRole("link", { name: "Back to HPC2" });
    expect(link).toHaveAttribute("href", "/courses/c1");
    expect(within(screen.getByRole("navigation", { name: "Breadcrumb" })).queryByRole("link", { name: /Back to/ })).toBeNull();
  });

  it("BACK-01b no parent, or back={false}: no back link", () => {
    const { unmount } = render(<Breadcrumb items={[{ label: "Home" }]} />);
    expect(screen.queryByTestId("back-link")).toBeNull();
    unmount();
    render(<Breadcrumb back={false} items={[{ label: "Courses", href: "/#courses" }, { label: "HPC2" }]} />);
    expect(screen.queryByTestId("back-link")).toBeNull();
    expect(parentOf([{ label: "a", href: "/a" }, { label: "b" }, { label: "c" }])).toEqual({ label: "a", href: "/a" });
    expect(parentOf([])).toBeNull();
  });

  it("BACK-01c hostile labels stay text", () => {
    for (const label of HOSTILE) {
      const { container, unmount } = render(<BackLink href="/courses/c1" label={label} />);
      expect(screen.getByTestId("back-link")).toHaveTextContent(`Back to ${label}`);
      expect(container.querySelector("script, img, iframe")).toBeNull();
      unmount();
    }
  });
});
