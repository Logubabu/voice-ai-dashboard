import { brandConfig } from "./brand.config";

export const appConfig = {
  name: brandConfig.productName,
  company: brandConfig.companyName,
  version: "2.0.0",
  defaultPageSize: 20,
  defaultLanguage: "en-US",
  defaultTheme: "dark" as const,
  stunUrl: import.meta.env.VITE_STUN_URL || "stun:stun.l.google.com:19302",
  turnUrl: import.meta.env.VITE_TURN_URL || "",
  turnUsername: import.meta.env.VITE_TURN_USERNAME || "",
  turnCredential: import.meta.env.VITE_TURN_CREDENTIAL || "",
} as const;
