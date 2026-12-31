BEGIN;
SET LOCAL search_path = public;
SET LOCAL TIME ZONE 'UTC';
CREATE TABLE organizations (
	id VARCHAR(36) NOT NULL,
	name VARCHAR(160) NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE NOT NULL,
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL,
	PRIMARY KEY (id)
);

CREATE TABLE users (
	id VARCHAR(36) NOT NULL,
	email VARCHAR(255) NOT NULL,
	full_name VARCHAR(160) NOT NULL,
	password_hash VARCHAR(512) NOT NULL,
	is_active BOOLEAN NOT NULL,
	email_verified BOOLEAN NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE NOT NULL,
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL,
	PRIMARY KEY (id)
);

CREATE UNIQUE INDEX ix_users_email ON users (email);

CREATE TABLE workspaces (
	id VARCHAR(36) NOT NULL,
	organization_id VARCHAR(36) NOT NULL,
	name VARCHAR(160) NOT NULL,
	is_demo BOOLEAN NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE NOT NULL,
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(organization_id) REFERENCES organizations (id)
);

CREATE TABLE memberships (
	id VARCHAR(36) NOT NULL,
	workspace_id VARCHAR(36) NOT NULL,
	user_id VARCHAR(36) NOT NULL,
	role VARCHAR(40) NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE NOT NULL,
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL,
	PRIMARY KEY (id),
	CONSTRAINT uq_workspace_user UNIQUE (workspace_id, user_id),
	FOREIGN KEY(workspace_id) REFERENCES workspaces (id),
	FOREIGN KEY(user_id) REFERENCES users (id)
);

CREATE INDEX ix_memberships_workspace_id ON memberships (workspace_id);

CREATE INDEX ix_memberships_user_id ON memberships (user_id);

CREATE TABLE companies (
	id VARCHAR(36) NOT NULL,
	workspace_id VARCHAR(36) NOT NULL,
	name VARCHAR(180) NOT NULL,
	domain VARCHAR(255) NOT NULL,
	website VARCHAR(512) NOT NULL,
	industry VARCHAR(100) NOT NULL,
	country VARCHAR(100) NOT NULL,
	city VARCHAR(100) NOT NULL,
	employee_range VARCHAR(50) NOT NULL,
	description TEXT NOT NULL,
	technologies JSON NOT NULL,
	hiring_signals JSON NOT NULL,
	source_urls JSON NOT NULL,
	is_synthetic BOOLEAN NOT NULL,
	last_researched_at TIMESTAMP WITH TIME ZONE,
	created_at TIMESTAMP WITH TIME ZONE NOT NULL,
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL,
	PRIMARY KEY (id),
	CONSTRAINT uq_company_workspace_domain UNIQUE (workspace_id, domain),
	FOREIGN KEY(workspace_id) REFERENCES workspaces (id)
);

CREATE INDEX ix_companies_workspace_id ON companies (workspace_id);

CREATE TABLE activities (
	id VARCHAR(36) NOT NULL,
	workspace_id VARCHAR(36) NOT NULL,
	entity_type VARCHAR(40) NOT NULL,
	entity_id VARCHAR(36) NOT NULL,
	action VARCHAR(100) NOT NULL,
	description TEXT NOT NULL,
	actor_id VARCHAR(36),
	metadata_json JSON NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE NOT NULL,
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(workspace_id) REFERENCES workspaces (id),
	FOREIGN KEY(actor_id) REFERENCES users (id)
);

CREATE INDEX ix_activities_workspace_id ON activities (workspace_id);

CREATE TABLE approvals (
	id VARCHAR(36) NOT NULL,
	workspace_id VARCHAR(36) NOT NULL,
	requested_by VARCHAR(36),
	action_type VARCHAR(80) NOT NULL,
	title VARCHAR(255) NOT NULL,
	description TEXT NOT NULL,
	proposed_action JSON NOT NULL,
	action_hash VARCHAR(64) NOT NULL,
	status VARCHAR(30) NOT NULL,
	risk_level VARCHAR(20) NOT NULL,
	estimated_cost FLOAT NOT NULL,
	decision_by VARCHAR(36),
	decision_at TIMESTAMP WITH TIME ZONE,
	decision_note TEXT,
	created_at TIMESTAMP WITH TIME ZONE NOT NULL,
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(workspace_id) REFERENCES workspaces (id),
	FOREIGN KEY(requested_by) REFERENCES users (id),
	FOREIGN KEY(decision_by) REFERENCES users (id)
);

CREATE INDEX ix_approvals_workspace_id ON approvals (workspace_id);

CREATE TABLE campaigns (
	id VARCHAR(36) NOT NULL,
	workspace_id VARCHAR(36) NOT NULL,
	name VARCHAR(180) NOT NULL,
	status VARCHAR(30) NOT NULL,
	channel VARCHAR(30) NOT NULL,
	daily_limit INTEGER NOT NULL,
	is_synthetic BOOLEAN NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE NOT NULL,
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(workspace_id) REFERENCES workspaces (id)
);

CREATE INDEX ix_campaigns_workspace_id ON campaigns (workspace_id);

CREATE TABLE workflow_executions (
	id VARCHAR(36) NOT NULL,
	workspace_id VARCHAR(36) NOT NULL,
	workflow_key VARCHAR(100) NOT NULL,
	workflow_name VARCHAR(180) NOT NULL,
	external_execution_id VARCHAR(100),
	status VARCHAR(30) NOT NULL,
	trigger_source VARCHAR(40) NOT NULL,
	input_json JSON NOT NULL,
	output_json JSON NOT NULL,
	error_message TEXT,
	retry_count INTEGER NOT NULL,
	duration_ms INTEGER,
	estimated_cost FLOAT NOT NULL,
	started_at TIMESTAMP WITH TIME ZONE,
	ended_at TIMESTAMP WITH TIME ZONE,
	created_at TIMESTAMP WITH TIME ZONE NOT NULL,
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(workspace_id) REFERENCES workspaces (id)
);

CREATE INDEX ix_workflow_executions_workspace_id ON workflow_executions (workspace_id);

CREATE INDEX ix_workflow_executions_external_execution_id ON workflow_executions (external_execution_id);

CREATE INDEX ix_workflow_workspace_created ON workflow_executions (workspace_id, created_at);

CREATE INDEX ix_workflow_executions_workflow_key ON workflow_executions (workflow_key);

CREATE TABLE notifications (
	id VARCHAR(36) NOT NULL,
	workspace_id VARCHAR(36) NOT NULL,
	user_id VARCHAR(36),
	title VARCHAR(180) NOT NULL,
	body TEXT NOT NULL,
	severity VARCHAR(20) NOT NULL,
	read_at TIMESTAMP WITH TIME ZONE,
	created_at TIMESTAMP WITH TIME ZONE NOT NULL,
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(workspace_id) REFERENCES workspaces (id),
	FOREIGN KEY(user_id) REFERENCES users (id)
);

CREATE INDEX ix_notifications_workspace_id ON notifications (workspace_id);

CREATE TABLE audit_logs (
	id VARCHAR(36) NOT NULL,
	workspace_id VARCHAR(36) NOT NULL,
	actor_id VARCHAR(36),
	action VARCHAR(100) NOT NULL,
	resource_type VARCHAR(60) NOT NULL,
	resource_id VARCHAR(36),
	details JSON NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE NOT NULL,
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(workspace_id) REFERENCES workspaces (id),
	FOREIGN KEY(actor_id) REFERENCES users (id)
);

CREATE INDEX ix_audit_logs_workspace_id ON audit_logs (workspace_id);

CREATE TABLE documents (
	id VARCHAR(36) NOT NULL,
	workspace_id VARCHAR(36) NOT NULL,
	filename VARCHAR(255) NOT NULL,
	content_type VARCHAR(120) NOT NULL,
	status VARCHAR(30) NOT NULL,
	text_content TEXT NOT NULL,
	source_hash VARCHAR(64) NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE NOT NULL,
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(workspace_id) REFERENCES workspaces (id)
);

CREATE INDEX ix_documents_workspace_id ON documents (workspace_id);

CREATE TABLE contacts (
	id VARCHAR(36) NOT NULL,
	workspace_id VARCHAR(36) NOT NULL,
	company_id VARCHAR(36),
	first_name VARCHAR(100) NOT NULL,
	last_name VARCHAR(100) NOT NULL,
	email VARCHAR(255) NOT NULL,
	title VARCHAR(160) NOT NULL,
	linkedin_url VARCHAR(512),
	verification_status VARCHAR(30) NOT NULL,
	is_synthetic BOOLEAN NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE NOT NULL,
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL,
	PRIMARY KEY (id),
	CONSTRAINT uq_contact_workspace_email UNIQUE (workspace_id, email),
	FOREIGN KEY(workspace_id) REFERENCES workspaces (id),
	FOREIGN KEY(company_id) REFERENCES companies (id)
);

CREATE INDEX ix_contacts_workspace_id ON contacts (workspace_id);

CREATE INDEX ix_contacts_company_id ON contacts (company_id);

CREATE TABLE research_records (
	id VARCHAR(36) NOT NULL,
	workspace_id VARCHAR(36) NOT NULL,
	company_id VARCHAR(36) NOT NULL,
	summary TEXT NOT NULL,
	verified_facts JSON NOT NULL,
	hypotheses JSON NOT NULL,
	source_urls JSON NOT NULL,
	confidence FLOAT NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE NOT NULL,
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(workspace_id) REFERENCES workspaces (id),
	FOREIGN KEY(company_id) REFERENCES companies (id)
);

CREATE INDEX ix_research_records_workspace_id ON research_records (workspace_id);

CREATE INDEX ix_research_records_company_id ON research_records (company_id);

CREATE TABLE document_chunks (
	id VARCHAR(36) NOT NULL,
	workspace_id VARCHAR(36) NOT NULL,
	document_id VARCHAR(36) NOT NULL,
	chunk_index INTEGER NOT NULL,
	chunk_text TEXT NOT NULL,
	metadata_json JSON NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE NOT NULL,
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL,
	PRIMARY KEY (id),
	CONSTRAINT uq_document_chunk_index UNIQUE (document_id, chunk_index),
	FOREIGN KEY(workspace_id) REFERENCES workspaces (id),
	FOREIGN KEY(document_id) REFERENCES documents (id) ON DELETE CASCADE
);

CREATE INDEX ix_document_chunks_document_id ON document_chunks (document_id);

CREATE INDEX ix_document_chunks_workspace_id ON document_chunks (workspace_id);

CREATE TABLE leads (
	id VARCHAR(36) NOT NULL,
	workspace_id VARCHAR(36) NOT NULL,
	company_id VARCHAR(36) NOT NULL,
	contact_id VARCHAR(36),
	owner_id VARCHAR(36),
	status VARCHAR(40) NOT NULL,
	source VARCHAR(80) NOT NULL,
	score INTEGER NOT NULL,
	score_category VARCHAR(40) NOT NULL,
	score_factors JSON NOT NULL,
	score_confidence FLOAT NOT NULL,
	next_action VARCHAR(255) NOT NULL,
	is_synthetic BOOLEAN NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE NOT NULL,
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL,
	PRIMARY KEY (id),
	CONSTRAINT uq_lead_workspace_contact UNIQUE (workspace_id, contact_id),
	FOREIGN KEY(workspace_id) REFERENCES workspaces (id),
	FOREIGN KEY(company_id) REFERENCES companies (id),
	FOREIGN KEY(contact_id) REFERENCES contacts (id),
	FOREIGN KEY(owner_id) REFERENCES users (id)
);

CREATE INDEX ix_leads_contact_id ON leads (contact_id);

CREATE INDEX ix_leads_company_id ON leads (company_id);

CREATE INDEX ix_leads_workspace_id ON leads (workspace_id);

CREATE INDEX ix_leads_workspace_score ON leads (workspace_id, score);

CREATE TABLE deals (
	id VARCHAR(36) NOT NULL,
	workspace_id VARCHAR(36) NOT NULL,
	company_id VARCHAR(36) NOT NULL,
	lead_id VARCHAR(36),
	name VARCHAR(180) NOT NULL,
	stage VARCHAR(50) NOT NULL,
	amount FLOAT NOT NULL,
	probability FLOAT NOT NULL,
	expected_close_date VARCHAR(10),
	owner_id VARCHAR(36),
	loss_reason VARCHAR(255),
	created_at TIMESTAMP WITH TIME ZONE NOT NULL,
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(workspace_id) REFERENCES workspaces (id),
	FOREIGN KEY(company_id) REFERENCES companies (id),
	FOREIGN KEY(lead_id) REFERENCES leads (id),
	FOREIGN KEY(owner_id) REFERENCES users (id)
);

CREATE INDEX ix_deals_workspace_stage ON deals (workspace_id, stage);

CREATE INDEX ix_deals_workspace_id ON deals (workspace_id);

CREATE TABLE email_messages (
	id VARCHAR(36) NOT NULL,
	workspace_id VARCHAR(36) NOT NULL,
	lead_id VARCHAR(36),
	campaign_id VARCHAR(36),
	direction VARCHAR(10) NOT NULL,
	recipient VARCHAR(255) NOT NULL,
	subject VARCHAR(255) NOT NULL,
	body TEXT NOT NULL,
	status VARCHAR(30) NOT NULL,
	provider_message_id VARCHAR(255),
	idempotency_key VARCHAR(100) NOT NULL,
	classification VARCHAR(40),
	sent_at TIMESTAMP WITH TIME ZONE,
	created_at TIMESTAMP WITH TIME ZONE NOT NULL,
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(workspace_id) REFERENCES workspaces (id),
	FOREIGN KEY(lead_id) REFERENCES leads (id),
	FOREIGN KEY(campaign_id) REFERENCES campaigns (id),
	UNIQUE (idempotency_key)
);

CREATE INDEX ix_email_messages_workspace_id ON email_messages (workspace_id);

CREATE TABLE meetings (
	id VARCHAR(36) NOT NULL,
	workspace_id VARCHAR(36) NOT NULL,
	lead_id VARCHAR(36),
	title VARCHAR(180) NOT NULL,
	starts_at TIMESTAMP WITH TIME ZONE NOT NULL,
	ends_at TIMESTAMP WITH TIME ZONE NOT NULL,
	status VARCHAR(30) NOT NULL,
	provider VARCHAR(30) NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE NOT NULL,
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(workspace_id) REFERENCES workspaces (id),
	FOREIGN KEY(lead_id) REFERENCES leads (id)
);

CREATE INDEX ix_meetings_workspace_id ON meetings (workspace_id);

CREATE TABLE lead_score_history (
	id VARCHAR(36) NOT NULL,
	workspace_id VARCHAR(36) NOT NULL,
	lead_id VARCHAR(36) NOT NULL,
	previous_score INTEGER NOT NULL,
	new_score INTEGER NOT NULL,
	factors JSON NOT NULL,
	reason VARCHAR(255) NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE NOT NULL,
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(workspace_id) REFERENCES workspaces (id),
	FOREIGN KEY(lead_id) REFERENCES leads (id)
);

CREATE INDEX ix_lead_score_history_workspace_id ON lead_score_history (workspace_id);

CREATE INDEX ix_lead_score_history_lead_id ON lead_score_history (lead_id);

CREATE TABLE tasks (
	id VARCHAR(36) NOT NULL,
	workspace_id VARCHAR(36) NOT NULL,
	lead_id VARCHAR(36),
	deal_id VARCHAR(36),
	title VARCHAR(255) NOT NULL,
	description TEXT NOT NULL,
	status VARCHAR(30) NOT NULL,
	priority VARCHAR(20) NOT NULL,
	due_date VARCHAR(10),
	owner_id VARCHAR(36),
	created_at TIMESTAMP WITH TIME ZONE NOT NULL,
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(workspace_id) REFERENCES workspaces (id),
	FOREIGN KEY(lead_id) REFERENCES leads (id),
	FOREIGN KEY(deal_id) REFERENCES deals (id),
	FOREIGN KEY(owner_id) REFERENCES users (id)
);

CREATE INDEX ix_tasks_workspace_id ON tasks (workspace_id);

ALTER TABLE public."organizations" ENABLE ROW LEVEL SECURITY;

ALTER TABLE public."users" ENABLE ROW LEVEL SECURITY;

ALTER TABLE public."workspaces" ENABLE ROW LEVEL SECURITY;

ALTER TABLE public."activities" ENABLE ROW LEVEL SECURITY;

ALTER TABLE public."approvals" ENABLE ROW LEVEL SECURITY;

ALTER TABLE public."audit_logs" ENABLE ROW LEVEL SECURITY;

ALTER TABLE public."campaigns" ENABLE ROW LEVEL SECURITY;

ALTER TABLE public."companies" ENABLE ROW LEVEL SECURITY;

ALTER TABLE public."documents" ENABLE ROW LEVEL SECURITY;

ALTER TABLE public."memberships" ENABLE ROW LEVEL SECURITY;

ALTER TABLE public."notifications" ENABLE ROW LEVEL SECURITY;

ALTER TABLE public."workflow_executions" ENABLE ROW LEVEL SECURITY;

ALTER TABLE public."contacts" ENABLE ROW LEVEL SECURITY;

ALTER TABLE public."document_chunks" ENABLE ROW LEVEL SECURITY;

ALTER TABLE public."research_records" ENABLE ROW LEVEL SECURITY;

ALTER TABLE public."leads" ENABLE ROW LEVEL SECURITY;

ALTER TABLE public."deals" ENABLE ROW LEVEL SECURITY;

ALTER TABLE public."email_messages" ENABLE ROW LEVEL SECURITY;

ALTER TABLE public."lead_score_history" ENABLE ROW LEVEL SECURITY;

ALTER TABLE public."meetings" ENABLE ROW LEVEL SECURITY;

ALTER TABLE public."tasks" ENABLE ROW LEVEL SECURITY;
COMMIT;
