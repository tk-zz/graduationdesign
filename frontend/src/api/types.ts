export type Phase = '潜伏' | '上升' | '爆发' | '衰退' | '长尾' | string

export interface Metric {
  ts: string | null
  heat: number | null
  heat_growth_24h: number | null
  acceleration: number | null
  supply_24h: number | null
  supply_growth: number | null
  head_concentration: number | null
  boi: number | null
}

export interface SparkPoint {
  ts: string
  heat: number | null
  boi?: number | null
}

export interface SupplyAuthor {
  author: string
  works: number
  share: number
}

export interface SupplySummary {
  window_hours: number
  sampled_videos: number
  recent_videos: number
  authors: number
  head_concentration: number | null
  top_author_share: number | null
  top_authors: SupplyAuthor[]
}

export interface SupplyWork {
  id: number
  evidence_id: string
  bvid: string | null
  title: string
  author: string
  play: number
  like: number
  pubdate: string | null
  url: string
}

export interface Supply {
  source: string
  available: boolean
  summary: SupplySummary
  last_fetched_at: string | null
  top_works?: SupplyWork[]
}

export interface EventSummary {
  id: number
  name: string
  summary: string | null
  phase: Phase
  keywords: string[]
  platforms: string[]
  first_seen_at: string | null
  last_seen_at: string | null
  metric: Metric | null
  supply: Supply
  sparkline: SparkPoint[]
}

export interface SourceItem {
  platform: string
  title: string
  url: string
  heat: number | null
  fetched_at: string | null
}

export interface EventDetail extends Omit<EventSummary, 'supply'> {
  supply: Supply
  metric_history: Metric[]
  sources: SourceItem[]
}

export interface SubScores {
  match: number
  heat: number
  novelty: number
  competition: number
  timeliness: number
  risk: number
  total: number
}

export interface RecommendationEvent {
  id: number
  name: string
  phase: Phase
  summary: string | null
}

export interface Recommendation {
  id: number
  batch_id: string
  rank: number
  score: number
  sub_scores: SubScores
  reason: string
  event: RecommendationEvent
  metric: Metric | null
  supply: Supply
}

export interface RecommendationResponse {
  batch_id: string | null
  items: Recommendation[]
}

export interface AccountProfile {
  tags?: string[]
  derived_tags?: string[]
  [key: string]: unknown
}

export interface Account {
  id: number
  name: string
  domain: string | null
  formats: string[]
  duration_s: number | null
  posting_window: string | null
  followers: number | null
  avg_views: number | null
  profile_json: AccountProfile
}

export interface AccountPayload {
  name: string
  domain?: string | null
  formats?: string[]
  duration_s?: number | null
  posting_window?: string | null
  followers?: number | null
  avg_views?: number | null
  profile_json?: AccountProfile
}

export type AccountPatch = Partial<AccountPayload>

export interface AccountWork {
  id: number
  account_id: number
  title: string
  views: number
  likes: number
  published_at: string | null
}

export interface WorkInput {
  title: string
  views?: number
  likes?: number
  published_at?: string | null
}

export interface AccountWorksResponse {
  added: number
  skipped: number
  derived_tags: string[]
  works: AccountWork[]
}

export interface Feedback {
  id: number
  plan_id: number
  action: FeedbackAction
  note: string | null
  created_at: string | null
}

export type FeedbackAction = 'accept' | 'reject' | 'favorite'

export interface StoryboardItem {
  seq: number
  shot: string
  duration: string
  subtitle: string
  evidence_ids: string[]
}

export interface Quality {
  relevance?: number
  novelty?: number
  actionability?: number
  factuality?: number
}

export interface Citation {
  claim: string
  evidence_ids: string[]
}

export interface PlanEventEvidence {
  id: number
  evidence_id: string
  name: string
  summary: string | null
  phase: Phase
}

export interface PlanMetricEvidence {
  evidence_id: string
  heat: number | null
  heat_growth_24h: number | null
  supply_24h: number | null
  head_concentration: number | null
  boi: number | null
}

export interface PlanAccountEvidence {
  evidence_id: string
  name: string
  domain: string | null
  formats: string[]
}

export interface PlanSupplyEvidence extends Supply {
  top_works: SupplyWork[]
}

export interface PlanEvidenceSource {
  evidence_id: string
  platform: string
  title: string
  url: string
  heat: number | null
}

export interface PlanEvidence {
  event?: PlanEventEvidence
  metric?: PlanMetricEvidence
  account?: PlanAccountEvidence
  supply?: PlanSupplyEvidence
  sources?: PlanEvidenceSource[]
  citations?: Citation[]
  evidence_ids?: string[]
}

export interface Plan {
  id: number
  recommendation_id: number
  event_id: number | null
  account_id: number | null
  titles: string[]
  angle: string | null
  hook: string | null
  storyboard: StoryboardItem[]
  evidence: PlanEvidence
  quality: Quality
  risk: string[]
  citations: Citation[]
  evidence_ids: string[]
  model: string | null
  prompt_version: string | null
  created_at: string | null
  feedback: Feedback[]
}

export interface PlatformCount {
  platform: string
  count: number
}

export interface DailyCount {
  date: string
  count: number
}

export interface Stats {
  raw_items: number
  events: number
  platforms: PlatformCount[]
  daily_raw: DailyCount[]
  latest_collect_at: string | null
}

export interface PipelineLog {
  id: number
  platform: string
  status: string
  raw_items: number
  new_events: number
  metrics: number
  duration_ms: number
  message: string | null
  created_at: string | null
}

export interface PipelineRunResult {
  raw_items: number
  new_events: number
  metrics: number
  duration_ms: number
  status: string
  message: string | null
}

export interface EvaluationPick {
  count: number
  hit_rate: number | null
  mean_future_heat: number | null
  mean_uplift: number | null
  mean_match: number | null
  event_ids: number[]
}

export interface EvaluationWindow {
  as_of: string
  future_ts: string
  candidate_count: number
  top_quartile_count: number
  recommendation: EvaluationPick
  baseline_heat: EvaluationPick
}

export interface EvaluationAggregate {
  window_count: number
  recommendation_hit_rate: number | null
  baseline_hit_rate: number | null
  recommendation_mean_uplift: number | null
  baseline_mean_uplift: number | null
  recommendation_mean_future_heat: number | null
  baseline_mean_future_heat: number | null
  recommendation_mean_match: number | null
  baseline_mean_match: number | null
}

export interface EvaluationResult {
  account_id: number
  account_name: string
  horizon_hours: number
  top_k: number
  windows: EvaluationWindow[]
  aggregate: EvaluationAggregate
}
