// Made by scripts/make_types.py from app/api/schemas.py. Do not edit by hand.

export interface AnswerIn {
  answer: string;
}

export interface Attempt {
  id: string;
  answer: string;
  score: number;
  good: string;
  missing: string;
  stronger: string;
  created_at: string;
}

export interface BookmarkIn {
  on: boolean;
}

export interface Check {
  ok: boolean;
  detail: string;
}

export interface Dashboard {
  has_data: boolean;
  given: number;
  completed: number;
  minutes_total: number;
  average: number | null;
  best: number | null;
  latest: number | null;
  trend: number | null;
  streak: number;
  week_interviews: number;
  days: Day[];
  scores: ScorePoint[];
  skills: Skill[];
  focus: Focus[];
  strengths: Strength[];
  themes: Theme[];
  roles: RoleRow[];
  history: HistoryRow[];
}

export interface Day {
  label: string;
  weekday: string;
  count: number;
  minutes: number;
}

export interface DocumentText {
  text: string;
}

export interface Filler {
  word: string;
  count: number;
}

export interface Focus {
  key: string;
  label: string;
  avg: number;
  goal: number;
  action: string;
}

export interface Found {
  answered: "no" | "partly" | "yes";
  detail: "none" | "some" | "specific";
  reason: boolean;
  result: "none" | "vague" | "measured";
}

export interface Guide {
  id: string;
  title: string;
  group: string;
  blurb: string;
  questions: PrepQuestion[];
  behavioral: PrepQuestion[];
  hr: PrepQuestion[];
}

export interface Health {
  ready: boolean;
  model: Check;
  hearing: Check;
  voice: Check;
}

export interface Heard {
  text: string;
}

export interface HistoryRow {
  id: string;
  role: string;
  type: string;
  status: "CREATED" | "STARTING" | "ACTIVE" | "PAUSED" | "COMPLETED" | "QUIT" | "TIME_EXPIRED" | "FAILED";
  status_label: string;
  date_label: string;
  time_label: string;
  duration_label: string;
  score: number | null;
  eval_status: "NONE" | "PENDING" | "COMPLETED" | "SKIPPED" | "FAILED";
}

export interface InterviewIn {
  job_role: string;
  experience_level?: string | null;
  interview_type?: "TECHNICAL" | "HR" | "BEHAVIORAL" | "MIXED" | "CUSTOM";
  difficulty?: "EASY" | "MEDIUM" | "HARD" | "ADAPTIVE";
  minutes?: number;
  interviewer?: string | null;
  job_description?: string;
  resume_text?: string;
  focus?: Topic[];
}

export interface InterviewOut {
  id: string;
  job_role: string;
  experience_level: string | null;
  interview_type: "TECHNICAL" | "HR" | "BEHAVIORAL" | "MIXED" | "CUSTOM";
  difficulty: "EASY" | "MEDIUM" | "HARD" | "ADAPTIVE";
  seconds: number;
  status: "CREATED" | "STARTING" | "ACTIVE" | "PAUSED" | "COMPLETED" | "QUIT" | "TIME_EXPIRED" | "FAILED";
  interviewer: InterviewerOut;
  created_at: string;
  started_at: string | null;
  actual_seconds: number | null;
  topics: string[];
  messages: Message[];
}

export interface InterviewerOut {
  id: string;
  name: string;
  style: string;
}

export interface Login {
  email: string;
  password: string;
}

export interface Me {
  id: string;
  email: string;
  full_name: string | null;
}

export interface Message {
  id: string;
  speaker: "AI" | "USER";
  text: string;
}

export interface Ok {
  ok: boolean;
}

export interface Options {
  roles: RoleOut[];
  levels: string[];
  durations: number[];
  max_minutes: number;
  interviewers: InterviewerOut[];
}

export interface PracticeIn {
  question: string;
  interview_id?: string | null;
  job_role?: string;
}

export interface PracticeQuestionOut {
  id: string;
  question: string;
  job_role: string | null;
  status: "NEW" | "PRACTICING" | "COMPLETED" | "ARCHIVED";
  bookmarked: boolean;
  score: number | null;
  feedback: string | null;
  previous_answer: string | null;
  strategy: Strategy;
  interview_id: string | null;
  attempts: Attempt[];
  created_at: string;
}

export interface PrepQuestion {
  short: string;
  question: string;
  points: string[];
  source: Source;
}

export interface QuestionFeedback {
  question: string;
  answer_summary: string;
  feedback: string;
  score: number | null;
  found: Found | null;
  strategy: Strategy;
}

export interface Report {
  interview: InterviewOut;
  status: "NONE" | "PENDING" | "COMPLETED" | "SKIPPED" | "FAILED";
  error: string | null;
  score: number | null;
  summary: string | null;
  skills: Skill[];
  strengths: string[];
  weaknesses: string[];
  tips: string[];
  questions: QuestionFeedback[];
  adding_cues: boolean;
  speaking: Speaking;
}

export interface ReportStatus {
  status: "NONE" | "PENDING" | "COMPLETED" | "SKIPPED" | "FAILED";
  score: number | null;
}

export interface RoleOut {
  id: string;
  title: string;
  group: string;
  blurb: string;
}

export interface RoleRow {
  role: string;
  count: number;
  minutes: number;
  avg_score: number | null;
}

export interface ScorePoint {
  id: string;
  score: number;
  role: string;
  date: string;
}

export interface Signup {
  email: string;
  password: string;
  full_name?: string;
}

export interface Skill {
  key: string;
  label: string;
  score: number;
  latest: number | null;
}

export interface Source {
  name: string;
  url: string;
}

export interface Speaking {
  answers_given: number;
  skipped_answers: number;
  total_words: number;
  avg_words_per_answer: number;
  very_short_answers: number;
  fillers_per_100_words: number;
  fillers: Filler[];
}

export interface Strategy {
  kind: "story" | "approach" | "choice" | "concept" | "you";
  name: string;
  looks_for: string;
  steps: StrategyStep[];
  avoid: string;
}

export interface StrategyStep {
  title: string;
  hint: string;
  shows: "answered" | "detail" | "reason" | "result";
  cues: string[];
}

export interface Strength {
  label: string;
  count: number;
}

export interface Theme {
  key: string;
  label: string;
  interviews: number;
  total: number;
  headline: string;
  tip: string;
  issues: string[];
}

export interface Topic {
  source: "job" | "resume";
  topic: string;
  quote: string;
}

export interface TopicsIn {
  source: "job" | "resume";
  text: string;
  job_role?: string;
}
