import {
  BrainCircuit, ChartLine, Code, Compass, Eye, FileSearch, Headset, Languages, Megaphone, MonitorSmartphone, Palette, Server, Sparkles, Workflow,
  type LucideIcon,
} from "lucide-react";

export const ROLE_ICONS: Record<string, LucideIcon> = {
  "ml-engineer": BrainCircuit, "ai-engineer": Sparkles, "rag-engineer": FileSearch, "data-scientist": ChartLine, "nlp-engineer": Languages, "cv-engineer": Eye, "mlops-engineer": Workflow,
  "software-engineer": Code, "frontend-developer": MonitorSmartphone, "backend-developer": Server,
  "ui-ux-designer": Palette, "product-manager": Compass, "marketing-manager": Megaphone, "customer-support": Headset,
};
