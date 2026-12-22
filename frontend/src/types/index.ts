export interface UserProfile {
  id: string;
  job_title: string;
  department: string;
  phone_number: string;
  bio: string;
  timezone: string;
  language: string;
  avatar_url: string | null;
}

export interface RoleAssignment {
  id: string;
  name: string;
  slug: string;
  organization_id: string | null;
  workspace_id: string | null;
}

export interface User {
  id: string;
  email: string;
  full_name: string;
  is_active: boolean;
  is_super_admin: boolean;
  is_email_verified: boolean;
  mfa_enabled: boolean;
  created_at: string;
  profile: UserProfile | null;
  roles: RoleAssignment[];
  permissions: string[];
}

export interface Organization {
  id: string;
  name: string;
  slug: string;
  description: string;
  industry: string;
  website: string;
  storage_quota_mb: number;
  max_workspaces: number;
  is_active: boolean;
  member_count: number;
  workspace_count: number;
  created_at: string;
}

export interface Workspace {
  id: string;
  organization: string;
  organization_name: string;
  name: string;
  description: string;
  duplicate_policy: "allow" | "warn" | "reject" | "version";
  retention_days: number;
  is_archived: boolean;
  member_count: number;
  document_count: number;
  storage_bytes: number;
  created_at: string;
}

export interface DocumentTag {
  id: string;
  name: string;
  color: string;
}

export interface DocumentItem {
  id: string;
  organization: string;
  organization_name: string;
  workspace: string;
  workspace_name: string;
  uploaded_by_email: string;
  title: string;
  original_filename: string;
  file_type: string;
  mime_type: string;
  file_size: number;
  status: string;
  category: string;
  page_count: number;
  word_count: number;
  current_version: number;
  tags: DocumentTag[];
  is_deleted: boolean;
  access_count: number;
  created_at: string;
  updated_at: string;
}

export interface Citation {
  id?: string;
  source_ref: string;
  chunk_id?: string;
  document?: string;
  document_id?: string;
  document_title: string;
  page_number: number;
  section_heading: string;
  excerpt: string;
  relevance_score: number;
}

export interface ConversationMessage {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
  confidence: number | null;
  has_sufficient_evidence: boolean;
  model_name: string;
  citations: Citation[];
  created_at: string;
}

export interface Conversation {
  id: string;
  workspace: string | null;
  title: string;
  attached_documents: Array<{ id: string; title: string; file_type: string }>;
  messages: ConversationMessage[];
  created_at: string;
  updated_at: string;
}

export interface SummaryItem {
  id: string;
  document: string;
  document_title: string;
  mode: string;
  content: string;
  sections: Array<{ page_number: number; heading: string; summary: string }>;
  provider: string;
  model_name: string;
  created_at: string;
}

export interface ExtractionJob {
  id: string;
  document: string;
  document_title: string;
  status: string;
  table_count: number;
  field_count: number;
  tables: Array<{
    id: string;
    page_number: number;
    headers: string[];
    rows: string[][];
    row_count: number;
    column_count: number;
  }>;
  fields: Array<{
    id: string;
    field_type: string;
    field_name: string;
    value: string;
    page_number: number;
    source_excerpt: string;
    confidence: number;
    is_validated: boolean;
  }>;
  created_at: string;
}

export interface NotificationItem {
  id: string;
  title: string;
  message: string;
  category: string;
  link: string;
  is_read: boolean;
  created_at: string;
}

export interface AuditLogItem {
  id: string;
  actor_email: string;
  action: string;
  resource_type: string;
  resource_id: string;
  ip_address: string | null;
  metadata: Record<string, unknown>;
  created_at: string;
}
