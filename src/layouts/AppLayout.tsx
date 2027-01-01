import { useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { LogOut, Menu, Moon, Sun, X } from "lucide-react";
import { brandConfig } from "@/config/brand.config";
import { navigationItems } from "@/config/navigation.config";
import { useAuthStore } from "@/stores/authStore";
import { useThemeStore } from "@/stores/themeStore";
import { cn } from "@/utils";
import { Badge, Button } from "@/components/ui";

export function AppLayout() {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const { user, organization, role, publicConfig, logout } = useAuthStore();
  const { mode, toggle } = useThemeStore();
  const navigate = useNavigate();

  const paymentEnabled = Boolean(publicConfig?.payment_enabled);
  const isAdmin = role === "admin" || role === "super_admin";
  const visibleNav = navigationItems.filter(
    (item) => (!item.requiresPayment || paymentEnabled) && (!item.adminOnly || isAdmin),
  );
  const productName = publicConfig?.app_name || brandConfig.productName;
  const companyName = publicConfig?.company_name || brandConfig.companyName;

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  return (
    <div className="flex min-h-screen bg-background text-foreground">
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-30 bg-background/70 backdrop-blur-sm lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      <aside
        className={cn(
          "fixed inset-y-0 left-0 z-40 flex w-64 flex-col border-r border-border bg-card transition-transform lg:static lg:translate-x-0",
          sidebarOpen ? "translate-x-0" : "-translate-x-full",
        )}
      >
        <div className="flex h-16 items-center justify-between border-b border-border px-5">
          <div className="flex items-center gap-3">
            <img src={brandConfig.logoPath} alt={productName} className="h-8 w-8 rounded-lg" />
            <div>
              <div className="text-sm font-semibold leading-tight">{productName}</div>
              <div className="text-[11px] text-muted-foreground">{companyName}</div>
            </div>
          </div>
          <button className="lg:hidden" onClick={() => setSidebarOpen(false)} aria-label="Close menu">
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4">
          {visibleNav.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.path}
                to={item.path}
                end={item.path === "/"}
                onClick={() => setSidebarOpen(false)}
                className={({ isActive }) =>
                  cn(
                    "flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition",
                    isActive
                      ? "bg-primary/15 text-primary"
                      : "text-muted-foreground hover:bg-secondary hover:text-foreground",
                  )
                }
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span>{item.label}</span>
              </NavLink>
            );
          })}
        </nav>

        <div className="border-t border-border p-4">
          <div className="mb-3 flex items-center justify-between">
            <span className="truncate text-xs font-medium text-muted-foreground">
              {organization?.name || "Workspace"}
            </span>
            <Badge tone={paymentEnabled ? "info" : "success"}>
              {paymentEnabled ? "Billing On" : "Free Mode"}
            </Badge>
          </div>
          <Button variant="outline" size="sm" className="w-full" onClick={handleLogout}>
            <LogOut className="h-4 w-4" /> Sign out
          </Button>
        </div>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-20 flex h-16 items-center justify-between border-b border-border bg-card/80 px-4 backdrop-blur lg:px-8">
          <div className="flex items-center gap-3">
            <button
              className="rounded-lg p-2 hover:bg-secondary lg:hidden"
              onClick={() => setSidebarOpen(true)}
              aria-label="Open menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <span className="hidden text-xs text-muted-foreground sm:inline">
              {organization?.name} · Open-Source Stack ({publicConfig?.defaults.llm_provider || "ollama"})
            </span>
          </div>

          <div className="flex items-center gap-3">
            <Button variant="ghost" size="sm" onClick={toggle} aria-label="Toggle theme">
              {mode === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </Button>
            <div className="hidden text-right sm:block">
              <div className="text-xs font-semibold">{user?.full_name}</div>
              <div className="text-[11px] text-muted-foreground">{user?.email}</div>
            </div>
          </div>
        </header>

        <main className="mx-auto w-full max-w-7xl flex-1 p-4 lg:p-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
