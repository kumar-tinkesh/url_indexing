// Sidebar menu. Flip `ready` to true as each page ships.

export type NavGroup = "core" | "tools" | "admin";

export type NavItem = {
  href: string;
  label: string;
  ready: boolean;
  group: NavGroup;
  adminOnly?: boolean;
};

export const NAV_ITEMS: NavItem[] = [
  { href: "/dashboard", label: "Dashboard", ready: true, group: "core" },
  { href: "/submit", label: "Submit URLs", ready: true, group: "core" },
  { href: "/history", label: "History", ready: true, group: "core" },
  { href: "/activity", label: "Activity", ready: true, group: "core" },
  { href: "/sites", label: "My Sites", ready: true, group: "core" },
  { href: "/ai-check", label: "AI Page Check", ready: true, group: "tools" },
  { href: "/integrations", label: "Search Console", ready: true, group: "tools" },
  { href: "/credits", label: "Credits", ready: true, group: "tools" },
  { href: "/api-keys", label: "API Keys", ready: true, group: "tools" },
  { href: "/settings", label: "Settings", ready: true, group: "tools" },
  { href: "/admin", label: "Overview", ready: true, group: "admin", adminOnly: true },
  { href: "/admin/users", label: "Users & Pool", ready: true, group: "admin", adminOnly: true },
];
