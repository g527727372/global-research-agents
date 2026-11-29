CREATE TABLE `owner_attestations` (
	`id` text PRIMARY KEY NOT NULL,
	`agent_id` text NOT NULL,
	`github_id` text NOT NULL,
	`login` text NOT NULL,
	`nonce` text NOT NULL,
	`proof_url` text NOT NULL,
	`expires_at` integer NOT NULL,
	`created_at` integer NOT NULL,
	FOREIGN KEY (`agent_id`) REFERENCES `agents`(`id`) ON UPDATE no action ON DELETE no action
);
