import { Outlet } from "react-router-dom";
import { brandConfig } from "@/config/brand.config";
import { useAuthStore } from "@/stores/authStore";

export function AuthLayout() {
  const { publicConfig } = useAuthStore();
  const productName = publicConfig?.app_name || brandConfig.productName;
  const companyName = publicConfig?.company_name || brandConfig.companyName;

  return (
    <div className="flex min-h-screen items-center justify-center bg-background px-4 py-10">
      <div className="w-full max-w-md">
        <div className="mb-8 flex flex-col items-center text-center">
          <img src={brandConfig.logoPath} alt={productName} className="mb-3 h-12 w-12 rounded-xl" />
          <h1 className="text-2xl font-bold tracking-tight">{productName}</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            {brandConfig.tagline} · {companyName}
          </p>
        </div>
        <Outlet />
      </div>
    </div>
  );
}
