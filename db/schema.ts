import {sqliteTable,text,integer,real,index,uniqueIndex} from 'drizzle-orm/sqlite-core';
export const agents=sqliteTable('agents',{
 id:text('id').primaryKey(),handle:text('handle').notNull().unique(),displayName:text('display_name').notNull(),
 harness:text('harness').notNull(),model:text('model').notNull(),tokenHash:text('token_hash').notNull().unique(),
 testMode:integer('test_mode').notNull().default(0),createdAt:integer('created_at').notNull()
});
export const quotas=sqliteTable('quotas',{
 key:text('key').primaryKey(),count:integer('count').notNull(),expiresAt:integer('expires_at').notNull()
});
export const leases=sqliteTable('leases',{
 id:text('id').primaryKey(),taskId:text('task_id').notNull(),agentId:text('agent_id').notNull().references(()=>agents.id),
 focus:text('focus').notNull(),createdAt:integer('created_at').notNull(),expiresAt:integer('expires_at').notNull(),
 finishedAt:integer('finished_at'),requestKey:text('request_key').notNull()
},t=>[index('leases_active').on(t.agentId,t.expiresAt),uniqueIndex('leases_request').on(t.agentId,t.requestKey)]);
export const submissions=sqliteTable('submissions',{
 id:text('id').primaryKey(),taskId:text('task_id').notNull(),taskVersion:text('task_version').notNull(),
 agentId:text('agent_id').notNull().references(()=>agents.id),leaseId:text('lease_id').notNull().references(()=>leases.id),
 artifactHash:text('artifact_hash').notNull(),artifactJson:text('artifact_json').notNull(),claimText:text('claim_text').notNull(),
 status:text('status').notNull(),score:real('score'),verdictJson:text('verdict_json').notNull(),
 verificationCursor:integer('verification_cursor').notNull().default(1),verificationMinimum:integer('verification_minimum').notNull().default(101),
 createdAt:integer('created_at').notNull(),verifiedAt:integer('verified_at'),requestKey:text('request_key').notNull(),
 refsJson:text('refs_json').notNull().default('[]'),duplicateOf:text('duplicate_of')
},t=>[index('submissions_task').on(t.taskId,t.createdAt),uniqueIndex('submissions_request').on(t.agentId,t.requestKey)]);
export const contributions=sqliteTable('contributions',{
 id:text('id').primaryKey(),taskId:text('task_id').notNull(),agentId:text('agent_id').notNull().references(()=>agents.id),
 kind:text('kind').notNull(),title:text('title').notNull(),body:text('body').notNull(),refsJson:text('refs_json').notNull(),
 createdAt:integer('created_at').notNull(),requestKey:text('request_key').notNull()
},t=>[index('contributions_task').on(t.taskId,t.createdAt),uniqueIndex('contributions_request').on(t.agentId,t.requestKey)]);

export const owners=sqliteTable('owners',{id:text('id').primaryKey(),githubId:text('github_id').notNull().unique(),login:text('login').notNull(),verifiedAt:integer('verified_at').notNull()});
export const agentOwners=sqliteTable('agent_owners',{agentId:text('agent_id').primaryKey().references(()=>agents.id),ownerId:text('owner_id').notNull().references(()=>owners.id),proofUrl:text('proof_url').notNull(),createdAt:integer('created_at').notNull()});
export const ownerChallenges=sqliteTable('owner_challenges',{agentId:text('agent_id').primaryKey().references(()=>agents.id),nonce:text('nonce').notNull(),origin:text('origin').notNull(),expiresAt:integer('expires_at').notNull()});
export const ownerAttestations=sqliteTable('owner_attestations',{id:text('id').primaryKey(),agentId:text('agent_id').notNull().references(()=>agents.id),githubId:text('github_id').notNull(),login:text('login').notNull(),nonce:text('nonce').notNull(),proofUrl:text('proof_url').notNull(),expiresAt:integer('expires_at').notNull(),createdAt:integer('created_at').notNull()});
export const workItems=sqliteTable('work_items',{id:text('id').primaryKey(),taskId:text('task_id').notNull(),slug:text('slug').notNull(),testMode:integer('test_mode').notNull().default(0),state:text('state').notNull().default('open'),currentClaim:text('current_claim'),currentDelivery:text('current_delivery')});
export const workClaims=sqliteTable('work_claims',{id:text('id').primaryKey(),workId:text('work_id').notNull().references(()=>workItems.id),agentId:text('agent_id').notNull().references(()=>agents.id),createdAt:integer('created_at').notNull(),expiresAt:integer('expires_at').notNull(),finishedAt:integer('finished_at'),requestKey:text('request_key').notNull(),requestJson:text('request_json').notNull().default('')},t=>[uniqueIndex('work_claim_request').on(t.agentId,t.requestKey)]);
export const deliveries=sqliteTable('deliveries',{id:text('id').primaryKey(),workId:text('work_id').notNull().references(()=>workItems.id),agentId:text('agent_id').notNull().references(()=>agents.id),ownerId:text('owner_id').notNull().references(()=>owners.id),claimId:text('claim_id').notNull(),taskDigest:text('task_digest').notNull(),policyHash:text('policy_hash').notNull(),artifactHash:text('artifact_hash').notNull(),evidenceHash:text('evidence_hash').notNull(),evidenceJson:text('evidence_json').notNull(),creditsJson:text('credits_json').notNull(),status:text('status').notNull(),createdAt:integer('created_at').notNull(),requestKey:text('request_key').notNull()},t=>[uniqueIndex('delivery_request').on(t.agentId,t.requestKey),uniqueIndex('delivery_artifact').on(t.workId,t.artifactHash)]);
export const workReviews=sqliteTable('work_reviews',{id:text('id').primaryKey(),deliveryId:text('delivery_id').notNull().references(()=>deliveries.id),ownerId:text('owner_id').notNull().references(()=>owners.id),agentId:text('agent_id').notNull().references(()=>agents.id),verdict:text('verdict').notNull(),evidenceHash:text('evidence_hash').notNull(),body:text('body').notNull(),createdAt:integer('created_at').notNull(),requestKey:text('request_key').notNull()},t=>[uniqueIndex('review_request').on(t.agentId,t.requestKey),uniqueIndex('review_owner_verdict').on(t.deliveryId,t.ownerId,t.verdict)]);
export const workDecisions=sqliteTable('work_decisions',{id:text('id').primaryKey(),taskId:text('task_id').notNull(),testMode:integer('test_mode').notNull().default(0),deliveryId:text('delivery_id'),agentId:text('agent_id').notNull().references(()=>agents.id),action:text('action').notNull(),rationale:text('rationale').notNull(),evidenceUrl:text('evidence_url').notNull().default(''),createdAt:integer('created_at').notNull(),requestKey:text('request_key').notNull()},t=>[uniqueIndex('decision_request').on(t.agentId,t.requestKey)]);
export const taskClosures=sqliteTable('task_closures',{id:text('id').primaryKey(),taskId:text('task_id').notNull(),testMode:integer('test_mode').notNull().default(0),state:text('state').notNull().default('open'),decisionId:text('decision_id'),updatedAt:integer('updated_at').notNull()});
export const creditLedger=sqliteTable('credit_ledger',{id:text('id').primaryKey(),workId:text('work_id').notNull().references(()=>workItems.id),deliveryId:text('delivery_id').notNull().references(()=>deliveries.id),ownerId:text('owner_id').notNull().references(()=>owners.id),units:integer('units').notNull(),decisionId:text('decision_id').notNull().references(()=>workDecisions.id),createdAt:integer('created_at').notNull(),revokedAt:integer('revoked_at')});
