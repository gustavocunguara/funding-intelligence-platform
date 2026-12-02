export type Role = 'owner' | 'admin' | 'member'
export type TrackingStatus =
  'interested' | 'preparing' | 'submitted' | 'won' | 'lost' | 'discarded'

export interface Membership {
  organization_id: string
  organization_name: string
  role: Role
}
export interface User {
  id: string
  email: string
  full_name: string
  is_superuser: boolean
}
export interface Me {
  user: User
  memberships: Membership[]
}
export interface Organization {
  id: string
  name: string
  country: string
  org_type: string
  sectors: string[]
  description: string
  website: string | null
}
export interface Member {
  user_id: string
  email: string
  full_name: string
  role: Role
  joined_at: string
}
export interface Invitation {
  id: string
  email: string
  role: Role
  created_at: string
  expires_at: string
}
export interface InvitationCreated extends Invitation {
  token: string
}
export interface Opportunity {
  id: string
  title: string
  funder: string
  summary: string
  description: string
  url: string | null
  funding_type: string
  countries: string[]
  sectors: string[]
  eligible_org_types: string[]
  amount_min: number | null
  amount_max: number | null
  currency: string
  deadline: string | null
  is_published: boolean
  source: string | null
  created_at: string
}
export interface Match {
  score: number
  eligible: boolean
  reasons: string[]
  warnings: string[]
}
export interface Tracking {
  status: TrackingStatus
  notes: string
  updated_at: string
}
export interface OpportunityWithMatch {
  opportunity: Opportunity
  match: Match
  tracking: Tracking | null
}
export interface Dashboard {
  profile_complete: boolean
  open_opportunities: number
  eligible_opportunities: number
  closing_soon: OpportunityWithMatch[]
  top_matches: OpportunityWithMatch[]
  pipeline_counts: Partial<Record<TrackingStatus, number>>
}
export interface FitAnalysis {
  fit_level: 'alta' | 'media' | 'baixa'
  summary: string
  strengths: string[]
  gaps: string[]
  next_steps: string[]
  questions_to_verify: string[]
}
export interface AnalysisOut {
  analysis: FitAnalysis
  model: string
  created_at: string
}
export interface Taxonomy {
  sectors: Record<string, string>
  org_types: Record<string, string>
  funding_types: Record<string, string>
}

// --- Superadmin ---
export interface AdminOverview {
  users: number
  active_users: number
  superusers: number
  organizations: number
  organizations_with_complete_profile: number
  opportunities: number
  open_opportunities: number
  trackings: number
  pipeline_by_status: Record<string, number>
  signups_last_7_days: number
  signups_last_30_days: number
  active_users_last_7_days: number
  ai_analyses_this_month: number
  ai_tokens_this_month: number
}
export interface AdminUser {
  id: string
  email: string
  full_name: string
  is_active: boolean
  is_superuser: boolean
  created_at: string
  last_login_at: string | null
  memberships: {
    organization_id: string
    organization_name: string
    role: Role
  }[]
}
export interface AdminOrg {
  id: string
  name: string
  country: string
  org_type: string
  sectors: string[]
  profile_complete: boolean
  member_count: number
  tracking_count: number
  ai_analyses_this_month: number
  created_at: string
}
export interface AdminOrgDetail extends AdminOrg {
  description: string
  website: string | null
  members: {
    user_id: string
    email: string
    full_name: string
    role: Role
    is_active: boolean
  }[]
  pending_invitations: number
  pipeline_by_status: Record<string, number>
}
export interface Page<T> {
  total: number
  items: T[]
}
export interface AuditEvent {
  id: string
  created_at: string
  actor_email: string
  action: string
  target_type: string
  target_id: string | null
  summary: string
  details: Record<string, unknown>
}
