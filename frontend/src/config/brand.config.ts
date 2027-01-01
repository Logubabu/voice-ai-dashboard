export const brandConfig = {
  companyName: import.meta.env.VITE_COMPANY_NAME || "UNIQ MIND TECH",
  productName: import.meta.env.VITE_APP_NAME || "MITHRA AI",
  tagline: "Open-Source-First Real-Time Voice AI & Automation Platform",
  shortName: "Mithra",
  logoPath: "/logo.svg",
  faviconPath: "/favicon.svg",
  supportEmail: "support@uniqmind.example",
} as const;
