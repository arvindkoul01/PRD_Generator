export interface RequiredField {
  name: string;
  type: string;
  description?: string | null;
}

export interface TemplateSection {
  key: string;
  title: string;
  intent: string;
  required_fields: RequiredField[];
  order: number;
}

export interface Template {
  id: string;
  name: string;
  product_line: string | null;
  version: string;
  description: string | null;
  sections: TemplateSection[];
}

export interface Provider {
  id: string;
  name: string;
  litellm_model: string;
  api_base: string | null;
  is_active: boolean;
  is_verification_capable: boolean;
}

export interface Project {
  id: string;
  name: string;
  template_id: string;
  retrieval_scope_tags: string[];
  reconciliation_strategy: "arbitration" | "consensus" | "manual";
  provider_ids: string[];
  arbiter_provider_id: string | null;
}

export interface GenerationRun {
  id: string;
  project_id: string;
  status: "pending" | "running" | "completed" | "failed";
  error_message: string | null;
}

export interface ModelOutput {
  provider_id: string;
  provider_name: string;
  content: string;
}

export interface ReviewFlag {
  kind: "disagreement" | "single_source";
  statement: string;
  competing_statement: string | null;
  providers: string[];
}

export interface SourceRef {
  source_type: "internal" | "external";
  title: string;
  ref: string;
  excerpt: string;
  is_latest_version: boolean;
}

export interface SectionDraft {
  id: string;
  generation_run_id: string;
  section_key: string;
  section_order: number;
  content: string;
  is_manually_edited: boolean;
  model_outputs: ModelOutput[];
  disagreement_flags: ReviewFlag[];
  sources: SourceRef[];
}

export interface VerificationResult {
  id: string;
  section_draft_id: string;
  agent_type: "grounding" | "consistency" | "completeness" | "freshness";
  score: number;
  succeeded: boolean;
  details: Record<string, unknown>;
}

export interface SectionReview {
  section: SectionDraft;
  verification_results: VerificationResult[];
  composite_score: number | null;
  degraded: boolean;
}

export interface IngestedDocument {
  id: string;
  title: string;
  doc_type: string;
  source_type: "internal" | "external";
  product_line_tags: string[];
  version: string;
  is_latest_version: boolean;
  source_uri: string | null;
}
