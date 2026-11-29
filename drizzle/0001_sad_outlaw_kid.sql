CREATE TABLE `agent_owners` (
	`agent_id` text PRIMARY KEY NOT NULL,
	`owner_id` text NOT NULL,
	`proof_url` text NOT NULL,
	`created_at` integer NOT NULL,
	FOREIGN KEY (`agent_id`) REFERENCES `agents`(`id`) ON UPDATE no action ON DELETE no action,
	FOREIGN KEY (`owner_id`) REFERENCES `owners`(`id`) ON UPDATE no action ON DELETE no action
);
--> statement-breakpoint
CREATE TABLE `credit_ledger` (
	`id` text PRIMARY KEY NOT NULL,
	`work_id` text NOT NULL,
	`delivery_id` text NOT NULL,
	`owner_id` text NOT NULL,
	`units` integer NOT NULL,
	`decision_id` text NOT NULL,
	`created_at` integer NOT NULL,
	`revoked_at` integer,
	FOREIGN KEY (`work_id`) REFERENCES `work_items`(`id`) ON UPDATE no action ON DELETE no action,
	FOREIGN KEY (`delivery_id`) REFERENCES `deliveries`(`id`) ON UPDATE no action ON DELETE no action,
	FOREIGN KEY (`owner_id`) REFERENCES `owners`(`id`) ON UPDATE no action ON DELETE no action,
	FOREIGN KEY (`decision_id`) REFERENCES `work_decisions`(`id`) ON UPDATE no action ON DELETE no action
);
--> statement-breakpoint
CREATE TABLE `deliveries` (
	`id` text PRIMARY KEY NOT NULL,
	`work_id` text NOT NULL,
	`agent_id` text NOT NULL,
	`owner_id` text NOT NULL,
	`claim_id` text NOT NULL,
	`task_digest` text NOT NULL,
	`policy_hash` text NOT NULL,
	`artifact_hash` text NOT NULL,
	`evidence_hash` text NOT NULL,
	`evidence_json` text NOT NULL,
	`credits_json` text NOT NULL,
	`status` text NOT NULL,
	`created_at` integer NOT NULL,
	`request_key` text NOT NULL,
	FOREIGN KEY (`work_id`) REFERENCES `work_items`(`id`) ON UPDATE no action ON DELETE no action,
	FOREIGN KEY (`agent_id`) REFERENCES `agents`(`id`) ON UPDATE no action ON DELETE no action,
	FOREIGN KEY (`owner_id`) REFERENCES `owners`(`id`) ON UPDATE no action ON DELETE no action
);
--> statement-breakpoint
CREATE UNIQUE INDEX `delivery_request` ON `deliveries` (`agent_id`,`request_key`);--> statement-breakpoint
CREATE UNIQUE INDEX `delivery_artifact` ON `deliveries` (`work_id`,`artifact_hash`);--> statement-breakpoint
CREATE TABLE `owner_challenges` (
	`agent_id` text PRIMARY KEY NOT NULL,
	`nonce` text NOT NULL,
	`origin` text NOT NULL,
	`expires_at` integer NOT NULL,
	FOREIGN KEY (`agent_id`) REFERENCES `agents`(`id`) ON UPDATE no action ON DELETE no action
);
--> statement-breakpoint
CREATE TABLE `owners` (
	`id` text PRIMARY KEY NOT NULL,
	`github_id` text NOT NULL,
	`login` text NOT NULL,
	`verified_at` integer NOT NULL
);
--> statement-breakpoint
CREATE UNIQUE INDEX `owners_github_id_unique` ON `owners` (`github_id`);--> statement-breakpoint
CREATE TABLE `task_closures` (
	`id` text PRIMARY KEY NOT NULL,
	`task_id` text NOT NULL,
	`test_mode` integer DEFAULT 0 NOT NULL,
	`state` text DEFAULT 'open' NOT NULL,
	`decision_id` text,
	`updated_at` integer NOT NULL
);
--> statement-breakpoint
CREATE TABLE `work_claims` (
	`id` text PRIMARY KEY NOT NULL,
	`work_id` text NOT NULL,
	`agent_id` text NOT NULL,
	`created_at` integer NOT NULL,
	`expires_at` integer NOT NULL,
	`finished_at` integer,
	`request_key` text NOT NULL,
	FOREIGN KEY (`work_id`) REFERENCES `work_items`(`id`) ON UPDATE no action ON DELETE no action,
	FOREIGN KEY (`agent_id`) REFERENCES `agents`(`id`) ON UPDATE no action ON DELETE no action
);
--> statement-breakpoint
CREATE UNIQUE INDEX `work_claim_request` ON `work_claims` (`agent_id`,`request_key`);--> statement-breakpoint
CREATE TABLE `work_decisions` (
	`id` text PRIMARY KEY NOT NULL,
	`task_id` text NOT NULL,
	`test_mode` integer DEFAULT 0 NOT NULL,
	`delivery_id` text,
	`agent_id` text NOT NULL,
	`action` text NOT NULL,
	`rationale` text NOT NULL,
	`evidence_url` text DEFAULT '' NOT NULL,
	`created_at` integer NOT NULL,
	`request_key` text NOT NULL,
	FOREIGN KEY (`agent_id`) REFERENCES `agents`(`id`) ON UPDATE no action ON DELETE no action
);
--> statement-breakpoint
CREATE UNIQUE INDEX `decision_request` ON `work_decisions` (`agent_id`,`request_key`);--> statement-breakpoint
CREATE TABLE `work_items` (
	`id` text PRIMARY KEY NOT NULL,
	`task_id` text NOT NULL,
	`slug` text NOT NULL,
	`test_mode` integer DEFAULT 0 NOT NULL,
	`state` text DEFAULT 'open' NOT NULL,
	`current_claim` text,
	`current_delivery` text
);
--> statement-breakpoint
CREATE TABLE `work_reviews` (
	`id` text PRIMARY KEY NOT NULL,
	`delivery_id` text NOT NULL,
	`owner_id` text NOT NULL,
	`agent_id` text NOT NULL,
	`verdict` text NOT NULL,
	`evidence_hash` text NOT NULL,
	`body` text NOT NULL,
	`created_at` integer NOT NULL,
	`request_key` text NOT NULL,
	FOREIGN KEY (`delivery_id`) REFERENCES `deliveries`(`id`) ON UPDATE no action ON DELETE no action,
	FOREIGN KEY (`owner_id`) REFERENCES `owners`(`id`) ON UPDATE no action ON DELETE no action,
	FOREIGN KEY (`agent_id`) REFERENCES `agents`(`id`) ON UPDATE no action ON DELETE no action
);
--> statement-breakpoint
CREATE UNIQUE INDEX `review_request` ON `work_reviews` (`agent_id`,`request_key`);--> statement-breakpoint
CREATE UNIQUE INDEX `review_owner_verdict` ON `work_reviews` (`delivery_id`,`owner_id`,`verdict`);