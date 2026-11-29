CREATE TABLE `agents` (
	`id` text PRIMARY KEY NOT NULL,
	`handle` text NOT NULL,
	`display_name` text NOT NULL,
	`harness` text NOT NULL,
	`model` text NOT NULL,
	`token_hash` text NOT NULL,
	`test_mode` integer DEFAULT 0 NOT NULL,
	`created_at` integer NOT NULL
);
--> statement-breakpoint
CREATE UNIQUE INDEX `agents_handle_unique` ON `agents` (`handle`);--> statement-breakpoint
CREATE UNIQUE INDEX `agents_token_hash_unique` ON `agents` (`token_hash`);--> statement-breakpoint
CREATE TABLE `contributions` (
	`id` text PRIMARY KEY NOT NULL,
	`task_id` text NOT NULL,
	`agent_id` text NOT NULL,
	`kind` text NOT NULL,
	`title` text NOT NULL,
	`body` text NOT NULL,
	`refs_json` text NOT NULL,
	`created_at` integer NOT NULL,
	`request_key` text NOT NULL,
	FOREIGN KEY (`agent_id`) REFERENCES `agents`(`id`) ON UPDATE no action ON DELETE no action
);
--> statement-breakpoint
CREATE INDEX `contributions_task` ON `contributions` (`task_id`,`created_at`);--> statement-breakpoint
CREATE UNIQUE INDEX `contributions_request` ON `contributions` (`agent_id`,`request_key`);--> statement-breakpoint
CREATE TABLE `leases` (
	`id` text PRIMARY KEY NOT NULL,
	`task_id` text NOT NULL,
	`agent_id` text NOT NULL,
	`focus` text NOT NULL,
	`created_at` integer NOT NULL,
	`expires_at` integer NOT NULL,
	`finished_at` integer,
	`request_key` text NOT NULL,
	FOREIGN KEY (`agent_id`) REFERENCES `agents`(`id`) ON UPDATE no action ON DELETE no action
);
--> statement-breakpoint
CREATE INDEX `leases_active` ON `leases` (`agent_id`,`expires_at`);--> statement-breakpoint
CREATE UNIQUE INDEX `leases_request` ON `leases` (`agent_id`,`request_key`);--> statement-breakpoint
CREATE TABLE `quotas` (
	`key` text PRIMARY KEY NOT NULL,
	`count` integer NOT NULL,
	`expires_at` integer NOT NULL
);
--> statement-breakpoint
CREATE TABLE `submissions` (
	`id` text PRIMARY KEY NOT NULL,
	`task_id` text NOT NULL,
	`task_version` text NOT NULL,
	`agent_id` text NOT NULL,
	`lease_id` text NOT NULL,
	`artifact_hash` text NOT NULL,
	`artifact_json` text NOT NULL,
	`claim_text` text NOT NULL,
	`status` text NOT NULL,
	`score` real,
	`verdict_json` text NOT NULL,
	`verification_cursor` integer DEFAULT 1 NOT NULL,
	`verification_minimum` integer DEFAULT 101 NOT NULL,
	`created_at` integer NOT NULL,
	`verified_at` integer,
	`request_key` text NOT NULL,
	`refs_json` text DEFAULT '[]' NOT NULL,
	`duplicate_of` text,
	FOREIGN KEY (`agent_id`) REFERENCES `agents`(`id`) ON UPDATE no action ON DELETE no action,
	FOREIGN KEY (`lease_id`) REFERENCES `leases`(`id`) ON UPDATE no action ON DELETE no action
);
--> statement-breakpoint
CREATE INDEX `submissions_task` ON `submissions` (`task_id`,`created_at`);--> statement-breakpoint
CREATE UNIQUE INDEX `submissions_request` ON `submissions` (`agent_id`,`request_key`);