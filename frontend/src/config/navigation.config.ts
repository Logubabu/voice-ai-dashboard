import {
  Activity,
  Bot,
  CalendarCheck,
  CreditCard,
  Database,
  Globe,
  KeyRound,
  Languages,
  LayoutDashboard,
  MessageSquare,
  Mic,
  PhoneCall,
  Plug,
  Settings,
  ShieldCheck,
  UserCog,
  Users,
  type LucideIcon,
} from "lucide-react";

export interface NavItem {
  label: string;
  path: string;
  icon: LucideIcon;
  requiresPayment?: boolean;
  adminOnly?: boolean;
}

export const navigationItems: NavItem[] = [
  { label: "Overview", path: "/", icon: LayoutDashboard },
  { label: "Voice Agents", path: "/agents", icon: Bot },
  { label: "Playground", path: "/playground", icon: Mic },
  { label: "Telecalling & Sales", path: "/telecalling", icon: PhoneCall },
  { label: "Voice Bridge", path: "/voice-bridge", icon: Languages },
  { label: "Uptime Intelligence", path: "/uptime", icon: Globe },
  { label: "CRM & Appointments", path: "/crm", icon: CalendarCheck },
  { label: "Knowledge Base", path: "/knowledge-base", icon: Database },
  { label: "Conversations", path: "/conversations", icon: MessageSquare },
  { label: "Analytics", path: "/analytics", icon: Activity },
  { label: "Integrations", path: "/integrations", icon: Plug },
  { label: "Subscriptions & Usage", path: "/subscriptions", icon: ShieldCheck, adminOnly: true },
  { label: "Users", path: "/users", icon: UserCog, adminOnly: true },
  { label: "Team Management", path: "/team", icon: Users },
  { label: "API Keys", path: "/api-keys", icon: KeyRound },
  { label: "Billing", path: "/billing", icon: CreditCard, requiresPayment: true },
  { label: "Settings", path: "/settings", icon: Settings },
];
