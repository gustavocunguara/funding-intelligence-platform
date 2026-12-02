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
