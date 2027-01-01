import { useState } from "react";
import { brandConfig } from "@/config/brand.config";
import { teamApi, userApi } from "@/services/api";
import { useAuthStore } from "@/stores/authStore";
import { useThemeStore } from "@/stores/themeStore";
import { Button, Card, Input, PageHeader } from "@/components/ui";

export function SettingsPage() {
  const { user, organization, publicConfig } = useAuthStore();
  const { mode, toggle } = useThemeStore();
  const [fullName, setFullName] = useState(user?.full_name || "");
  const [orgName, setOrgName] = useState(organization?.name || "");
  const [statusMsg, setStatusMsg] = useState("");

  const saveProfile = async () => {
    await userApi.updateProfile({ full_name: fullName });
    setStatusMsg("Profile saved.");
  };

  const saveOrg = async () => {
    await teamApi.updateOrg({ name: orgName });
    setStatusMsg("Organization updated.");
  };

  return (
    <div>
      <PageHeader
        title="Settings"
        description="Manage profile, organization, theme tokens, and centralized branding."
      />

      {statusMsg && (
        <div className="mb-4 rounded-lg bg-success/15 px-3 py-2 text-xs text-success">{statusMsg}</div>
      )}

      <div className="grid gap-6 lg:grid-cols-2">
        <Card className="p-5">
          <h2 className="mb-3 text-sm font-semibold">Profile</h2>
          <div className="space-y-3">
            <div>
              <label className="mb-1 block text-xs font-medium">Full Name</label>
              <Input value={fullName} onChange={(e) => setFullName(e.target.value)} />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">Email</label>
              <Input value={user?.email || ""} disabled />
            </div>
            <Button size="sm" onClick={() => void saveProfile()}>
              Save Profile
            </Button>
          </div>
        </Card>

        <Card className="p-5">
          <h2 className="mb-3 text-sm font-semibold">Organization</h2>
          <div className="space-y-3">
            <div>
              <label className="mb-1 block text-xs font-medium">Organization Name</label>
              <Input value={orgName} onChange={(e) => setOrgName(e.target.value)} />
            </div>
            <Button size="sm" onClick={() => void saveOrg()}>
              Save Organization
            </Button>
          </div>
        </Card>

        <Card className="p-5">
          <h2 className="mb-3 text-sm font-semibold">Appearance</h2>
          <p className="mb-3 text-xs text-muted-foreground">
            Current theme mode: <strong className="uppercase">{mode}</strong>
          </p>
          <Button size="sm" variant="outline" onClick={toggle}>
            Switch to {mode === "dark" ? "Light" : "Dark"} Mode
          </Button>
        </Card>

        <Card className="p-5">
          <h2 className="mb-3 text-sm font-semibold">Centralized Platform Branding</h2>
          <div className="space-y-1 text-xs text-muted-foreground">
            <div>Company: {publicConfig?.company_name || brandConfig.companyName}</div>
            <div>Product: {publicConfig?.app_name || brandConfig.productName}</div>
            <div>Version: {publicConfig?.version || "2.0.0"}</div>
            <div>Payment Module: {publicConfig?.payment_enabled ? "Enabled" : "Disabled (Free Mode)"}</div>
          </div>
        </Card>
      </div>
    </div>
  );
}
