import {
  Accessibility, Activity, BadgeCheck, Bot, Boxes, BrainCircuit, Brush, Bug, Building2, CalendarClock, ChartLine, Cloud, Code, Coins, Compass, Cpu,
  Database, Dices, FileSearch, Files, FlaskConical, Footprints, Gauge, GitBranch, GitPullRequest, Handshake, HardDrive, HeartHandshake, Image,
  KeyRound, Languages, Layers, Lightbulb, ListOrdered, Map, Megaphone, MemoryStick, MessageCircleOff, MessageCircleQuestion, MessageSquareText,
  MonitorSmartphone, Network, OctagonAlert, PenLine, Puzzle, RefreshCw, Rocket, Route, Scale, ScanSearch, Search, Server, ShieldCheck, Smartphone,
  SplitSquareHorizontal, Sprout, Star, Sun, Swords, Target, ThumbsDown, Timer, TrendingDown, TrendingUp, Trophy, User, Users, Wallet, Wand2, Workflow,
  Wrench, Zap, type LucideIcon,
} from "lucide-react";

/** One picture for each topic in app/services/prep.py. tests/test_prep.py checks that none is missing. */
export const TOPIC_ICONS: Record<string, LucideIcon> = {
  "Your project": Rocket, "Features": Puzzle, "Metrics": Target, "Uneven data": Scale, "Overfitting": TrendingUp, "Production": Cloud, "Drift": Activity, "Speed": Zap,
  "Approach": Route, "Retrieval": Search, "Made-up answers": Wand2, "Quality": BadgeCheck, "Cost and speed": Coins, "Agents": Bot, "Safety": ShieldCheck, "Success": Trophy,
  "Chunks": SplitSquareHorizontal, "Embeddings": Network, "Hybrid search": Search, "Evaluation": BadgeCheck, "Fresh data": RefreshCw, "Filters": KeyRound,
  "Experiments": FlaskConical, "Product ideas": Lightbulb, "Messy data": Brush, "Model choice": Scale, "Cause": GitBranch, "SQL": Database, "Metric moves": TrendingDown, "Significance": Dices,
  "Attention": ScanSearch, "Tokens": Boxes, "Fine-tuning": Wrench, "Checking text": FileSearch, "Word forms": PenLine, "Languages": Languages, "Smaller models": MemoryStick, "Sorting text": Files,
  "Augmentation": Image, "Segmentation": ScanSearch, "Networks": BrainCircuit, "Preparation": Brush, "Small devices": Smartphone, "Light": Sun, "Transfer": Layers,
  "Pipeline": Workflow, "Versions": GitBranch, "Rollout": Rocket, "Monitoring": Activity, "Scaling": TrendingUp, "Incident": OctagonAlert, "Infrastructure": Server, "Computing power": Cpu,
  "System design": Network, "Hard bug": Bug, "Testing": FlaskConical, "Code review": GitPullRequest, "Data structures": Boxes, "Old code": Wrench, "Priorities": ListOrdered,
  "Storage": HardDrive, "Loading": Gauge, "Accessibility": Accessibility, "Rendering": MonitorSmartphone, "Upkeep": Wrench, "Security": ShieldCheck, "Browsers": MonitorSmartphone,
  "API": Network, "Database": Database, "Caching": MemoryStick, "Failures": OctagonAlert, "Queues": Layers,
  "Process": Route, "Research": Search, "Feedback": MessageSquareText, "Portfolio": Image, "Teamwork": Users, "Proof": BadgeCheck, "Our product": Star,
  "Roadmap": Map, "Stakeholders": Users, "Users": User, "Wrong call": ThumbsDown, "Engineers": Code, "Letting go": Footprints, "Sudden change": Activity,
  "Launch": Rocket, "Results": ChartLine, "Audience": Target, "Failure": ThumbsDown, "Sales drop": TrendingDown, "Competitors": Swords, "Channels": Megaphone, "Small budget": Wallet,
  "Angry customer": HeartHandshake, "Unknown problem": MessageCircleQuestion, "Judgement": Scale, "Improvement": TrendingUp, "Saying no": MessageCircleOff, "Learning": Sprout, "Writing": PenLine,
  "Conflict": Handshake, "Mistake": OctagonAlert, "Goal": Trophy, "Stress": Timer, "Leading": Compass, "Misunderstanding": MessageCircleOff, "Creative idea": Lightbulb, "Planning": CalendarClock,
  "Why this job": Target, "The company": Building2, "Strengths": Trophy, "Weakness": Sprout, "Others on you": Users, "What matters": Star, "A good manager": Compass, "Group or alone": User,
};
